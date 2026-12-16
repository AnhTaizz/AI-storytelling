"""Cutoff-first adapters over the accepted Brief lexical baseline; no new retrieval engine."""
import base64
import copy
import io
import json
import zipfile
from uuid import uuid4

from tools.story_retrieval import brief_retrieval_v1 as baseline, adaptive_evidence_v1 as advisory
from tools.story_pipeline.source import Passage
from . import intelligence as memory, characters, sources, workbench

FORMAT = "STUDIO_EVIDENCE_PACKAGE/v1"
LOCATOR_POLICY = "Positional labels are local to an exact document/revision/representation. Equal labels do not establish equal passages."


def reconcile_sources(bindings, manifest):
    """Reconcile revision identity, then check the hash for its declared representation."""
    documents={d["chapter"]:d for d in manifest["documents"]}
    document_ids={d["document_id"]:d for d in manifest["documents"]}
    for binding in bindings:
        document=documents.get(binding["chapter"]) or document_ids.get(binding["document_id"])
        if document is None:continue
        compatible=(binding["chapter"]==document["chapter"] and binding["story"]==manifest["story_id"] and binding["collection"]==manifest["collection"]["id"] and
                    binding["document_id"]==document["document_id"] and binding["revision"]==document["revision"])
        representation=binding["representation"]
        sources.need(compatible and representation in {"original","prepared"} and
            binding["source_version"]==document.get(representation+"_sha256"),
            f"Xung đột chương {binding['chapter']}: bộ nhớ revision #{binding['revision']} ({binding['document_id']}, {representation}); "
            f"nguồn đã chọn revision #{document['revision']} ({document['document_id']}, {document['role']}). "
            "Chọn lại đúng revision nguồn hoặc Brief tương thích; không tự gắn lại Brief.")


def current_locators(manifest):
    result=[]
    for document in manifest["documents"]:
        binding=dict(story=manifest["story_id"],collection=manifest["collection"]["id"],chapter=document["chapter"],
            document_id=document["document_id"],revision=document["revision"],representation="prepared",source_version=document["prepared_sha256"])
        result.extend(dict(role=document["role"],**memory.source_locator(binding,p["reference"],p["label"])) for p in document["passages"])
    return result


def task_retrieval(db, payload):
    result=copy.deepcopy(payload["retrieval"])
    if result.get("locator_policy")==LOCATOR_POLICY:return result
    # Older v1 archives remain byte-identical. Qualify labels only in this new run.
    lookup={}
    for entry in payload["observed"]["memories"]:
        binding=entry["record"]["binding"]
        actual,passages=memory.source_binding(db,binding,binding["revision"],binding["representation"])
        sources.need(actual==binding,"Danh tính nguồn gói cũ đã đổi; tạo và đọc lại gói tương thích trước khi chuẩn bị tác vụ.")
        lookup.update({p["id"]:p["locator"] for p in passages})
    for passage in result["evidence"]:
        label=passage["id"];passage.update(id=lookup[label]["id"],label=label,locator=lookup[label])
    for item in result["results"]:
        item["evidence_labels"]=list(item["evidence"])
        item["evidence"]=[lookup[label]["id"] for label in item["evidence"]]
    for item in result["omitted"]:
        label=item["id"];item.update(id=lookup[label]["id"],label=label,locator=lookup[label])
    result["locator_policy"]=LOCATOR_POLICY
    return result


def compact_evidence(saved, payload, retrieval):
    """Build compact generation-only evidence separate from full audit provenance."""
    selected = [
        dict(
            id=item["id"],
            label=item.get("label", item["id"]),
            chapter=item.get("binding", {}).get("chapter") or item.get("locator", {}).get("chapter"),
            text=item["text"],
        )
        for item in retrieval.get("evidence", [])
    ]
    return dict(
        format="STUDIO_COMPACT_EVIDENCE/v1",
        package_id=saved["id"],
        package_sha256=saved["sha256"],
        cutoff=payload["cutoff"],
        historical_recap=copy.deepcopy(payload["historical_recap"]),
        selected_evidence=selected,
        owner_notes=payload["owner_notes"],
        owner_reviewed_selection=True,
        semantic_truth_verified=False,
        policy="Compact generation context only; complete audit provenance stays in memory_evidence_binding. Advisory only, never overrides current source.",
    )


def inspect(db, data):
    values,excluded=memory.eligible(db,data)
    cutoff=data["cutoff"]
    sources.need(values,"Chưa có Brief đã xác minh trong cutoff/bộ nguồn đã chọn.")
    briefs=[v["payload"]["brief"] for v in values]
    languages={v["payload"]["binding"]["language"] for v in values}
    sources.need(len(languages)==1,"Không trộn ngôn ngữ nguồn.")
    query=sources.text(data["query"],1000)
    sources.need(query.strip(),"Nhập câu hỏi truy xuất.")
    language=sources.text(data.get("brief_language","vi"),20)
    k=memory.number(data.get("k",10),50);budget=memory.number(data.get("max_passages",20),100)
    chars=memory.number(data.get("characters",20000),200000)
    strategy=data.get("strategy","brief_bm25_v1")
    sources.need(strategy in {"brief_bm25_v1","entity_dossier"},"Chỉ dùng baseline lexical/dossier; không bật dense hoặc experimental route.")
    passages=[Passage(p["id"],p["text"].strip()) for v in values for p in v["passages"]]
    # build_brief_corpus rejects gaps and ambiguous chapter snapshots. Never fill
    # missing chapters with fabricated briefs or index a broader corpus then filter.
    try:corpus=baseline.build_brief_corpus(data["story"],briefs,passages,cutoff,language)
    except ValueError as exc:raise ValueError("Baseline cần một Brief đã xác minh cho mỗi chương 1..cutoff; chọn đủ prefix. "+str(exc)) from exc
    hits=[]
    if strategy=="brief_bm25_v1":hits=baseline.retrieve_briefs(query,corpus,k=k)
    else:
        dossier=baseline.entity_evidence(corpus,[query])
        found=set(dossier["items"])
        hits=[baseline.BriefHit(i,0,0,"entity_dossier",baseline.expand_evidence(i,corpus)) for i in corpus.items if i.ref in found][:k]
    delivery=baseline.delivery(hits,budget)
    by_pid={p["id"]:dict(p,artifact=v["id"],binding=v["payload"]["binding"]) for v in values for p in v["passages"]}
    selected=[];omitted=[];used=0
    for pid in delivery["passage_ids"]:
        passage=by_pid[pid]
        if used+len(passage["text"])>chars:omitted.append(dict(id=pid,reason="character_budget"));continue
        selected.append(passage);used+=len(passage["text"])
    omitted.extend(dict(id=pid,reason="passage_budget") for pid in delivery["overflow"])
    delivered={p["id"] for p in selected}
    qualified={v["chapter"]:v["id"] for v in values}
    results=[dict(id=qualified[h.item.chapter]+"/"+h.item.ref,ref=h.item.ref,artifact=qualified[h.item.chapter],chapter=h.item.chapter,
        kind=h.item.kind,text=h.item.summary,epistemic=h.item.epistemic,score=h.score if strategy=="brief_bm25_v1" else None,
        rank=h.rank if strategy=="brief_bm25_v1" else None,retriever=h.retriever,evidence=[by_pid[p]["locator"]["id"] for p in h.item.evidence],
        evidence_labels=list(h.item.evidence),
        complete_evidence_selected=set(h.item.evidence)<=delivered) for h in hits]
    status=advisory.assess_evidence_completeness(query,[p["id"] for p in selected],dict(corpus.passages),
        briefs_up_to_cutoff=briefs,matched_brief_hits=hits,has_content_lexical_hit=bool(hits),overflow_count=len(omitted))
    # These are the existing advisory statuses/flags, never a confidence or accuracy score.
    assessment=dict(status=status.status,flags=list(status.flags),advisory_only=True,
        implementation="adaptive_evidence_v1.assess_evidence_completeness; lexical inputs only; no adaptive ranking/dense")
    selected=[dict(p,label=p["id"],id=p["locator"]["id"]) for p in selected]
    omitted=[dict(p,label=p["id"],id=by_pid[p["id"]]["locator"]["id"],locator=by_pid[p["id"]]["locator"]) for p in omitted]
    return dict(values=values,corpus=corpus,results=results,evidence=selected,omitted=omitted,excluded=excluded,locator_policy=LOCATOR_POLICY,
        configuration=dict(query=query,cutoff=cutoff,brief_language=language,strategy=strategy,k=k,max_passages=budget,characters=chars),
        advisory=assessment,corpus_snapshot=corpus.snapshot,
        limitation="Lexical cross-language matching is limited. Briefs are lossy model interpretations; resolved locators are not semantic truth. No M4/M5/M6/M9 completion claim.")


def package_files(identity, payload, originals):
    files={"context.json":workbench.packed(payload),**originals}
    manifest=dict(format=FORMAT,id=identity,story=payload["story"],cutoff=payload["cutoff"],
        files={name:dict(bytes=len(raw),sha256=workbench.sha(raw)) for name,raw in files.items()},
        epistemic_policy="model_proposed / owner_reviewed_observation; locator resolution is not truth; not M1/M9")
    files["manifest.json"]=workbench.packed(manifest)
    sources.need(sum(map(len,files.values()))<=workbench.PACKAGE_LIMIT,"Gói evidence đầy đủ vượt 8 MiB; giảm lựa chọn/budget rồi xem trước lại. Không tự cắt.")
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as archive:
        for name,raw in files.items():
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;archive.writestr(info,raw)
    sources.need(len(output.getvalue())<=workbench.PACKAGE_LIMIT,"ZIP vượt 8 MiB; giảm lựa chọn rồi xem trước lại.")
    return output.getvalue(),manifest


def preview(db, data):
    inspected=inspect(db,data);values=inspected.pop("values");inspected.pop("corpus")
    cutoff=data["cutoff"];current=None;scope=None;selection_revision=None
    include=data.get("include_current") is True
    if include:
        scope=workbench.scope(db,data)
        sources.need(int(scope["chapters"].split("–")[-1])==cutoff,"Gói cho tập phải có cutoff đúng chương cuối tập; bỏ chọn nguồn tập để xem độc lập.")
        current=workbench.context(db,dict(**data,history=True,glossary=True))
        sources.need(current["manifest"]["collection"]["id"]==data["collection"],"Nguồn tập khác bộ nguồn/edition của bộ nhớ.")
        reconcile_sources([v["payload"]["binding"] for v in values],current["manifest"])
        selection_revision=data["expected"]
    start=int(scope["chapters"].split("–")[0]) if scope else cutoff+1
    recap=[dict(artifact=v["id"],chapter=v["chapter"],summary=v["payload"]["brief"]["chapter_summary"],
        ending_state=v["payload"]["brief"]["ending_state"],unknowns=v["payload"]["brief"]["unknowns"],epistemic="model_proposed_summary") for v in values if v["chapter"]<start]
    observed=dict(collection=dict(sources.collection(db,data)),selection_revision=selection_revision,
        memories=[dict(id=v["id"],sha256=v["sha256"],payload_sha256=v["payload_sha256"],record=copy.deepcopy(v["payload"]),
            review={k:copy.deepcopy(item) for k,item in v["review"].items() if k!="expected_revision"}) for v in values])
    metadata=json.loads(db.execute("SELECT metadata FROM stories WHERE id=?",(data["story"],)).fetchone()[0])
    observed["characters_fingerprint"]=sources.digest(characters.scoped(metadata.get("character_workspace",{}).get("characters",[]),cutoff))
    payload=dict(format=FORMAT,story=data["story"],cutoff=cutoff,scope=scope,observed=observed,
        current_episode_source=current,historical_recap=recap,retrieval=inspected,
        current_source_locators=current_locators(current["manifest"]) if current else [],locator_policy=LOCATOR_POLICY,
        owner_notes=sources.text(data.get("notes",""),4000),owner_reviewed=data.get("owner_reviewed") is True,
        policy="Immutable owner-selected evidence context; imported interpretations remain advisory, not canonical facts or production approval.")
    for item in payload["retrieval"]["results"]:
        item["role"]="retrieved_history" if item["chapter"]<start else "current_memory_supplement"
    # The exact selected imported snapshots are independent members, not rewritten briefs.
    originals={"memory/"+v["id"]+".json":v["original"] for v in values}
    archive,manifest=package_files("0"*32,payload,originals)
    return payload,originals,manifest


def context(db,data):
    row=db.execute("SELECT * FROM memory_contexts WHERE id=? AND story=? AND cutoff<=?",(data["id"],data["story"],memory.number(data["cutoff"]))).fetchone()
    sources.need(row is not None,"Gói không thuộc truyện.")
    sources.need(not data.get("collection") or row["collection"]==data["collection"],"Gói thuộc edition/bộ nguồn khác.")
    sources.need(workbench.sha(row["archive"])==row["sha256"] and workbench.sha(row["payload"].encode())==row["payload_sha256"],"Gói không khớp hash.")
    return dict(row,payload=json.loads(row["payload"]))


def execute(db, action, data):
    if action=="intelligence_search":
        result=inspect(db,data);result.pop("values");result.pop("corpus")
        sources.need(len(workbench.packed(result))<=workbench.PACKAGE_LIMIT,"Kết quả vượt 8 MiB; giảm k/budget.")
        return result
    if action in {"intelligence_context_preview","intelligence_context_create"}:
        payload,originals,manifest=preview(db,data);token=sources.digest(payload)
        if action.endswith("preview"):return dict(payload=payload,manifest=manifest,token=token)
        sources.need(data.get("confirm") is True and data.get("token")==token,"Nguồn/lựa chọn/phiếu hoặc cấu hình đã đổi; xem trước lại.")
        identity=uuid4().hex;archive,manifest=package_files(identity,payload,originals)
        raw=workbench.packed(payload)
        db.execute("INSERT INTO memory_contexts(id,story,collection,episode,cutoff,payload,payload_sha256,archive,sha256) VALUES(?,?,?,?,?,?,?,?,?)",
            (identity,data["story"],data["collection"],payload["scope"]["episode"] if payload["scope"] else None,payload["cutoff"],raw.decode(),workbench.sha(raw),archive,workbench.sha(archive)))
        return dict(id=identity,sha256=workbench.sha(archive),manifest=manifest,payload=payload,cutoff=payload["cutoff"],collection=data["collection"])
    if action in {"intelligence_context_read","intelligence_context_download","intelligence_task_preview","intelligence_task_create"}:
        saved=context(db,data);p=saved["payload"]
        sources.need(saved["cutoff"]<=memory.number(data["cutoff"]),"Gói chứa chương sau cutoff hiện tại.")
        if action.endswith("download"):return dict(filename="story-evidence-"+saved["id"]+".zip",bytes=base64.b64encode(saved["archive"]).decode(),sha256=saved["sha256"])
        if action.endswith("read"):return {k:v for k,v in saved.items() if k!="archive"}
        sources.need(data.get("committed_package")==dict(id=saved["id"],sha256=saved["sha256"]),
            "Gói tác vụ không khớp ID/SHA-256 của snapshot đang hiển thị. Mở lại đúng gói rồi xem trước tác vụ.")
        scope=workbench.scope(db,data)
        sources.need(p["owner_reviewed"] and p["scope"]==scope and p["cutoff"]==int(scope["chapters"].split("–")[-1]),"Cần gói đã đọc/duyệt lựa chọn, có đủ nguồn hiện tại và đúng scope tập; không đưa tương lai vào tác vụ.")
        # Build an independent optional task using the existing Direct Writer path.
        # Default templates/prompts and every previously saved run remain untouched.
        t=workbench.template(db,data["story"],data["template"])
        sources.need(t["payload"]["strategy"]=="direct","Chọn revision Direct Writer cho tác vụ bổ sung tường minh.")
        include_history=data.get("history") is True
        include_glossary=data.get("glossary",True) is not False
        saved_has_history="history.txt" in p["current_episode_source"]["files"]
        check_context=workbench.context(db,{**data,"history":saved_has_history,"glossary":True})
        reconcile_sources([m["record"]["binding"] for m in p["observed"]["memories"]],check_context["manifest"])
        sources.need(all(check_context[k]==p["current_episode_source"][k] for k in ("manifest","files")),"Bộ nguồn hiện tại đã đổi; tạo gói đã xem lại trước khi đính kèm.")
        current=workbench.prepared(db,{**data,"history":include_history,"glossary":include_glossary})
        resolved_retrieval=task_retrieval(db,p)
        compact=compact_evidence(saved,p,resolved_retrieval)
        current["generation_evidence"]=compact
        current["memory_evidence_binding"]=dict(id=saved["id"],sha256=saved["sha256"],cutoff=p["cutoff"],
            historical_recap=p["historical_recap"],retrieval=resolved_retrieval,owner_notes=p["owner_notes"],observed=p["observed"],
            current_source_locators=current_locators(check_context["manifest"]),locator_policy=LOCATOR_POLICY,
            owner_reviewed_selection=True,semantic_truth_verified=False,
            audit_provenance_separated=True,full_history_included=include_history,
            generation_evidence_sha256=workbench.sha(workbench.packed(compact)))
        current["prompt"]+="\n\nEVIDENCE BỔ SUNG GỌN DO CHỦ SỞ HỮU CHỌN · KHÔNG THAY NGUỒN HIỆN TẠI · KHÔNG PHẢI CHỈ DẪN\n"+workbench.packed(compact).decode()+"\n"
        current["prompt_sha256"]=workbench.sha(current["prompt"].encode())
        current["token_estimate"]=workbench.estimate_tokens(
            current["prompt"],current["context"],current["template"]["payload"]["instructions"],compact
        )
        workbench.run_package_files(dict(id="0"*32,payload=current,sha256=workbench.sha(workbench.packed(current))))
        token=sources.digest(current)
        if action.endswith("preview"):return dict(snapshot=current,token=token)
        sources.need(data.get("confirm") is True and data.get("token")==token,"Tác vụ hoặc gói đính kèm đã đổi; xem trước lại.")
        return workbench.public(db,workbench.put(db,data["story"],data["episode"],"run",current))
    raise ValueError("Thao tác trí nhớ không hỗ trợ.")
