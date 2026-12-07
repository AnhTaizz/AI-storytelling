"""Bounded local editorial operations over the existing v5 domain records."""
import base64
import hashlib
import io
import json
import zipfile

from . import management, sources
from .management import manage, required, chapter_range

MAX_ITEMS = 25
MAX_EXPORT = 12 * 1024 * 1024


def zip_bytes(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream,"w") as archive:
        for name,raw in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0)),raw,
                             compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def items(value, maximum=MAX_ITEMS):
    sources.need(isinstance(value,list) and 0 < len(value) <= maximum,
                 f"Chọn từ 1 đến {maximum} mục mỗi lô.")
    return value


def season(db, data):
    sources.need(type(data["season"]) is int and data["season"]>0,"Chọn mã mùa nguyên dương.")
    row = db.execute("SELECT * FROM seasons WHERE id=? AND story=?",(data["season"],data["story"])).fetchone()
    sources.need(row is not None,"Chọn rõ mùa thuộc đúng truyện.")
    return row


def bootstrap(db, data):
    identity = management.story_id(data["id"])
    sources.need(not db.execute("SELECT 1 FROM stories WHERE id=?",(identity,)).fetchone(),
                 "Mã truyện đã tồn tại. Dùng truyện hiện có, không ghi đè bằng trình khởi tạo.")
    return dict(id=identity,title=required(data["title"]),season=required(data["season_title"]),
                collection=required(data["collection_title"]),language=required(data["language"]),
                reference=management.text(data.get("reference","")))


def plan(db, data):
    season(db,data)
    result, seen = [], set()
    for item in items(data["episodes"],100):
        number = item["number"]
        sources.need(type(number) is int and 0 < number <= 999999 and number not in seen,
                     "Số tập phải nguyên dương và không trùng trong lô.")
        seen.add(number)
        scope = chapter_range(item["chapters"])
        sources.need(scope,"Khai báo chương cho từng tập.")
        first,last = scope.split("–") if "–" in scope else (scope,scope)
        sources.need(int(last)-int(first)<=10000,"Phạm vi tập quá rộng.")
        old = db.execute("SELECT * FROM episodes WHERE season=? AND number=?",(data["season"],number)).fetchone()
        sources.need(not old or chapter_range(old["chapters"])==scope,
                     f"Tập {number} đã có phạm vi khác. Tạo số tập mới / mùa thay thế.")
        result.append(dict(number=number,chapters=scope,title=management.text(item.get("title",""),200),
                           episode=old["id"] if old else None,status="existing" if old else "new"))
    return result


def plan_ranges(db, data, proposed):
    rows = {r["number"]:dict(number=r["number"],chapters=r["chapters"]) for r in
            db.execute("SELECT number,chapters FROM episodes WHERE season=?",(data["season"],))}
    rows.update({r["number"]:r for r in proposed})
    coverage = {}
    for row in rows.values():
        scope = chapter_range(row["chapters"])
        if not scope:
            continue
        first,last = scope.split("–") if "–" in scope else (scope,scope)
        sources.need(int(last)-int(first)<=10000,"Phạm vi tập quá rộng.")
        for chapter in range(int(first),int(last)+1):
            coverage.setdefault(chapter,[]).append(row["number"])
    sources.need(not coverage or max(coverage)-min(coverage)<=10000,"Khoảng chương của mùa quá rộng.")
    return dict(missing=[n for n in range(min(coverage),max(coverage)+1) if n not in coverage] if coverage else [],
                overlaps=[dict(chapter=n,episodes=sorted(numbers)) for n,numbers in sorted(coverage.items()) if len(numbers)>1])


def scripts(db, data):
    from .workspace import parse_import
    from tools.story_pipeline.checks import count_words, script_text
    season(db,data)
    result, seen, total = [], set(), 0
    for item in items(data["files"]):
        sources.need(type(item["episode"]) is int and item["episode"]>0,"Chọn mã tập nguyên dương.")
        episode = sources.episode_row(db,dict(story=data["story"],episode=item["episode"]))
        sources.need(episode["season"]==data["season"] and episode["id"] not in seen,
                     "Mỗi tệp phải ánh xạ rõ tới một tập riêng thuộc mùa đã chọn.")
        seen.add(episode["id"])
        kind,name,raw,script = parse_import(item)
        total += len(raw)
        sources.need(total<=sources.TOTAL,"Lô kịch bản vượt 6 MiB; chia lô nhỏ hơn.")
        old = db.execute("SELECT id FROM versions WHERE episode=? AND kind=? AND filename=? AND original=? ORDER BY id LIMIT 1",
                         (episode["id"],kind,name,raw)).fetchone()
        parent = db.execute("SELECT max(id) FROM versions WHERE episode=?",(episode["id"],)).fetchone()[0]
        sources.need(parent is None or old is not None or item.get("sequential") is True,
                     "Tập đã có kịch bản. Xác nhận nhập biên tập nối tiếp; candidate thử nghiệm độc lập cần tập hoặc mùa riêng.")
        result.append(dict(episode=episode["id"],number=episode["number"],filename=name,kind=kind,
            chapters=chapter_range(episode["chapters"]),scope_label=chapter_range(episode["chapters"]) or "Chưa khai báo · nguồn chưa xác minh",
            sha256=hashlib.sha256(raw).hexdigest(),parent=parent,version=old[0] if old else None,
            sections=len(script["sections"]),narration_units=count_words(script_text(script)),
            status="identical" if old else "new"))
    return result


def exports(db, data):
    from .workspace import snapshot, encode
    from tools.story_pipeline.checks import script_text
    season(db,data)
    files, rows, seen, total = {}, [], set(), 0
    for item in items(data["items"]):
        sources.need(type(item["episode"]) is int and item["episode"]>0,"Chọn mã tập nguyên dương.")
        episode = sources.episode_row(db,dict(story=data["story"],episode=item["episode"]))
        version = item["version"]
        sources.need(type(version) is int and version>0 and episode["season"]==data["season"],
                     "Chọn đúng version đã lưu của tập thuộc mùa.")
        sources.need((episode["id"],version) not in seen,"Không chọn trùng tập/version trong gói.")
        seen.add((episode["id"],version))
        mode = item.get("mode","saved")
        sources.need(mode in {"saved","production"},"Chọn bản đã lưu hoặc bản sản xuất.")
        if mode == "production":
            sources.need(json.loads(episode["production"]).get("version")==version,
                         "Bản sản xuất đã đổi. Xem trước lại danh sách xuất.")
        script = snapshot(db,episode["id"],version)
        prefix = f"episode-{episode['id']}/version-{version}/"
        files[prefix+"script.json"] = encode(script)
        files[prefix+"narration.txt"] = (script_text(script)+"\n").encode("utf-8")
        row = dict(episode=episode["id"],number=episode["number"],version=version,mode=mode,
                   context_revision=None)
        if item.get("context") is True:
            context = sources.context_package(db,dict(story=data["story"],episode=episode["id"],
                expected=item.get("expected"),script_version=version,glossary=item.get("glossary") is True))
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(context["bytes"],validate=True))) as archive:
                files[prefix+"context.zip"] = zip_bytes({name:archive.read(name) for name in archive.namelist()})
            row["context_revision"] = item.get("expected")
        rows.append(row)
        total = sum(map(len,files.values()))
        sources.need(total<=MAX_EXPORT,"Gói vượt 12 MiB; xuất ít tập hơn.")
    manifest = dict(format="STUDIO_BATCH_EXPORT/v1",story_id=data["story"],season_id=data["season"],items=rows,
                    files={name:dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for name,raw in files.items()})
    return manifest, files


def execute(db, action, data):
    if action.startswith("batch_sources_"):
        from . import batch_sources
        return batch_sources.execute(db,action,data)
    sources.need(action in {"batch_source_preview","batch_source_apply","batch_bootstrap_preview",
        "batch_bootstrap_apply","batch_plan_preview","batch_plan_apply","batch_script_preview",
        "batch_script_apply","batch_export_preview","batch_export"},"Thao tác lô không hợp lệ.")
    if action in {"batch_source_preview","batch_source_apply"}:
        items(data["files"])
        result = sources.execute(db,action.replace("batch_",""),data)
        if action == "batch_source_preview":
            for document in result["documents"]:
                matches = {r[0] for r in db.execute("""SELECT d.chapter FROM source_revisions r
                    JOIN source_documents d ON d.id=r.document WHERE d.collection=? AND r.original_sha256=?""",
                    (data["collection"],document["original_sha256"]))}
                matches.update(d["chapter"] for d in result["documents"] if d["original_sha256"]==document["original_sha256"])
                document["duplicate_chapters"] = sorted(matches-{document["chapter"]})
        return result
    request = {k:v for k,v in data.items() if k not in {"token","confirm"}}
    if action.startswith("batch_bootstrap_"):
        report = bootstrap(db,request)
    elif action.startswith("batch_plan_"):
        report = plan(db,request)
    elif action.startswith("batch_script_"):
        report = scripts(db,request)
    elif action in {"batch_export_preview","batch_export"}:
        report, files = exports(db,request)
    else:
        raise ValueError("Thao tác lô không hợp lệ.")
    ranges = plan_ranges(db,request,report) if action.startswith("batch_plan_") else None
    token = sources.digest([action.removesuffix("_preview").removesuffix("_apply"),request,report,ranges])
    if action.endswith("_preview"):
        return dict(report=report,token=token,**({"ranges":ranges} if ranges is not None else {}))
    sources.need(data.get("confirm") is True and data.get("token")==token,
                 "Dữ liệu hoặc đích đã đổi. Xem trước và xác nhận lại lô.")
    if action == "batch_bootstrap_apply":
        manage(db,"story",dict(id=report["id"],title=report["title"],create=True,
                              language=report["language"],reference=report["reference"]))
        target = manage(db,"season",dict(story=report["id"],title=report["season"]))["season"]
        collection = sources.execute(db,"source_collection",dict(story=report["id"],
            title=report["collection"],language=report["language"],reference=report["reference"]))["collection"]
        return dict(story=report["id"],season=target,collection=collection)
    if action == "batch_plan_apply":
        sources.need(not ranges["overlaps"] or data.get("allow_overlap") is True,
                     "Có chương chồng lặp. Xem danh sách và xác nhận chồng lặp có chủ đích.")
        for row in report:
            if row["episode"] is None:
                cursor=db.execute("INSERT INTO episodes(story,season,number,chapters,ordering) VALUES(?,?,?,?,?)",
                    (data["story"],data["season"],row["number"],row["chapters"],row["number"]))
                manage(db,"episode",dict(episode=cursor.lastrowid,chapters=row["chapters"],
                    title=row["title"],ordering=row["number"]))
        return dict(episodes=plan(db,request))
    if action == "batch_script_apply":
        from .workspace import write_version
        versions=[]
        for item,row in zip(data["files"],report):
            versions.append(row["version"] if row["version"] else write_version(db,"import",{**item,"parent":row["parent"]})["version"])
        return dict(versions=versions)
    raw = zip_bytes({**files,"manifest.json":sources.packed(report)})
    return dict(filename="studio-batch-export.zip",bytes=base64.b64encode(raw).decode(),
                sha256=hashlib.sha256(raw).hexdigest(),manifest=report)
