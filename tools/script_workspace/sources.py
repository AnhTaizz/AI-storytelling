"""Local text sources, immutable revisions and explicitly pinned offline context."""
import base64
import hashlib
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from uuid import UUID, uuid4, uuid5

import yaml

from tools.story_ingestion import light_novel_adapter_v0 as adapter
from tools.story_pipeline import prepare_source
from tools.story_pipeline.source import Chapter, Passage, parse_range
from tools.story_pipeline.checks import count_words, script_text
from . import characters
from .management import required, text

LIMIT = 2 * 1024 * 1024
TOTAL = 6 * 1024 * 1024


def packed(value):
    return adapter.canonical_json_bytes(value)


def digest(value):
    return hashlib.sha256(packed(value)).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    need(type(value) is int and 0 <= value <= 999999, "Số chương phải là số nguyên từ 0 đến 999999.")
    return value


def payload(encoded):
    raw = base64.b64decode(encoded, validate=True)
    need(0 < len(raw) <= LIMIT, "Tệp nguồn phải từ 1 byte đến 2 MiB.")
    return raw


def safe_path(value):
    need(isinstance(value, str) and 0 < len(value) <= 1024 and not re.search(r'[\\:<>"|?*\x00-\x1f]',value),
         "Đường dẫn tệp nguồn không an toàn.")
    path = PurePosixPath(value)
    need(not path.is_absolute() and all(p not in ("", ".", "..") for p in value.split("/")),
         "Chọn đường dẫn tương đối, không có '..'.")
    need(not any(p.endswith(("."," ")) or p.split(".")[0].upper() in
                 {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}
                 for p in path.parts), "Tên tệp không tương thích Windows.")
    return value


def collection(db, data):
    row = db.execute("SELECT * FROM source_collections WHERE id=? AND story=?",
                     (data["collection"],data["story"])).fetchone()
    need(row is not None, "Chọn bộ nguồn thuộc đúng truyện.")
    return dict(row)


def state(db, story, episode=None):
    collections = [dict(r) for r in db.execute("SELECT * FROM source_collections WHERE story=? ORDER BY rowid",(story,))]
    revisions = [dict(r) for r in db.execute("""SELECT r.id,r.document,r.fingerprint,r.original_sha256,r.prepared_sha256,
        r.settings,r.created,d.chapter,d.canonical_id,d.collection,length(r.original) AS original_bytes,
        length(r.prepared) AS prepared_bytes FROM source_revisions r
        JOIN source_documents d ON d.id=r.document JOIN source_collections c ON c.id=d.collection
        WHERE c.story=? ORDER BY d.chapter,r.id DESC""",(story,))]
    selection = db.execute("SELECT selection,revision FROM source_selections WHERE episode=?",(episode,)).fetchone()
    return dict(collections=collections,revisions=revisions,
                selection=json.loads(selection[0]) if selection else None, selection_revision=selection[1] if selection else 0)


def episode_row(db, data):
    row = db.execute("SELECT * FROM episodes WHERE id=? AND story=?",(data["episode"],data["story"])).fetchone()
    need(row is not None, "Tập không thuộc truyện.")
    return row


def ingest_bytes(manifest, files):
    # The frozen adapter reads only our isolated temporary upload staging area.
    with tempfile.TemporaryDirectory(prefix="workspace-source-") as folder:
        root = Path(folder)
        for name, raw in files.items():
            path = root.joinpath(*PurePosixPath(safe_path(name)).parts)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        try:
            result = adapter.ingest(manifest,root)
            result.canonical_skeleton()
            return result
        except adapter.IngestionError as exc:
            raise ValueError(f"Nguồn không hợp lệ: {exc}") from exc


def import_preview(db, data):
    current = collection(db,data)
    files = data["files"]
    need(isinstance(files,list) and 0 < len(files) <= 100,"Chọn từ 1 đến 100 tệp chương.")
    uploaded, rows, errors = {}, [], []
    total = 0
    for item in files:
        name = safe_path(item["path"])
        need(name not in uploaded, "Trùng đường dẫn tệp nguồn.")
        raw = payload(item["bytes"])
        need(not any(name.casefold()==old.casefold() or name.casefold().startswith(old.casefold()+"/")
                     or old.casefold().startswith(name.casefold()+"/") for old in uploaded),
             "Đường dẫn tệp trùng hoặc xung đột thư mục trên Windows.")
        total += len(raw)
        need(total <= TOTAL,"Mỗi lần nhập tối đa 6 MiB nguồn gốc.")
        raw.decode("utf-8",errors="strict")
        need(b"\x00" not in raw,"Nguồn chứa ký tự rỗng.")
        uploaded[name] = raw
    manifest_raw = None
    if data.get("manifest"):
        manifest_raw = payload(data["manifest"]["bytes"])
        try:
            manifest = yaml.safe_load(manifest_raw.decode("utf-8-sig"))
            adapter.validate_manifest(manifest)
        except (yaml.YAMLError,adapter.IngestionError) as exc:
            raise ValueError(f"Manifest không hợp lệ: {exc}") from exc
        need(manifest["story_id"] == data["story"],"Manifest thuộc truyện khác.")
        need(manifest["source_language"] == current["language"],"Ngôn ngữ manifest khác bộ nguồn.")
        need(current["stream"] in (None,manifest["stream_id"]),"Stream khác. Tạo bộ nguồn / ấn bản riêng.")
        for entry in manifest["documents"]:
            safe_path(entry["path"])
        need(set(uploaded) == {d["path"] for d in manifest["documents"]},
             "Chọn đủ tệp theo đường dẫn manifest, không kèm tệp ngoài danh mục.")
        for entry in manifest["documents"]:
            need(adapter.sha256_hex(uploaded[entry["path"]]) == entry["expected_sha256"],"SHA256 không khớp manifest.")
    else:
        manifest = dict(contract_version=adapter.CONTRACT_VERSION,story_id=data["story"],
                        stream_id=current["stream"] or "stream-"+current["id"],source_language=current["language"],documents=[])
        for item in files:
            order = number(item["order"])
            old = db.execute("SELECT canonical_id FROM source_documents WHERE collection=? AND chapter=?",
                             (current["id"],order)).fetchone()
            identity = old[0] if old else "doc-"+uuid5(UUID(current["id"]),str(order)).hex
            manifest["documents"].append(dict(document_id=identity,order=order,path=item["path"],
                expected_sha256=adapter.sha256_hex(uploaded[item["path"]]),editorial_label=text(item.get("title", ""),200)))
    layout = data.get("layout","keep")
    need(layout in prepare_source.LAYOUTS,"Cách chuẩn bị văn bản không hợp lệ.")
    seen_orders = set()
    for entry in manifest["documents"]:
        order = number(entry["order"])
        if order in seen_orders:
            errors.append(f"Trùng chương {order}. Chọn lại số chương, không tự đánh lại số.")
        seen_orders.add(order)
    if errors:
        return dict(errors=errors,documents=[],missing=[],token=None)
    prepared_files, prepared_manifest = {}, {**manifest,"documents":[]}
    for entry in manifest["documents"]:
        order, identity = entry["order"],entry["document_id"]
        old = db.execute("SELECT * FROM source_documents WHERE collection=? AND (chapter=? OR canonical_id=?)",
                         (current["id"],order,identity)).fetchall()
        need(not old or (len(old)==1 and old[0]["chapter"]==order and old[0]["canonical_id"]==identity),
             "Danh tính tài liệu / số chương khác nguồn đã lưu. Tạo bộ nguồn riêng.")
        original = uploaded[entry["path"]]
        original_text = original.decode("utf-8")
        decision = prepare_source.decide_layout(prepare_source.layout_stats(original_text),layout)
        prepared = (prepare_source.split_lines_into_paragraphs(original_text).encode("utf-8")
                    if decision == "lines" else original)
        settings = dict(preparation_version=prepare_source.PREPARATION_VERSION,requested_layout=layout,layout=decision)
        fingerprint = digest(dict(original_sha256=adapter.sha256_hex(original),prepared_sha256=adapter.sha256_hex(prepared),
                                  settings=settings,document_id=identity,chapter=order))
        prepared_files[entry["path"]] = prepared
        prepared_manifest["documents"].append({**entry,"expected_sha256":adapter.sha256_hex(prepared)})
        existing = db.execute("SELECT id FROM source_revisions WHERE document=? AND fingerprint=?",
                              (old[0]["id"] if old else "",fingerprint)).fetchone()
        rows.append(dict(chapter=order,document_id=identity,path=entry["path"],title=entry.get("editorial_label",""),
                         original_sha256=adapter.sha256_hex(original),prepared_sha256=adapter.sha256_hex(prepared),
                         original_characters=len(original_text),prepared_characters=len(prepared.decode("utf-8")),
                         settings=settings,fingerprint=fingerprint,status="identical" if existing else ("revision" if old else "new"),
                         revision=existing[0] if existing else None,
                         before=prepare_source.layout_stats(original_text),after=prepare_source.layout_stats(prepared.decode("utf-8")),
                         warning=prepare_source.layout_warning(f"Chương {order}",original_text)))
    result = ingest_bytes(prepared_manifest,prepared_files)
    for row, doc in zip(sorted(rows,key=lambda r:r["chapter"]),result.documents):
        row["passages"] = doc.segments
    existing_orders = {r[0] for r in db.execute("SELECT chapter FROM source_documents WHERE collection=?",(current["id"],))}
    orders = existing_orders | seen_orders
    need(max(orders)-min(orders) <= 10000,"Khoảng chương quá rộng; chia bộ nguồn nhỏ hơn.")
    report = dict(errors=[],documents=sorted(rows,key=lambda r:r["chapter"]),
                  missing=[n for n in range(min(orders),max(orders)+1) if n not in orders],stream=manifest["stream_id"],
                  fingerprint=result.fingerprint)
    report["token"] = digest([state(db,data["story"]),data,report])
    # Apply needs exact bytes, but previews never send them back to the browser.
    return report, uploaded, prepared_files, manifest_raw


def revision_row(db, data, identity):
    need(type(identity) is int and identity>0,"Chọn mã phiên bản nguồn nguyên dương.")
    row = db.execute("""SELECT r.*,d.chapter,d.canonical_id,d.collection,c.story,c.language,c.stream
        FROM source_revisions r JOIN source_documents d ON d.id=r.document
        JOIN source_collections c ON c.id=d.collection WHERE r.id=? AND c.story=? AND c.id=?""",
        (identity,data["story"],data["collection"])).fetchone()
    need(row is not None,"Phiên bản nguồn không thuộc bộ nguồn / truyện.")
    need(adapter.sha256_hex(row["original"])==row["original_sha256"] and
         adapter.sha256_hex(row["prepared"])==row["prepared_sha256"],"Dữ liệu nguồn không khớp hash.")
    return row


def read_revision(db, data):
    row = revision_row(db,data,data["revision"])
    raw = row["prepared"]
    manifest = dict(contract_version=adapter.CONTRACT_VERSION,story_id=data["story"],stream_id=row["stream"],
        source_language=row["language"],documents=[dict(document_id=row["canonical_id"],order=row["chapter"],
                                                     path="chapter.txt",expected_sha256=row["prepared_sha256"])])
    result = ingest_bytes(manifest,{"chapter.txt":raw})
    need(result.documents[0].segments == json.loads(row["passages"]),"Định vị đoạn đã thay đổi / chưa giải quyết.")
    passages = [{"id":seg["id"],"label":seg["position"]["display"],"text":result.segment_text(seg["id"]),
                 "reference":result.passage_ref(seg["id"])} for seg in result.documents[0].segments]
    return row, passages


def reference_scope(episode, chapter):
    if not episode["chapters"] or chapter is None:
        return "unverified"
    try:
        start,end = parse_range(episode["chapters"].replace("–","-"))
    except ValueError:
        return "unverified"
    return "historical" if chapter < start else "future" if chapter > end else "current"


def source_links(db,data):
    episode = episode_row(db,data)
    rows = db.execute("SELECT * FROM source_links WHERE episode=? ORDER BY id",(data["episode"],)).fetchall()
    found = []
    for link in rows:
        item = dict(link,scope="unverified")
        try:
            source = db.execute("SELECT collection FROM source_documents WHERE id=(SELECT document FROM source_revisions WHERE id=?)",
                                (link["revision"],)).fetchone()
            row, passages = read_revision(db,{**data,"collection":source[0],"revision":link["revision"]})
            target = next((p for p in passages if p["id"]==link["passage"]),None)
            need(target and target["reference"]==json.loads(link["locator"]),"Tham chiếu chưa giải quyết.")
            script = db.execute("SELECT script FROM versions WHERE id=? AND episode=?",
                                (link["script_version"],episode["id"])).fetchone()
            need(script and link["section"] in {s["beat_id"] for s in json.loads(script[0])["sections"]},
                 "Đoạn kịch bản chưa giải quyết.")
            item.update(status="resolved",chapter=row["chapter"],collection=row["collection"],
                        document_version=row["prepared_sha256"],text=target["text"],
                        scope=reference_scope(episode,row["chapter"]))
        except (ValueError,TypeError,KeyError,IndexError):
            item.update(status="unresolved")
        found.append(item)
    return found


def selection_rows(db,data,selection):
    episode = episode_row(db,data)
    need(episode["chapters"],"Khai báo phạm vi chương của tập trước khi chọn nguồn.")
    start,end = parse_range(episode["chapters"].replace("–","-"))
    need(end-start <= 10000,"Phạm vi tập quá rộng.")
    need(isinstance(selection,dict),"Chưa lưu bộ phiên bản nguồn cho tập.")
    current = collection(db,{**data,"collection":selection["collection"]})
    selected = selection["current"]
    history = selection.get("history",[])
    need(isinstance(selected,list) and isinstance(history,list) and len(selected)+len(history)<=1000,"Danh sách nguồn không hợp lệ.")
    rows = [revision_row(db,{**data,"collection":current["id"]},identity) for identity in selected+history]
    orders = [r["chapter"] for r in rows]
    need(len(orders)==len(set(orders)),"Mơ hồ: mỗi chương chỉ được chọn một phiên bản.")
    current_rows, history_rows = rows[:len(selected)],rows[len(selected):]
    need({r["chapter"] for r in current_rows} == set(range(start,end+1)),"Thiếu chương hoặc có chương ngoài phạm vi tập.")
    need(all(r["chapter"] < start for r in history_rows),"Lịch sử chỉ được chứa chương trước tập; từ chối chương tương lai.")
    return episode,current,sorted(current_rows,key=lambda r:r["chapter"]),sorted(history_rows,key=lambda r:r["chapter"])


def context_package(db, data):
    saved = db.execute("SELECT selection,revision FROM source_selections WHERE episode=?",(data["episode"],)).fetchone()
    need(saved is not None,"Lưu lựa chọn phiên bản nguồn trước khi xuất.")
    need(type(data.get("expected")) is int and data["expected"]==saved[1],
         "Lựa chọn nguồn đã đổi hoặc chưa được xác nhận ở cửa sổ này. Tải lại thư viện nguồn trước khi xuất.")
    selection = json.loads(saved[0])
    episode,current,rows,history = selection_rows(db,data,selection)
    contents, documents = {}, []
    for filename,group in (("current.txt",rows),("history.txt",history)):
        chapters = []
        for row in group:
            _,passages = read_revision(db,{**data,"collection":current["id"],"revision":row["id"]})
            chapter = Chapter(row["chapter"],row["canonical_id"],"",tuple(Passage(p["label"],p["text"]) for p in passages),row["prepared_sha256"])
            chapters.append(chapter.render())
            documents.append(dict(role="current" if filename=="current.txt" else "history",chapter=row["chapter"],
                document_id=row["canonical_id"],revision=row["id"],fingerprint=row["fingerprint"],
                original_sha256=row["original_sha256"],prepared_sha256=row["prepared_sha256"],settings=json.loads(row["settings"]),
                original_characters=len(row["original"].decode("utf-8")),prepared_characters=len(row["prepared"].decode("utf-8")),
                passages=[{"label":p["label"],"reference":p["reference"]} for p in passages]))
        if group:
            contents[filename] = ("\n\n".join(chapters)+"\n").encode("utf-8")
    if data.get("glossary") is True:
        cutoff = max(r["chapter"] for r in rows)
        contents["glossary.json"] = packed(characters.execute(db,"glossary_export",dict(story=data["story"],episode=episode["id"],cutoff=cutoff)))
    script = None
    if data.get("script_version") is not None:
        row = db.execute("SELECT script FROM versions WHERE id=? AND episode=?",(data["script_version"],episode["id"])).fetchone()
        need(row is not None,"Chọn bản kịch bản đã lưu thuộc tập.")
        script = dict(version=data["script_version"],narration_units=count_words(script_text(json.loads(row[0]))))
    manifest = dict(format="SOURCE_CONTEXT_PACKAGE/v1",story_id=data["story"],episode_id=episode["id"],
        chapter_range=episode["chapters"],collection={k:current[k] for k in ("id","title","language","edition","reference","stream")},
        selection_revision=saved[1],documents=documents,script=script,
        corpus_fingerprint=adapter.corpus_fingerprint(data["story"],current["stream"],
            [(r["chapter"],r["canonical_id"],r["prepared_sha256"]) for r in rows+history]),
        count_policy="Source characters are Unicode code points; narration units use the existing pipeline count. No compression ratio.",
        files={name:dict(sha256=adapter.sha256_hex(raw),bytes=len(raw)) for name,raw in contents.items()})
    contents["manifest.json"] = packed(manifest)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as out:
        for name,raw in contents.items():
            out.writestr(name,raw)
    return dict(filename=f"context-episode-{episode['id']}.zip",bytes=base64.b64encode(archive.getvalue()).decode(),manifest=manifest)


def execute(db, action, data, *, original_manifest=None, batch_plan=None):
    need(db.execute("SELECT 1 FROM stories WHERE id=?",(data["story"],)).fetchone(),"Chưa chọn truyện.")
    if data.get("episode") is not None:
        episode_row(db,data)
    if action == "source_state":
        return state(db,data["story"],data.get("episode"))
    if action == "source_collection":
        language = required(data["language"])
        need(re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*",language),"Mã ngôn ngữ không hợp lệ (ja, ko, vi...).")
        identity = data.get("collection") or uuid4().hex
        values = [required(data["title"]),language,text(data.get("edition",""),200),
                  text(data.get("reference",""),2000),text(data.get("notes",""))]
        if data.get("collection"):
            old = collection(db,data)
            need(old["language"]==language or not old["stream"],"Nguồn đã nhập có ngôn ngữ cố định; tạo bộ nguồn khác.")
            db.execute("UPDATE source_collections SET title=?,language=?,edition=?,reference=?,notes=? WHERE id=?",(*values,identity))
        else:
            db.execute("INSERT INTO source_collections(id,story,title,language,edition,reference,notes) VALUES(?,?,?,?,?,?,?)",
                       (identity,data["story"],*values))
        return dict(collection=identity)
    if action in ("source_preview","source_apply"):
        request = {k:v for k,v in data.items() if k!="token"}
        result = import_preview(db,request)
        report = result[0] if isinstance(result,tuple) else result
        if action == "source_preview":
            return report
        need(not report["errors"] and report["token"]==data.get("token"),"Bản xem trước đã đổi. Xem lại trước khi nhập.")
        _,originals,prepared,manifest_raw = result
        collection(db,data)
        db.execute("UPDATE source_collections SET stream=? WHERE id=?",(report["stream"],data["collection"]))
        manifest_anchor = None
        manifest_sha = adapter.sha256_hex(original_manifest) if original_manifest is not None else None
        if original_manifest is not None:
            # Only the fully verified batch-plan coordinator supplies this argument.
            # Store the exact original once; later immutable revisions reference it.
            for saved in db.execute("""SELECT r.id,r.provenance FROM source_revisions r JOIN source_documents d
                ON d.id=r.document WHERE d.collection=? ORDER BY r.id""",(data["collection"],)):
                old_provenance = json.loads(saved["provenance"])
                if old_provenance.get("manifest_sha256")==manifest_sha and old_provenance.get("manifest_bytes"):
                    need(base64.b64decode(old_provenance["manifest_bytes"],validate=True)==original_manifest,
                         "Manifest gốc đã lưu không khớp hash.")
                    manifest_anchor = saved["id"]
                    break
        ids = []
        for row in report["documents"]:
            if row["revision"] is not None:
                ids.append(row["revision"])
                continue
            document = "doc-"+uuid5(UUID(data["collection"]),str(row["chapter"])).hex
            db.execute("INSERT OR IGNORE INTO source_documents(id,collection,chapter,canonical_id) VALUES(?,?,?,?)",
                       (document,data["collection"],row["chapter"],row["document_id"]))
            provenance = dict(path=row["path"],title=row["title"],collection_metadata={
                k:collection(db,data)[k] for k in ("title","language","edition","reference","notes")},
                manifest_bytes=base64.b64encode(manifest_raw).decode() if manifest_raw else None,
                adapter=adapter.ADAPTER_VERSION,segmentation=adapter.SEGMENTATION_VERSION)
            if original_manifest is not None:
                provenance.update(batch_manifest_bytes=provenance["manifest_bytes"],manifest_sha256=manifest_sha,
                    manifest_bytes=base64.b64encode(original_manifest).decode() if manifest_anchor is None else None,
                    manifest_revision=manifest_anchor)
            if batch_plan is not None:
                provenance["batch_plan_id"] = batch_plan
            cursor = db.execute("""INSERT INTO source_revisions(document,fingerprint,original,prepared,original_sha256,
                prepared_sha256,settings,provenance,passages) VALUES(?,?,?,?,?,?,?,?,?)""",
                (document,row["fingerprint"],originals[row["path"]],prepared[row["path"]],row["original_sha256"],
                 row["prepared_sha256"],packed(row["settings"]).decode(),packed(provenance).decode(),packed(row["passages"]).decode()))
            ids.append(cursor.lastrowid)
            if original_manifest is not None and manifest_anchor is None:
                manifest_anchor = cursor.lastrowid
        return dict(revisions=ids)
    if action == "source_read":
        row,passages = read_revision(db,data)
        query = text(data.get("query",""),200).casefold()
        return dict(revision=row["id"],chapter=row["chapter"],document_id=row["canonical_id"],
                    original_sha256=row["original_sha256"],prepared_sha256=row["prepared_sha256"],
                    original_characters=len(row["original"].decode("utf-8")),prepared_characters=len(row["prepared"].decode("utf-8")),
                    provenance=json.loads(row["provenance"]),settings=json.loads(row["settings"]),
                    passages=[{**p,"match":bool(query and query in p["text"].casefold())} for p in passages])
    if action == "source_original":
        row = revision_row(db,data,data["revision"])
        return dict(bytes=base64.b64encode(row["original"]).decode(),filename=f"original-{row['id']}.txt",sha256=row["original_sha256"])
    if action == "source_search":
        collection(db,data)
        need(isinstance(data["revisions"],list) and len(data["revisions"])<=1000,"Chọn các phiên bản để tìm.")
        results = []
        for identity in dict.fromkeys(data["revisions"]):
            read = execute(db,"source_read",{**data,"revision":identity})
            results.extend(dict(revision=identity,chapter=read["chapter"],passage=p) for p in read["passages"] if p["match"])
        return results
    if action == "source_links":
        return source_links(db,data)
    if action == "source_link":
        episode = episode_row(db,data)
        script = db.execute("SELECT script FROM versions WHERE id=? AND episode=?",(data["script_version"],data["episode"])).fetchone()
        need(script is not None and data["section"] in {s["beat_id"] for s in json.loads(script[0])["sections"]},"Đoạn không thuộc bản kịch bản đã chọn.")
        row,passages = read_revision(db,data)
        scope = reference_scope(episode,row["chapter"])
        need(scope != "unverified","Phạm vi chương của tập chưa xác minh. Chọn tập có phạm vi rõ ràng trước khi ghi tham chiếu.")
        need(scope != "future","Không thể ghi tham chiếu chương tương lai vượt phạm vi tập.")
        passage = next((p for p in passages if p["id"]==data["passage"]),None)
        need(passage is not None,"Không tìm được đoạn nguồn; không tự ánh xạ lại.")
        db.execute("""INSERT INTO source_links(episode,script_version,section,revision,passage,locator,notes)
            VALUES(?,?,?,?,?,?,?) ON CONFLICT(script_version,section,revision,passage)
            DO UPDATE SET notes=excluded.notes""",(data["episode"],data["script_version"],required(data["section"]),data["revision"],
                passage["id"],packed(passage["reference"]).decode(),text(data.get("notes",""))))
        return dict(saved=True,scope=scope)
    if action == "source_select":
        selection = data["selection"]
        selection_rows(db,data,selection)
        previous = db.execute("SELECT revision FROM source_selections WHERE episode=?",(data["episode"],)).fetchone()
        revision = previous[0] if previous else 0
        need(data["expected"]==revision,"Lựa chọn nguồn đã đổi ở cửa sổ khác. Tải lại trước khi lưu.")
        normalized = dict(collection=selection["collection"],current=selection["current"],history=selection.get("history",[]))
        db.execute("""INSERT INTO source_selections VALUES(?,?,?) ON CONFLICT(episode) DO UPDATE SET
            selection=excluded.selection,revision=excluded.revision""",(data["episode"],packed(normalized).decode(),revision+1))
        return dict(revision=revision+1)
    if action == "source_export":
        return context_package(db,data)
    raise ValueError("Thao tác nguồn không hợp lệ.")
