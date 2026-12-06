"""Offline, immutable editorial handoffs. No voice application or inference is invoked."""
import argparse
import base64
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from tools.story_pipeline.checks import count_words
from . import characters, sources

FORMAT = "STORYTELLING_HANDOFF/v1"
VOICE_REF = "734db825436b24903233c5f32a2212642819097c"
MAX_ARCHIVE = 8 * 1024 * 1024
MAX_CONTENT = 12 * 1024 * 1024
FILES = {"narration.txt","script.json","pronunciation.json","references.json","glossary.json","manifest.json"}
need, packed, digest = sources.need, sources.packed, sources.digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def narration(script):
    # The pipeline's script_text() strips section edges. Handoffs must preserve them.
    return "\n\n".join(s["text"] for s in script["sections"])


def read_json(raw):
    def pairs(items):
        value = {}
        for key,item in items:
            need(key not in value,"Khóa JSON bị trùng.")
            value[key] = item
        return value
    def constant(value):
        raise ValueError("JSON có số không hữu hạn: "+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)


def options(data):
    mode = data.get("mode","manual_unverified")
    need(mode in ("manual_unverified","selected_references"),"Chọn chế độ bàn giao hợp lệ.")
    wpm = data.get("wpm",220)
    need(type(wpm) is int and 0 < wpm <= 10000,"Tốc độ ước tính cần là số nguyên từ 1 đến 10000.")
    result = dict(mode=mode,wpm=wpm)
    for key,default in (("pronunciation",True),("glossary",False)):
        result[key] = data.get(key,default)
        need(type(result[key]) is bool,"Tùy chọn bàn giao không hợp lệ.")
    return result


def dictionary(db, story, episode):
    library = characters.execute(db,"characters",dict(story=story))
    result = dict(version=None,library_revision=library["revision"],rules=[],conflicts=[])
    if episode["chapters"]:
        try:
            _,cutoff = sources.parse_range(episode["chapters"].replace("–","-"))
            result = characters.execute(db,"pronunciation_export",dict(story=story,episode=episode["id"],cutoff=cutoff))
        except ValueError:
            pass
    result["rules_fingerprint"] = digest(result["rules"])
    return result


def source_state(db, data):
    state = db.execute("SELECT selection,revision FROM source_selections WHERE episode=?",(data["episode"],)).fetchone()
    selected = json.loads(state[0]) if state else None
    return selected,state[1] if state else 0


def prepare(db, data):
    episode = sources.episode_row(db,data)
    config = options(data)
    production = json.loads(episode["production"])
    version = production.get("version")
    need(type(version) is int,"Chọn và lưu chính xác phiên bản sản xuất trước khi bàn giao.")
    row = db.execute("SELECT script FROM versions WHERE id=? AND episode=?",(version,episode["id"])).fetchone()
    need(row is not None,"Bản ghim sản xuất không thuộc tập.")
    script = json.loads(row[0])
    voice_text = narration(script)
    need(len(voice_text) <= 1000000 and len(voice_text.encode("utf-8")) <= 4*1024*1024,
         "Lời dẫn vượt giới hạn nhập TXT của AI-Voice-Studio (1 triệu ký tự / 4 MiB). Không tự chia đoạn.")
    selected,selection_revision = source_state(db,data)
    source_rows,source_error = [],None
    if selected:
        try:
            _,_,current,history = sources.selection_rows(db,data,selected)
            source_rows = [("current",r) for r in current]+[("historical",r) for r in history]
        except (ValueError,KeyError,TypeError) as exc:
            source_error = str(exc)
    else:
        source_error = "Chưa ghim bộ phiên bản nguồn cho tập."
    if config["mode"] == "selected_references":
        need(source_error is None,"Cần bộ nguồn hợp lệ trước khi kèm định vị. "+str(source_error))
    refs = dict(format="STORYTELLING_REFERENCES/v1",story_id=data["story"],episode_id=episode["id"],
                script_version=version,authority="manual_mechanical_only",current=[],historical=[])
    omitted = dict(unresolved=0,future=0,unverified=0,not_selected=0)
    chosen_ids = {r["id"] for _,r in source_rows}
    for link in sources.source_links(db,data):
        if link["script_version"] != version:
            continue
        reason = ("unresolved" if link["status"] != "resolved" else
                  link["scope"] if link["scope"] in ("future","unverified") else
                  "not_selected" if link["revision"] not in chosen_ids else None)
        if reason:
            omitted[reason] += 1
        elif config["mode"] == "selected_references":
            refs[link["scope"]].append(dict(section_id=link["section"],source_revision=link["revision"],
                collection_id=link["collection"],passage_ref=json.loads(link["locator"])))
    linked = {r["section_id"] for key in ("current","historical") for r in refs[key]}
    uncovered = [s["beat_id"] for s in script["sections"] if s["beat_id"] not in linked]
    pronunciation = dictionary(db,data["story"],episode)
    content = {"narration.txt":voice_text.encode("utf-8"),"script.json":packed(script)}
    if config["pronunciation"] and pronunciation["rules"]:
        content["pronunciation.json"] = packed(dict(format="STORYTELLING_PRONUNCIATION/v1",story_id=data["story"],
            revision=pronunciation["version"],library_revision=pronunciation["library_revision"],
            conflict_policy="exclude_shared_identity_names",rules=pronunciation["rules"],conflicts=pronunciation["conflicts"],
            entries=[dict(source=r["name"],target=r["hint"]) for r in pronunciation["rules"]]))
    if refs["current"] or refs["historical"]:
        content["references.json"] = packed(refs)
    if config["glossary"]:
        need(pronunciation["version"] is not None,"Không thể xuất glossary khi phạm vi chương chưa rõ.")
        _,cutoff = sources.parse_range(episode["chapters"].replace("–","-"))
        glossary = characters.execute(db,"glossary_export",dict(story=data["story"],episode=episode["id"],cutoff=cutoff))
        for entry in glossary["characters"]:
            entry.pop("source_refs",None)
            entry.pop("import_sources",None)
        content["glossary.json"] = packed(glossary)
    identities = dict(story_id=data["story"],season_id=episode["season"],episode_id=episode["id"],
        episode_number=episode["number"],chapter_range=episode["chapters"],script_version=version,
        source_selection_revision=selection_revision,source_collection=selected["collection"] if selected else None,
        source_revisions=[dict(role=role,revision=r["id"],document_id=r["canonical_id"],chapter=r["chapter"],
                               collection_id=r["collection"],document_version=r["prepared_sha256"],fingerprint=r["fingerprint"])
                          for role,r in source_rows],pronunciation_revision=pronunciation["version"],
        character_revision=pronunciation["library_revision"],pronunciation_rules_fingerprint=pronunciation["rules_fingerprint"])
    manifest = dict(format=FORMAT,**identities,options=config,section_ids=[s["beat_id"] for s in script["sections"]],
        production_version=version,manual_review=production.get("review","todo"),formal_m1_m9_gate="not_evaluated_by_workspace",
        narration_units=count_words(voice_text),estimated_seconds=round(count_words(voice_text)*60/config["wpm"]),
        narration_policy="Exact section text joined by two LF characters; no trimming, substitutions or TTS segmentation.",
        verification=dict(mode=config["mode"],factual_correctness="not_verified",source_selection_valid=source_error is None,
                          uncovered_sections=uncovered,excluded_references=omitted),
        voice_studio=dict(repository="AnhTaizz/AI-Voice-Studio",reviewed_commit=VOICE_REF,native_package_import=False,
                          text_import="UTF-8 TXT",dictionary_import="manual source/target entries with explicit scope binding"),
        files={name:dict(sha256=sha(raw),bytes=len(raw)) for name,raw in content.items()})
    inputs = dict(**identities,options=config,production_fingerprint=digest(production),files=manifest["files"])
    token = digest([inputs,manifest])
    warnings = ["Duyệt thủ công không phải phê duyệt cổng chất lượng M1/M9.",
                "Định vị cơ học không xác minh tính đúng sự kiện; gói không gọi TTS hoặc chia đoạn TTS."]
    if config["mode"] == "manual_unverified":
        warnings.append("BÀN GIAO VĂN BẢN THỦ CÔNG — NGUỒN CHƯA XÁC MINH.")
    if source_error:
        warnings.append(source_error)
    if uncovered:
        warnings.append("Đoạn không có tham chiếu được kèm: "+", ".join(uncovered))
    if pronunciation["conflicts"]:
        warnings.append("Tên phát âm mơ hồ được loại khỏi quy tắc thay thế.")
    if pronunciation["version"] is None:
        warnings.append("Phạm vi chưa rõ: không kèm cách đọc theo chương.")
    return dict(token=token,inputs=inputs,manifest=manifest,warnings=warnings,script=script,
                narration=voice_text,files=content)


def build_archive(manifest, content):
    need(sum(len(raw) for raw in content.values())+len(packed(manifest))<=MAX_CONTENT,"Nội dung gói vượt giới hạn 12 MiB.")
    body = io.BytesIO()
    with zipfile.ZipFile(body,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,raw in {**content,"manifest.json":packed(manifest)}.items():
            info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info,raw)
    raw = body.getvalue()
    need(len(raw) <= MAX_ARCHIVE,"Gói vượt giới hạn 8 MiB.")
    validate_package(raw)
    return raw


def validate_pronunciation(rules, conflicts):
    # Derive ownership and targets from the rules, independently of claimed conflicts.
    names, identities = {}, {}
    conflicting = {c["normalized_name"] for c in conflicts}
    for rule in rules:
        name, identity, hint, variants = (rule[k] for k in ("name","character_id","hint","variants"))
        need(all(isinstance(s,str) and s.strip() for s in (name,identity,hint))
             and isinstance(variants,dict),"Danh tính / đích phát âm không hợp lệ.")
        normalized = characters.key(name)
        need(rule["normalized_name"]==normalized and normalized not in conflicting,"Quy tắc phát âm mơ hồ.")
        need(all(isinstance(k,str) and k.strip() and isinstance(v,str) and v.strip()
                 for k,v in variants.items()),"Biến thể phát âm không hợp lệ.")
        # NFC-equivalent hints are the same target; spelling variants keep their bytes.
        target = (unicodedata.normalize("NFC",hint),
                  {k:unicodedata.normalize("NFC",v) for k,v in variants.items()})
        need(names.setdefault(normalized,identity)==identity,"Tên phát âm thuộc nhiều danh tính.")
        need(identities.setdefault(identity,target)==target,"Đích phát âm không nhất quán cho một danh tính.")


def validate_package(raw):
    """Validate an untrusted interchange ZIP in memory, without extracting paths."""
    from .workspace import validate
    try:
        need(isinstance(raw,bytes) and len(raw) <= MAX_ARCHIVE,"Gói vượt giới hạn 8 MiB.")
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos = archive.infolist()
            names = [i.filename for i in infos]
            need(set(names)<=FILES and {"manifest.json","narration.txt","script.json"}<=set(names)
                 and len(names)==len(set(names)),"Tên tệp / đường dẫn gói không hợp lệ hoặc bị trùng.")
            need(sum(i.file_size for i in infos)<=MAX_CONTENT and all(
                i.filename==i.orig_filename and not i.flag_bits&1 and
                (i.external_attr>>16)&0o170000 not in (0o120000,0o040000) for i in infos),
                "Gói mã hóa, thư mục, liên kết hoặc nội dung quá lớn.")
            content = {name:archive.read(name) for name in names}
        manifest = read_json(content["manifest.json"].decode("utf-8"))
        need(manifest["format"]==FORMAT,"Phiên bản gói không hỗ trợ.")
        need(re.fullmatch(r"[0-9a-f]{32}",manifest["package_id"]),"Mã gói không hợp lệ.")
        need(set(manifest["files"])==set(content)-{"manifest.json"},"Danh mục tệp không khớp.")
        for name,item in manifest["files"].items():
            need(item==dict(sha256=sha(content[name]),bytes=len(content[name])),"Hash / độ dài tệp không khớp.")
        for field in ("season_id","episode_id","script_version","production_version"):
            need(type(manifest[field]) is int and manifest[field]>0,"Định danh số không hợp lệ.")
        need(type(manifest["source_selection_revision"]) is int and manifest["source_selection_revision"]>=0,"Revision nguồn không hợp lệ.")
        need(isinstance(manifest["story_id"],str) and re.fullmatch(r"[\w.:-]{1,200}",manifest["story_id"]),"Thiếu mã truyện.")
        need(manifest["production_version"]==manifest["script_version"],"Bản ghim / kịch bản không khớp.")
        script = validate(read_json(content["script.json"].decode("utf-8")))
        need(manifest["section_ids"]==[s["beat_id"] for s in script["sections"]],"Mã / thứ tự đoạn không khớp.")
        need(content["narration.txt"]==narration(script).encode("utf-8"),"Lời dẫn không giữ nguyên bản đã lưu.")
        need(len(narration(script))<=1000000 and len(content["narration.txt"])<=4*1024*1024,"TXT vượt giới hạn voice importer.")
        need(manifest["narration_units"]==count_words(narration(script)),"Số đơn vị lời dẫn không khớp.")
        config = options(manifest["options"])
        need(manifest["estimated_seconds"]==round(manifest["narration_units"]*60/config["wpm"]),"Ước tính thời lượng không khớp.")
        need(manifest["manual_review"] in ("todo","doing","done") and
             manifest["formal_m1_m9_gate"]=="not_evaluated_by_workspace", "Trạng thái duyệt không hợp lệ.")
        verification = manifest["verification"]
        need(verification["mode"]==config["mode"] and verification["factual_correctness"]=="not_verified",
             "Gói không được tự xác nhận đúng sự kiện.")
        need(manifest["voice_studio"]["native_package_import"] is False,"Không có native importer đã xác minh.")
        need(manifest["voice_studio"]["repository"]=="AnhTaizz/AI-Voice-Studio" and
             manifest["voice_studio"]["reviewed_commit"]==VOICE_REF,"Reference consumer chưa được kiểm tra.")
        need(type(verification["source_selection_valid"]) is bool and
             (config["mode"]!="selected_references" or verification["source_selection_valid"]),"Chế độ nguồn chưa được xác minh.")
        revisions = {r["revision"]:r for r in manifest["source_revisions"]}
        need(len(revisions)==len(manifest["source_revisions"]) and len(revisions)<=1000,"Mã revision nguồn trùng / quá nhiều.")
        for r in revisions.values():
            need(type(r["revision"]) is int and r["revision"]>0 and type(r["chapter"]) is int and r["chapter"]>=0
                 and re.fullmatch(r"[0-9a-f]{64}",r["document_version"]) and r["collection_id"]==manifest["source_collection"],
                 "Danh tính nguồn không khớp.")
            need(sources.adapter.ID_PATTERN.fullmatch(r["document_id"]) and re.fullmatch(r"[0-9a-f]{64}",r["fingerprint"]),
                 "Fingerprint / mã tài liệu không hợp lệ.")
        if revisions or config["mode"]=="selected_references":
            start,end = sources.parse_range(manifest["chapter_range"].replace("–","-"))
            need(end-start<=10000,"Phạm vi nguồn quá lớn.")
            need(manifest["source_selection_revision"]>0 and verification["source_selection_valid"] is True,
                 "Thiếu revision lựa chọn nguồn đã xác minh cơ học.")
            orders = [r["chapter"] for r in revisions.values()]
            need(len(orders)==len(set(orders)) and {r["chapter"] for r in revisions.values() if r["role"]=="current"}==set(range(start,end+1)),
                 "Phạm vi nguồn thiếu / trùng chương.")
            need(all(r["role"] in ("current","historical") and
                     ((start<=r["chapter"]<=end) if r["role"]=="current" else r["chapter"]<start) for r in revisions.values()),
                 "Nguồn tương lai / sai phạm vi.")
        linked = set()
        if "references.json" in content:
            need(config["mode"]=="selected_references" and verification["source_selection_valid"] is True,
                 "Bàn giao chưa xác minh không kèm tham chiếu như bằng chứng.")
            refs = read_json(content["references.json"])
            need(refs["format"]=="STORYTELLING_REFERENCES/v1" and refs["story_id"]==manifest["story_id"]
                 and refs["episode_id"]==manifest["episode_id"] and refs["script_version"]==manifest["script_version"]
                 and refs["authority"]=="manual_mechanical_only","Danh tính / quyền xác nhận tham chiếu không khớp.")
            start,end = sources.parse_range(manifest["chapter_range"].replace("–","-"))
            for kind in ("current","historical"):
                for ref in refs[kind]:
                    revision = revisions[ref["source_revision"]]
                    p = ref["passage_ref"]
                    need(ref["section_id"] in manifest["section_ids"] and ref["collection_id"]==revision["collection_id"]
                         and p["kind"]=="SOURCE_PASSAGE_REF_V0" and p["story_id"]==manifest["story_id"]
                         and p["document_id"]==revision["document_id"] and p["document_version"]==revision["document_version"]
                         and p["span"]["source_sha256"]==revision["document_version"]
                         and p["position"]["key"][0]==revision["chapter"],"Định vị / danh tính tham chiếu không khớp.")
                    span = p["span"]
                    bounds = [span[k] for k in ("char_start","char_end_exclusive","byte_start","byte_end_exclusive")]
                    need(span["kind"]=="TEXT_RANGE_V0" and all(type(n) is int and n>=0 for n in bounds)
                         and bounds[0]<bounds[1] and bounds[2]<bounds[3]
                         and re.fullmatch(r"[0-9a-f]{64}",span["span_text_sha256"])
                         and isinstance(p["segment_id"],str) and bool(p["segment_id"]),"Span tham chiếu không hợp lệ.")
                    relative=[p["relative_char_start"],p["relative_char_end_exclusive"]]
                    need(all(type(n) is int and n>=0 for n in relative) and relative[0]<relative[1]
                         and relative[1]-relative[0]==bounds[1]-bounds[0]
                         and type(p["position"]["key"][1]) is int and p["position"]["key"][1]>0,"Vị trí tương đối không khớp span.")
                    need((start<=revision["chapter"]<=end) if kind=="current" else revision["chapter"]<start,
                         "Tham chiếu tương lai / sai phạm vi.")
                    linked.add(ref["section_id"])
        need(verification["uncovered_sections"]==[section for section in manifest["section_ids"] if section not in linked],
             "Các đoạn thiếu tham chiếu chưa được ghi đúng.")
        need(set(verification["excluded_references"])=={"unresolved","future","unverified","not_selected"} and
             all(type(n) is int and n>=0 for n in verification["excluded_references"].values()),"Số tham chiếu bị loại không hợp lệ.")
        if "pronunciation.json" in content:
            need(config["pronunciation"],"Tệp cách đọc trái với tùy chọn đã xác nhận.")
            p = read_json(content["pronunciation.json"])
            need(p["format"]=="STORYTELLING_PRONUNCIATION/v1" and p["story_id"]==manifest["story_id"]
                 and p["revision"]==manifest["pronunciation_revision"] and p["library_revision"]==manifest["character_revision"]
                 and p["conflict_policy"]=="exclude_shared_identity_names","Danh tính từ điển không khớp.")
            need(p["entries"]==[dict(source=r["name"],target=r["hint"]) for r in p["rules"]]
                 and digest(p["rules"])==manifest["pronunciation_rules_fingerprint"],"Quy tắc phát âm không khớp.")
            validate_pronunciation(p["rules"],p["conflicts"])
        if "glossary.json" in content:
            need(config["glossary"],"Tệp glossary trái với tùy chọn đã xác nhận.")
            glossary = read_json(content["glossary.json"])
            _,end = sources.parse_range(manifest["chapter_range"].replace("–","-"))
            need(glossary["format"]=="STORY_GLOSSARY/v0" and glossary["story_id"]==manifest["story_id"]
                 and type(glossary["through_chapter"]) is int and glossary["through_chapter"]==end,"Phạm vi glossary không khớp.")
            need(isinstance(glossary["characters"],list),"Danh sách nhân vật glossary không hợp lệ.")
            for character in glossary["characters"]:
                first = characters.chapter(character.get("first_chapter"),optional=False)
                known = characters.chapter(character.get("known_through"),optional=False)
                need(first<=known<=end,"Thông tin nhân vật glossary vượt phạm vi hoặc bị đảo.")
                for field in ("source_refs","import_sources"):
                    _,evidence,unknown = characters.reference_evidence(character.get(field,[]))
                    need(not unknown and all(n<=known for n in evidence),"Chương tham chiếu glossary chưa rõ hoặc vượt mốc thông tin.")
        need(not config["glossary"] or "glossary.json" in content,"Thiếu glossary đã yêu cầu.")
        return manifest
    except (KeyError,TypeError,UnicodeError,IndexError,AttributeError,OverflowError,zipfile.BadZipFile,RuntimeError) as exc:
        raise ValueError("Gói bàn giao không hợp lệ.") from exc


def history(db, data):
    episode = sources.episode_row(db,data)
    pin = json.loads(episode["production"]).get("version")
    _,selection_revision = source_state(db,data)
    current = dictionary(db,data["story"],episode)
    latest = db.execute("SELECT max(id) FROM versions WHERE episode=?",(episode["id"],)).fetchone()[0]
    result = []
    for row in db.execute("SELECT id,script_version,inputs,sha256,created FROM handoffs WHERE episode=? ORDER BY rowid DESC",(episode["id"],)):
        saved = json.loads(row["inputs"])
        result.append(dict(id=row["id"],script_version=row["script_version"],sha256=row["sha256"],created=row["created"],
            changes=dict(production_pin=pin!=row["script_version"],newer_draft=latest!=row["script_version"],
                source_selection=selection_revision!=saved["source_selection_revision"],
                dictionary_revision=current["version"]!=saved["pronunciation_revision"],
                pronunciation_rules=current["rules_fingerprint"]!=saved["pronunciation_rules_fingerprint"])))
    return result


def execute(db, action, data):
    sources.episode_row(db,data)
    if action == "handoff_history":
        return history(db,data)
    if action == "handoff_download":
        row = db.execute("SELECT * FROM handoffs WHERE id=? AND episode=?",(data["id"],data["episode"])).fetchone()
        need(row is not None,"Gói không thuộc tập đang chọn.")
        need(sha(row["archive"])==row["sha256"],"Gói lưu không khớp checksum; cần phục hồi bản sao lưu.")
        validate_package(row["archive"])
        return dict(filename="handoff-"+row["id"]+".zip",bytes=base64.b64encode(row["archive"]).decode(),sha256=row["sha256"])
    prepared = prepare(db,data)
    if action == "handoff_preview":
        return {k:v for k,v in prepared.items() if k!="files"}
    need(action=="handoff_create","Thao tác bàn giao không hợp lệ.")
    need(data.get("confirm") is True,"Cần xác nhận rõ trước khi tạo gói bàn giao.")
    need(data.get("token")==prepared["token"],"Bản ghim, nguồn, từ điển hoặc dữ liệu bàn giao đã đổi. Xem trước và xác nhận lại.")
    identity = uuid4().hex
    manifest = {**prepared["manifest"],"package_id":identity,"created":datetime.now(timezone.utc).isoformat()}
    raw = build_archive(manifest,prepared["files"])
    db.execute("INSERT INTO handoffs(id,episode,script_version,inputs,manifest,archive,sha256) VALUES(?,?,?,?,?,?,?)",
        (identity,data["episode"],manifest["script_version"],packed(prepared["inputs"]).decode(),packed(manifest).decode(),raw,sha(raw)))
    return dict(id=identity,sha256=sha(raw),script_version=manifest["script_version"])


def main():
    parser = argparse.ArgumentParser(description="Kiểm tra gói STORYTELLING_HANDOFF/v1 ngoại tuyến; không mở thư viện.")
    parser.add_argument("package",type=Path)
    args = parser.parse_args()
    try:
        need(args.package.stat().st_size<=MAX_ARCHIVE,"Gói vượt giới hạn 8 MiB.")
        manifest = validate_package(args.package.read_bytes())
    except (OSError,ValueError) as exc:
        parser.exit(2,str(exc)+"\n")
    print(json.dumps(dict(format=manifest["format"],package_id=manifest["package_id"],script_version=manifest["script_version"],valid=True)))


if __name__ == "__main__":
    main()
