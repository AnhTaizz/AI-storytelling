"""Process-local, fully verified source plans; v5 revisions remain the durable truth."""
import base64
import copy
import hashlib
import json
from collections import OrderedDict
from uuid import UUID, uuid4, uuid5

import yaml

from . import sources

PLANS = OrderedDict()
MAX_PLANS = 8
MAX_FILES = 2000
MAX_TOTAL = 64 * 1024 * 1024
BATCH_BYTES = 3 * 1024 * 1024


def snapshot(db, collection):
    documents = {tuple(r) for r in db.execute(
        "SELECT id,chapter,canonical_id FROM source_documents WHERE collection=?",(collection,))}
    revisions = {(r[0],r[1],r[2],r[3],json.loads(r[4]).get("batch_plan_id")) for r in db.execute(
        """SELECT r.id,d.chapter,d.canonical_id,r.fingerprint,r.provenance
        FROM source_revisions r JOIN source_documents d ON d.id=r.document WHERE d.collection=?""",(collection,))}
    return documents,revisions


def metadata(db, request):
    return sources.collection(db,request)


def manifest_bytes(data):
    if "manifest" not in data:
        return None,None
    sources.need(isinstance(data["manifest"],dict) and isinstance(data["manifest"].get("bytes"),str),
                 "Manifest đã chọn cần byte JSON/YAML hợp lệ; không tự chuyển sang TXT thuần.")
    raw = sources.payload(data["manifest"]["bytes"])
    try:
        manifest = yaml.safe_load(raw.decode("utf-8-sig"))
        sources.adapter.validate_manifest(manifest)
    except (yaml.YAMLError,sources.adapter.IngestionError) as exc:
        raise ValueError(f"Manifest không hợp lệ: {exc}") from exc
    return raw,manifest


def begin(db, data):
    current = metadata(db,data)
    files = data["files"]
    sources.need(isinstance(files,list) and 0<len(files)<=MAX_FILES,"Chọn 1–2.000 tệp chương.")
    layout = data.get("layout","keep")
    sources.need(layout in sources.prepare_source.LAYOUTS,"Bố cục không hợp lệ.")
    raw,manifest = manifest_bytes(data)
    paths,orders,total = set(),set(),0
    entries = []
    if manifest:
        sources.need(manifest["story_id"]==data["story"] and manifest["source_language"]==current["language"],
                     "Manifest khác truyện hoặc ngôn ngữ bộ nguồn.")
        sources.need(current["stream"] in (None,manifest["stream_id"]),"Manifest khác stream đã lưu; chọn bộ nguồn riêng.")
        expected = {d["path"]:d for d in manifest["documents"]}
        sources.need(len(expected)==len(manifest["documents"]),"Manifest trùng đường dẫn.")
    else:
        expected = None
    for item in files:
        path = sources.safe_path(item["path"])
        folded = path.casefold()
        sources.need(not any(folded==p or folded.startswith(p+"/") or p.startswith(folded+"/") for p in paths),
                     "Trùng đường dẫn hoặc xung đột thư mục trên Windows.")
        paths.add(folded)
        size,sha = item["size"],item["sha256"]
        sources.need(type(size) is int and 0<size<=sources.LIMIT and isinstance(sha,str) and
                     sources.re.fullmatch("[0-9a-f]{64}",sha),"Kích thước hoặc SHA256 tệp không hợp lệ.")
        total += size
        sources.need(total<=MAX_TOTAL,"Tổng nguồn vượt 64 MiB.")
        if expected is not None:
            sources.need(path in expected,"Tệp ngoài manifest.")
            entry = copy.deepcopy(expected[path])
            sources.need(sha==entry["expected_sha256"],"SHA256 không khớp manifest.")
        else:
            order = sources.number(item["order"])
            previous = db.execute("SELECT canonical_id FROM source_documents WHERE collection=? AND chapter=?",
                                  (current["id"],order)).fetchone()
            entry = dict(path=path,order=order,document_id=previous[0] if previous else
                         "doc-"+uuid5(UUID(current["id"]),str(order)).hex,expected_sha256=sha)
        order = sources.number(entry["order"])
        sources.need(order not in orders,"Trùng số chương trong toàn bộ lựa chọn.")
        orders.add(order)
        old = db.execute("SELECT chapter,canonical_id FROM source_documents WHERE collection=? AND (chapter=? OR canonical_id=?)",
                         (current["id"],order,entry["document_id"])).fetchall()
        sources.need(not old or (len(old)==1 and tuple(old[0])==(order,entry["document_id"])),
                     "Danh tính tài liệu / chương xung đột nguồn đã lưu.")
        entries.append({**entry,"size":size})
    sources.need(expected is None or {e["path"] for e in entries}==set(expected),"Thiếu tệp theo manifest.")
    docs,revisions = snapshot(db,current["id"])
    extent = orders | {r[1] for r in docs}
    sources.need(max(extent)-min(extent)<=10000,"Khoảng chương toàn bộ lựa chọn quá rộng; chưa ghi lô nào.")
    batches,group,volume = [],[],0
    for entry in entries:
        if len(group)==25 or volume+entry["size"]>BATCH_BYTES:
            batches.append(group);group=[];volume=0
        group.append(entry);volume+=entry["size"]
    if group:
        batches.append(group)
    duplicate = {}
    for row in db.execute("""SELECT DISTINCT r.original_sha256,d.chapter FROM source_revisions r
        JOIN source_documents d ON d.id=r.document WHERE d.collection=?""",(current["id"],)):
        duplicate.setdefault(row[0],set()).add(row[1])
    for entry in entries:
        duplicate.setdefault(entry["expected_sha256"],set()).add(entry["order"])
    identity = uuid4().hex
    plan = dict(id=identity,database=db.execute("PRAGMA database_list").fetchone()[2],story=data["story"],
                collection=current,stream=manifest["stream_id"] if manifest else current["stream"] or "stream-"+current["id"],
                layout=layout,manifest=manifest,manifest_raw=raw,entries=entries,batches=batches,
                baseline_documents=docs,baseline_revisions=revisions,verified={},authorized=set(),
                missing=[n for n in range(min(extent),max(extent)+1) if n not in extent],
                duplicates={e["path"]:sorted(duplicate[e["expected_sha256"]]-{e["order"]}) for e in entries})
    PLANS[identity] = plan
    while len(PLANS)>MAX_PLANS:
        PLANS.popitem(last=False)
    return summary(plan)


def summary(plan):
    return dict(id=plan["id"],collection=plan["collection"],stream=plan["stream"],layout=plan["layout"],
                manifest_sha256=hashlib.sha256(plan["manifest_raw"]).hexdigest() if plan["manifest_raw"] else None,
                batches=[[e["path"] for e in batch] for batch in plan["batches"]],
                documents=plan["entries"],missing=plan["missing"],duplicates=plan["duplicates"],
                verified=sorted(plan["verified"]),complete=len(plan["verified"])==len(plan["batches"]))


def get_plan(db, data):
    plan = PLANS.get(data.get("plan"))
    sources.need(plan is not None,"Preview đã hết hạn / máy chủ đã khởi động lại. Chọn lại tệp và xem trước toàn bộ.")
    sources.need(db.execute("PRAGMA database_list").fetchone()[2]==plan["database"],"Preview thuộc thư viện khác.")
    current = metadata(db,dict(story=plan["story"],collection=plan["collection"]["id"]))
    expected = dict(plan["collection"])
    if plan["authorized"] and expected["stream"] is None:
        expected["stream"] = plan["stream"] if current["stream"] is not None else None
    sources.need(current==expected,"Thông tin bộ nguồn đã đổi sau preview. Xem trước lại; không tự cấp quyền bằng token mới.")
    docs,revisions = snapshot(db,current["id"])
    allowed = {(d["chapter"],d["document_id"],d["fingerprint"]) for index in plan["authorized"]
               for d in plan["verified"][index]}
    sources.need(plan["baseline_documents"]<=docs and plan["baseline_revisions"]<=revisions,
                 "Nguồn gốc đã thay đổi. Xem trước lại.")
    sources.need(all((r[1],r[2],r[3]) in allowed and r[4]==plan["id"] for r in revisions-plan["baseline_revisions"]),
                 "Có revision ngoài kế hoạch được lưu ở cửa sổ khác. Xem trước lại.")
    sources.need(all(any(d[1]==a[0] and d[2]==a[1] for a in allowed) for d in docs-plan["baseline_documents"]),
                 "Danh tính tài liệu ngoài kế hoạch đã đổi.")
    return plan


def request(plan, index, data):
    sources.need(type(index) is int and 0<=index<len(plan["batches"]),"Chỉ số lô không hợp lệ.")
    expected = {e["path"]:e for e in plan["batches"][index]}
    uploaded = data["files"]
    sources.need(isinstance(uploaded,list) and len(uploaded)==len(expected) and
                 {f["path"] for f in uploaded}==set(expected),"Tệp của lô không khớp kế hoạch đã xem.")
    for item in uploaded:
        raw = sources.payload(item["bytes"])
        entry = expected[item["path"]]
        sources.need(len(raw)==entry["size"] and hashlib.sha256(raw).hexdigest()==entry["expected_sha256"],
                     "Byte / SHA256 khác kế hoạch hoặc manifest. Chưa xác minh đủ, không được ghi lô.")
    result = dict(story=plan["story"],collection=plan["collection"]["id"],layout=plan["layout"],
                  files=[dict(path=f["path"],bytes=f["bytes"],order=expected[f["path"]]["order"]) for f in uploaded])
    if plan["manifest"]:
        subset = {**plan["manifest"],"documents":[{k:v for k,v in e.items() if k!="size"} for e in plan["batches"][index]]}
        result["manifest"] = dict(bytes=base64.b64encode(sources.packed(subset)).decode())
    return result


def completed(db, plan, index):
    documents = plan["verified"].get(index,[])
    return [db.execute("""SELECT r.id FROM source_revisions r JOIN source_documents d ON d.id=r.document
        WHERE d.collection=? AND d.chapter=? AND d.canonical_id=? AND r.fingerprint=?""",
        (plan["collection"]["id"],d["chapter"],d["document_id"],d["fingerprint"])).fetchone() for d in documents]


def execute(db, action, data):
    sources.need(action in {"batch_sources_begin","batch_sources_verify","batch_sources_apply","batch_sources_status"},
                 "Thao tác kế hoạch nguồn không hợp lệ.")
    if action=="batch_sources_begin":
        return begin(db,data)
    plan = get_plan(db,data)
    if action=="batch_sources_status":
        return dict(**summary(plan),completed=[i for i in plan["verified"] if all(completed(db,plan,i))])
    index = data["index"]
    req = request(plan,index,data)
    if action=="batch_sources_apply":
        sources.need(data.get("confirm") is True and len(plan["verified"])==len(plan["batches"]),
                     "Cần xác minh và xem trước đủ tất cả lô trước khi ghi lô đầu tiên.")
        sources.need(all(all(completed(db,plan,i)) for i in range(index)),"Hoàn tất lô trước trước khi tiếp tục.")
        if plan["manifest_raw"] and all(all(completed(db,plan,i)) for i in plan["verified"]):
            original_found = any(json.loads(row[0]).get("manifest_bytes")==base64.b64encode(plan["manifest_raw"]).decode()
                for row in db.execute("""SELECT r.provenance FROM source_revisions r JOIN source_documents d
                    ON d.id=r.document WHERE d.collection=?""",(plan["collection"]["id"],)))
            sources.need(original_found,"Revision đã có nhưng không lưu đúng manifest gốc này. Tạo bộ nguồn riêng; không ghi đè xuất xứ.")
        saved = completed(db,plan,index)
        if all(saved):
            return dict(revisions=[r[0] for r in saved],recovered=True)
    report = sources.execute(db,"source_preview",req)
    sources.need(not report["errors"]," · ".join(report["errors"]))
    documents = [{k:v for k,v in d.items() if k!="passages"} for d in report["documents"]]
    for d in documents:
        d["duplicate_chapters"] = plan["duplicates"][d["path"]]
    if action=="batch_sources_verify":
        plan["verified"][index] = documents
        return {**summary(plan),"documents":documents}
    sources.need([(d["document_id"],d["fingerprint"]) for d in documents]==
                 [(d["document_id"],d["fingerprint"]) for d in plan["verified"][index]],"Nội dung chuẩn bị đã đổi. Xem trước lại.")
    plan["authorized"].add(index)
    return sources.execute(db,"source_apply",dict(**req,token=report["token"]),original_manifest=plan["manifest_raw"],batch_plan=plan["id"])
