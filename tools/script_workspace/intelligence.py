"""Local, artifact-bound story memory. Imported interpretations are never canonical facts."""
import base64
import copy
import json
import re
from uuid import uuid4

from jsonschema import Draft202012Validator
from tools.story_memory import memory_v0
from tools.story_pipeline import stages
from tools.story_retrieval import brief_retrieval_v1 as retrieval

from . import characters, sources, workbench
from .management import text

FORMAT = "STUDIO_MEMORY_IMPORT/v1"
STATES = {"unreviewed", "reviewed", "contested", "needs_check"}
CALLBACKS = {"none", "callback", "unresolved_thread", "possible_foreshadowing"}
MAX_SELECTED = 1000


def number(value, maximum=10000):
    sources.need(type(value) is int and 1<=value<=maximum,"Chương/cutoff phải là số nguyên dương trong giới hạn.")
    return value


def story(db, data):
    sources.need(db.execute("SELECT 1 FROM stories WHERE id=?",(data["story"],)).fetchone(),"Chọn đúng truyện.")


def source_locator(binding, reference, label):
    identity={k:binding[k] for k in ("story","collection","chapter","document_id","revision","representation","source_version")}
    identity.update(reference=reference)
    return dict(id="source:"+sources.digest(identity),label=label,**identity)


def source_binding(db, data, revision, representation):
    sources.need(representation in {"original", "prepared"},"Chọn rõ byte nguồn gốc hoặc byte đã chuẩn bị.")
    row=sources.revision_row(db,data,revision)
    raw=row[representation]
    version=row[representation+"_sha256"]
    manifest=dict(contract_version=sources.adapter.CONTRACT_VERSION,story_id=data["story"],stream_id=row["stream"],
        source_language=row["language"],documents=[dict(document_id=row["canonical_id"],order=row["chapter"],path="chapter.txt",expected_sha256=version)])
    ingested=sources.ingest_bytes(manifest,{"chapter.txt":raw})
    doc=ingested.documents[0]
    passages=[dict(id=s["position"]["display"],canonical_id=s["id"],text=ingested.segment_text(s["id"]),
                   reference=ingested.passage_ref(s["id"])) for s in doc.segments if ingested.segment_text(s["id"]).strip()]
    binding=dict(story=data["story"],collection=row["collection"],stream=row["stream"],language=row["language"],
        edition=sources.collection(db,data)["edition"],revision=revision,document_id=row["canonical_id"],chapter=row["chapter"],
        representation=representation,source_version=version,version_semantics="sha256_of_exact_M3_input_bytes")
    for passage in passages:
        passage["locator"]=source_locator(binding,passage["reference"],passage["id"])
    return binding,passages


def validate_brief(brief):
    from .workspace import ROOT
    schema=json.loads((ROOT/"schemas/story_pipeline/story_brief_v0.schema.json").read_text(encoding="utf8"))
    error=next(Draft202012Validator(schema).iter_errors(brief),None)
    sources.need(error is None,"Không đúng Chapter Story Brief v0: "+(error.message[:300] if error else ""))
    number(brief["chapter_order"])
    ids=[c["id"] for c in brief["characters"]]
    sources.need(len(ids)==len(set(ids)),"Trùng mã nhân vật trong Brief.")
    events=[e["id"] for e in brief["events"]]
    sources.need(len(events)==len(set(events)),"Trùng mã sự kiện trong Brief.")
    sources.need(all(set(e["participants"])<=set(ids) for e in brief["events"]) and
                 all(set(r["between"])<=set(ids) for r in brief["relationships"]),"Tham chiếu nhân vật không thuộc Brief.")
    sources.need(len(retrieval.render_items(brief))<=1000,"Tối đa 1.000 mục trong một Brief; không tự cắt.")


def import_preview(db, data):
    story(db,data)
    files=data["files"]
    sources.need(isinstance(files,list) and 1<=len(files)<=25,"Chọn từ 1 đến 25 tệp mỗi lô.")
    total=0;proposals=[]
    for f in files:
        filename=text(f["filename"],255)
        sources.need(re.fullmatch(r"[^/\\:\x00-\x1f]{1,255}",filename),"Tên tệp không an toàn.")
        raw=sources.payload(f["bytes"]);total+=len(raw)
        sources.need(total<=6*1024*1024,"Lô vượt 6 MiB; chia nhỏ và xem trước lại.")
        value=json.loads(raw.decode("utf-8-sig"))
        sources.need(isinstance(value,dict),"Brief cần một đối tượng JSON.")
        wrapped=value.get("format")==memory_v0.MEMORY_FORMAT
        sources.need("format" not in value or wrapped,"Định dạng bộ nhớ không hỗ trợ.")
        if wrapped:sources.need(set(value)<={"format","chapter_order","source_version","brief_fingerprint","producer","brief","story_id","stream_id","document_id","source_language"},"Wrapper có trường ngoài hợp đồng; không đưa thông tin chưa rõ scope vào ngữ cảnh.")
        brief=value.get("brief") if wrapped else value
        validate_brief(brief)
        n=brief["chapter_order"]
        if wrapped:sources.need(value.get("chapter_order")==n,"Chương của wrapper khác Brief.")
        declaration=value if wrapped else f.get("provenance",{})
        sources.need(isinstance(declaration,dict),"Xuất xứ cần là đối tượng JSON.")
        sources.need(not declaration.get("story_id") or declaration["story_id"]==data["story"],"Artifact khai báo truyện khác.")
        version=declaration.get("source_version")
        sources.need(version is None or isinstance(version,str),"source_version phải là chuỗi hash hoặc chưa biết.")
        binding=None;passages=[];status="unverified";reason="Chưa xác minh nguồn gốc/byte nguồn; loại khỏi evidence delivery."
        if f.get("revision") is not None:
            binding,passages=source_binding(db,data,f["revision"],f.get("representation","original"))
            sources.need(binding["chapter"]==n,"Chương của nguồn không khớp Brief.")
            for key in ("stream_id","document_id","source_language"):
                target={"stream_id":"stream","document_id":"document_id","source_language":"language"}[key]
                sources.need(not declaration.get(key) or declaration[key]==binding[target],"Danh tính stream/document/ngôn ngữ không khớp nguồn.")
            if version:
                sources.need(isinstance(version,str) and re.fullmatch(r"[0-9a-f]{64}",version) and version==binding["source_version"],
                    "source_version phải khớp SHA-256 của đúng byte input M3 đã chọn; không dùng fingerprint Brief hoặc hash loại khác.")
            by_id={p["id"]:p for p in passages}
            refs=[(i.evidence,i.quote) for i in retrieval.render_items(brief)]
            refs.append((brief["closing_hook"]["evidence"],brief["closing_hook"]["quote"] or ""))
            for evidence,quote in refs:
                sources.need(all(pid in by_id for pid in evidence),"Tham chiếu không thuộc đúng chương/phiên bản nguồn; không tự ánh xạ lại.")
                if quote:sources.need(stages.quote_in_passages(quote,[by_id[pid]["text"] for pid in evidence]),"Trích dẫn không thuộc đúng passage đã ghim.")
            if version:
                status="verified";reason="Danh tính do lựa chọn tường minh; hash byte và locator được giải quyết. Diễn giải vẫn do mô hình đề xuất."
        elif version:
            sources.need(isinstance(version,str),"source_version không hợp lệ.")
        meta=dict(source_version=version,brief_fingerprint=declaration.get("brief_fingerprint"),producer=declaration.get("producer"),
            producer_metadata={k:v for k,v in declaration.items() if k!="brief"},brief_content_sha256=retrieval.brief_sha256(brief),
            identity_origin="explicit_story_collection_selection",generation_input_usage_verified=False)
        sources.need(len(workbench.packed(meta))<=16000,"Metadata xuất xứ vượt 16 KiB.")
        payload=dict(format=FORMAT,filename=filename,chapter=n,brief=brief,binding=binding,status=status,reason=reason,metadata=meta)
        digest=sources.digest(payload)
        prior=db.execute("SELECT id FROM memory_artifacts WHERE story=? AND sha256=? AND payload_sha256=?",(data["story"],workbench.sha(raw),digest)).fetchone()
        proposals.append(dict(payload=payload,raw=raw,sha256=workbench.sha(raw),payload_sha256=digest,existing=prior[0] if prior else None))
    report=[dict(chapter=p["payload"]["chapter"],filename=p["payload"]["filename"],sha256=p["sha256"],status=p["payload"]["status"],
        reason=p["payload"]["reason"],binding=p["payload"]["binding"],metadata=p["payload"]["metadata"],existing=p["existing"]) for p in proposals]
    return proposals,dict(items=report,token=sources.digest(report))


def artifact(db, data, identity, cutoff=10000):
    row=db.execute("SELECT * FROM memory_artifacts WHERE id=? AND story=? AND chapter<=?",(identity,data["story"],cutoff)).fetchone()
    sources.need(row is not None,"Artifact không thuộc truyện.")
    sources.need(workbench.sha(row["original"])==row["sha256"],"Byte artifact không khớp hash.")
    payload=json.loads(row["payload"])
    sources.need(sources.digest(payload)==row["payload_sha256"],"Snapshot artifact không khớp hash.")
    return dict(row,payload=payload)


def review(db, identity, cutoff):
    latest=db.execute("SELECT max(revision) FROM memory_reviews WHERE artifact=?",(identity,)).fetchone()[0] or 0
    row=db.execute("SELECT revision,data FROM memory_reviews WHERE artifact=? AND known_through<=? ORDER BY revision DESC LIMIT 1",(identity,cutoff)).fetchone()
    return dict(expected_revision=latest,visible_revision=row[0] if row else 0,**(json.loads(row[1]) if row else dict(items={},identities={},known_through=0)))


def eligible(db, data):
    story(db,data);cutoff=number(data["cutoff"])
    ids=data["artifacts"]
    sources.need(isinstance(ids,list) and 1<=len(ids)<=MAX_SELECTED and len(ids)==len(set(ids)),"Chọn rõ 1–1.000 artifact độc lập.")
    sources.collection(db,data)
    values=[];excluded=[];chapters=set();payload_bytes=0;source_bytes=0
    for identity in ids:
        # Inspect metadata before loading text: future/unknown input never reaches rendering or indexing.
        row=db.execute("SELECT chapter,status,collection,length(CAST(payload AS BLOB)) AS bytes FROM memory_artifacts WHERE id=? AND story=?",(identity,data["story"])).fetchone()
        sources.need(row is not None,"Artifact không thuộc truyện.")
        if row["chapter"]>cutoff:continue
        if row["status"]!="verified":excluded.append(dict(id=identity,reason="unverified"));continue
        sources.need(row["collection"]==data["collection"],"Không trộn edition/bộ nguồn hoặc stream.")
        payload_bytes+=row["bytes"]
        sources.need(payload_bytes<=6*1024*1024,"Bộ nhớ đã chọn vượt 6 MiB; thu hẹp cutoff.")
        item=artifact(db,data,identity);p=item["payload"];binding=p["binding"]
        current,passages=source_binding(db,data,binding["revision"],binding["representation"])
        source_bytes+=sum(len(p["text"].encode()) for p in passages)
        sources.need(source_bytes<=32*1024*1024,"Nguồn đã chọn vượt 32 MiB; thu hẹp cutoff trước khi lập chỉ mục.")
        sources.need(current==binding,"Danh tính/phiên bản nguồn đã đổi; không ánh xạ lại artifact.")
        sources.need(item["chapter"] not in chapters,"Có nhiều Brief độc lập cùng chương; chọn tường minh một bản mỗi chương.")
        chapters.add(item["chapter"])
        item.update(passages=passages,review=review(db,identity,cutoff));values.append(item)
    values.sort(key=lambda v:v["chapter"])
    sources.need(sum(len(workbench.packed(v["payload"])) for v in values)<=6*1024*1024,"Bộ nhớ đã chọn vượt 6 MiB; thu hẹp phạm vi.")
    return values,excluded


def views(db, data):
    values,excluded=eligible(db,data);cutoff=data["cutoff"]
    briefs=memory_v0.as_of([v["payload"]["brief"] for v in values],cutoff)
    metadata=json.loads(db.execute("SELECT metadata FROM stories WHERE id=?",(data["story"],)).fetchone()[0])
    owners=characters.scoped(metadata.get("character_workspace",{}).get("characters",[]),cutoff)
    owner_by_id={c["id"]:c for c in owners}
    items=[];roster={};history=[]
    for value,brief in zip(values,briefs):
        n=value["chapter"];r=value["review"];mapping=r["identities"]
        for c in brief["characters"]:
            cid=mapping.get(c["id"]);owner=owner_by_id.get(cid)
            key=cid if owner else value["id"]+":"+c["id"]
            entry=roster.setdefault(key,dict(key=key,romanized_name=owner["display"] if owner else c["romanized_name"],refs=[]))
            entry["refs"].append(f"c{n}.{c['id']}")
            history.append(dict(artifact=value["id"],chapter=n,local_id=c["id"],character=key,identity_status="owner_mapped" if owner else "unresolved",
                display=owner["display"] if owner else c["romanized_name"],facts=c["facts"],imported_names=dict(name=c["name"],romanized_name=c["romanized_name"],aliases=c["aliases"])))
        evidence={p["id"]:p for p in value["passages"]}
        for item in retrieval.render_items(brief):
            annotation=r["items"].get(item.ref,dict(state="unreviewed",callback="none",notes=""))
            event=next((e for e in brief["events"] if item.kind=="event" and item.ref==f"c{n}.{e['id']}"),None)
            local_characters=(event["participants"] if event else
                [item.ref.split(".")[1]] if item.kind=="fact" else brief["relationships"][int(item.ref.split(".R")[1])-1]["between"])
            items.append(dict(id=value["id"]+"/"+item.ref,artifact=value["id"],ref=item.ref,chapter=n,kind=item.kind,text=item.summary,
                epistemic=item.epistemic,importance=item.importance,annotation=annotation,evidence=[evidence[p] for p in item.evidence],
                participants=[mapping.get(c,value["id"]+":"+c) if mapping.get(c) in owner_by_id else value["id"]+":"+c for c in local_characters],
                narration_order=brief["events"].index(event)+1 if event else None,chronology="unknown; chapter/narration order is not story-time chronology"))
    relationships=memory_v0.relationship_timeline(briefs,dict(characters=list(roster.values())))
    for rel in relationships:
        rel["observations"]=[i for i in items if i["kind"]=="relationship" and set(i["participants"])==set(rel["between"])]
    return dict(values=values,items=items,characters=history,relationships=relationships,owners=[dict(id=c["id"],display=c["display"]) for c in owners],excluded=excluded)


def execute(db, action, data):
    story(db,data)
    if action in {"intelligence_import_preview","intelligence_import_apply"}:
        proposals,report=import_preview(db,data)
        if action.endswith("preview"):return report
        sources.need(data.get("confirm") is True and data.get("token")==report["token"],"Nguồn/ánh xạ hoặc artifact đã đổi; xem trước lại.")
        ids=[]
        for p in proposals:
            if p["existing"]:ids.append(p["existing"]);continue
            identity=uuid4().hex;v=p["payload"];binding=v["binding"] or {}
            db.execute("INSERT INTO memory_artifacts(id,story,chapter,collection,source_revision,status,payload,original,sha256,payload_sha256) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (identity,data["story"],v["chapter"],binding.get("collection"),binding.get("revision"),v["status"],workbench.packed(v).decode(),p["raw"],p["sha256"],p["payload_sha256"]))
            ids.append(identity)
        return dict(artifacts=ids)
    if action=="intelligence_catalog":
        cutoff=number(data["cutoff"]);offset=data.get("offset",0)
        sources.need(type(offset) is int and 0<=offset<=100000,"Trang không hợp lệ.")
        clause="";args=[data["story"],cutoff]
        if data.get("collection"):
            sources.collection(db,data);clause=" AND (collection=? OR collection IS NULL)";args.append(data["collection"])
        rows=[dict(r) for r in db.execute("SELECT id,chapter,collection,source_revision,status,sha256,created FROM memory_artifacts WHERE story=? AND chapter<=?"+clause+" ORDER BY chapter,id LIMIT 50 OFFSET ?",[*args,offset])]
        count=db.execute("SELECT count(*) FROM memory_artifacts WHERE story=? AND chapter<=?"+clause,args).fetchone()[0]
        packages=[dict(r) for r in db.execute("SELECT id,collection,cutoff,sha256,created FROM memory_contexts WHERE story=? AND cutoff<=?"+clause+" ORDER BY rowid DESC LIMIT 50",args)]
        templates=[dict(id=t["id"],title=t["payload"]["title"]) for t in workbench.builtins() if t["payload"]["strategy"]=="direct"]
        for r in db.execute("SELECT id FROM workbench_artifacts WHERE story=? AND kind='template' ORDER BY rowid DESC LIMIT 100",(data["story"],)):
            t=workbench.artifact(db,r[0],data["story"],"template")
            if t["payload"]["strategy"]=="direct":templates.append(dict(id=t["id"],title=t["payload"]["title"]))
        return dict(artifacts=rows,total=count,offset=offset,packages=packages,templates=templates,research_status="M4 not selected; M5 prototype; M6 brief lexical baseline; M9 paused/not evaluated")
    if action=="intelligence_original":
        value=artifact(db,data,data["id"],number(data["cutoff"]))
        return dict(filename=value["payload"]["filename"],bytes=base64.b64encode(value["original"]).decode(),sha256=value["sha256"],status=value["status"])
    if action=="intelligence_views":
        result=views(db,data)
        state=data.get("state","");kind=data.get("kind","");character=data.get("character","")
        selected_chapter=data.get("chapter")
        if selected_chapter is not None:number(selected_chapter)
        items=[i for i in result["items"] if (not state or i["annotation"]["state"]==state) and (not kind or i["kind"]==kind) and (not character or character in i["participants"]) and (selected_chapter is None or i["chapter"]==selected_chapter)]
        offset=data.get("offset",0)
        sources.need(type(offset) is int and 0<=offset<=100000,"Trang không hợp lệ.")
        if data.get("item_ref"):
            matches=[n for n,i in enumerate(items) if i["ref"]==data["item_ref"]]
            sources.need(len(matches)==1,"Mục cần đọc không xác định duy nhất trong các artifact đã chọn.")
            offset=(matches[0]//50)*50
        page=items[offset:offset+50];visible={i["artifact"] for i in page}
        response=dict(items=page,total=len(items),page_extent=max(len(items),len(result["characters"]),len(result["relationships"])),offset=offset,characters=result["characters"][offset:offset+50],
            relationships=result["relationships"][offset:offset+50],owners=result["owners"],excluded=result["excluded"],
            reviews={v["id"]:v["review"] for v in result["values"] if v["id"] in visible},policy="Imported interpretations; resolved locators do not establish truth. No alias-based identity merges.")
        sources.need(len(workbench.packed(response))<=workbench.PACKAGE_LIMIT,"Trang vượt 8 MiB; lọc hẹp hơn.")
        return response
    if action=="intelligence_review":
        cutoff=number(data["cutoff"]);v=artifact(db,data,data["id"],cutoff)
        sources.need(v["chapter"]<=cutoff,"Artifact ngoài cutoff.")
        previous=review(db,v["id"],10000)
        sources.need(type(data["revision"]) is int and data["revision"]==previous["expected_revision"],"Phiếu đã đổi ở cửa sổ khác; giữ bản sửa và tải lại.")
        sources.need(cutoff>=previous["known_through"],"Không hạ cutoff của ghi chú sau; nâng cutoff trước khi sửa.")
        refs={i.ref for i in retrieval.render_items(v["payload"]["brief"])}
        items=data["items"];mapping=data["identities"]
        sources.need(isinstance(items,dict) and set(items)<=refs and isinstance(mapping,dict),"Mục không thuộc đúng snapshot Brief.")
        for note in items.values():
            sources.need(isinstance(note,dict) and set(note)=={"state","callback","notes"} and note["state"] in STATES and note["callback"] in CALLBACKS,"Trạng thái/callback thủ công không hợp lệ.")
            text(note["notes"],2000)
        metadata=json.loads(db.execute("SELECT metadata FROM stories WHERE id=?",(data["story"],)).fetchone()[0])
        owners={c["id"] for c in characters.scoped(metadata.get("character_workspace",{}).get("characters",[]),cutoff)}
        sources.need(set(mapping)<={c["id"] for c in v["payload"]["brief"]["characters"]} and all(i in owners for i in mapping.values()) and len(set(mapping.values()))==len(mapping),"Ánh xạ cần mã nhân vật hợp lệ, không mơ hồ; không gộp theo alias.")
        payload=dict(items=items,identities=mapping,known_through=cutoff)
        sources.need(len(workbench.packed(payload))<=256*1024,"Phiếu vượt 256 KiB.")
        db.execute("INSERT INTO memory_reviews(artifact,revision,known_through,data) VALUES(?,?,?,?)",(v["id"],data["revision"]+1,cutoff,workbench.packed(payload).decode()))
        return review(db,v["id"],cutoff)
    from . import intelligence_context
    return intelligence_context.execute(db,action,data)
