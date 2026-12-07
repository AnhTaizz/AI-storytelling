"""Local editorial character records and explicit, chapter-scoped interchange."""
import copy
import base64
import hashlib
import json
import re
import unicodedata
from uuid import uuid4

import yaml

from tools.story_memory import glossary_v0
from tools.story_pipeline import lexicon
from .management import required, text, image_payload

FORMAT = "CHARACTER_WORKSPACE/v1"
NAMING = ("original_names", "romanized_names", "display", "aliases", "nicknames", "pronoun")
LISTS = ("original_names", "romanized_names", "aliases", "nicknames", "references")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def key(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def names(values):
    if not isinstance(values, list) or len(values) > 200:
        raise ValueError("Danh sách tên không hợp lệ.")
    result = []
    for value in values:
        value = required(value)
        if value not in result:
            result.append(value)
    return result


def chapter(value, optional=True):
    if value is None and optional:
        return None
    if type(value) is not int or not 0 < value <= 999999:
        raise ValueError("Chương phải là số nguyên dương.")
    return value


def reference_evidence(values):
    if not isinstance(values, list) or len(values) > 200:
        raise ValueError("Danh sách tham chiếu không hợp lệ.")
    references, chapters, unknown = [], [], False
    for value in values:
        if isinstance(value, str):
            value = text(value, 2000)
            if not value:
                raise ValueError("Tham chiếu đang trống.")
            if value.startswith("{"):
                try:
                    value = json.loads(value)
                except ValueError as exc:
                    raise ValueError("Tham chiếu JSON không hợp lệ.") from exc
        found = []
        if isinstance(value, dict):
            encoded = json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)
            text(encoded,2000)
            for field in ("chapter","chapter_order","first_chapter"):
                if field in value:
                    if value[field] is None:
                        unknown = True
                    else:
                        found.append(chapter(value[field],optional=False))
            for field in ("chapters","chapter_range"):
                if field in value:
                    orders = value[field]
                    if not isinstance(orders,list) or (field == "chapter_range" and len(orders) != 2):
                        raise ValueError("Phạm vi chương trong tham chiếu không hợp lệ.")
                    found += [chapter(n,optional=False) for n in orders]
                    if field == "chapter_range" and orders[0] > orders[1]:
                        raise ValueError("Phạm vi chương trong tham chiếu bị đảo.")
            locators = [value.get("ref",""),value.get("source_key","")]
        elif isinstance(value,str):
            encoded, locators = value, [value]
        else:
            raise ValueError("Tham chiếu cần là chuỗi hoặc đối tượng có chương.")
        for locator in locators:
            if not isinstance(locator,str):
                raise ValueError("Mã tham chiếu cần là chuỗi.")
            match = re.fullmatch(r"c([1-9]\d*)\.[^\s]+",locator) or re.fullmatch(r".+::([1-9]\d*)::.+",locator)
            if match:
                found.append(chapter(int(match[1]),optional=False))
        unknown |= not found
        chapters += found
        if encoded not in references:
            references.append(encoded)
    return references, chapters, unknown


def cutoff_evidence(character):
    _, evidence, unknown = reference_evidence(character.get("references",[]))
    if character.get("known_through"):
        evidence.append(character["known_through"])
    for source in character.get("imports",[]):
        through = source.get("known_through")
        unknown |= through is None or source.get("cutoff_verified") is not True
        if through is not None:
            evidence.append(chapter(through,optional=False))
        evidence += source.get("chapter_evidence",[])
    return max(evidence,default=0), unknown


def validate(raw):
    result = {field: names(raw.get(field, [])) for field in LISTS if field != "references"}
    result["references"], evidence, _ = reference_evidence(raw.get("references",[]))
    result.update(display=required(raw["display"]), pronoun=text(raw.get("pronoun") or "", 40),
                  notes=text(raw.get("notes", "")), first_chapter=chapter(raw.get("first_chapter")),
                  known_through=chapter(raw.get("known_through")), confirmed=raw.get("confirmed", False))
    if type(result["confirmed"]) is not bool:
        raise ValueError("Xác nhận tên không hợp lệ.")
    if result["first_chapter"] and (not result["known_through"] or result["known_through"] < result["first_chapter"]):
        raise ValueError("Cần khai báo chương chứa toàn bộ thông tin, từ chương xuất hiện trở đi.")
    if evidence and (result["known_through"] is None or max(evidence) > result["known_through"]):
        raise ValueError("Phạm vi thông tin phải bao phủ chương trong tham chiếu.")
    pronunciation = raw.get("pronunciation", {})
    if not isinstance(pronunciation, dict):
        raise ValueError("Thông tin cách đọc không hợp lệ.")
    variants = pronunciation.get("variants", {})
    if not isinstance(variants, dict) or len(variants) > 20:
        raise ValueError("Biến thể phát âm không hợp lệ.")
    result["pronunciation"] = {
        "hint": text(pronunciation.get("hint", ""), 200),
        "aliases": names(pronunciation.get("aliases", [])),
        "variants": {required(k): required(v) for k, v in variants.items()},
        "confirmed": pronunciation.get("confirmed", False),
    }
    if type(result["pronunciation"]["confirmed"]) is not bool:
        raise ValueError("Xác nhận phát âm không hợp lệ.")
    return result


def scoped(records, cutoff):
    return [c for c in records if not c.get("archived") and (
        cutoff is None or (c["first_chapter"] is not None and c["known_through"] is not None
                           and c["first_chapter"] <= cutoff and cutoff_evidence(c)[0] <= cutoff
                           and not cutoff_evidence(c)[1]))]


def glossary(records):
    return {"format": glossary_v0.GLOSSARY_FORMAT, "characters": [{
        "display": c["display"], "source_names": c["original_names"],
        "also_allowed": list(dict.fromkeys(c["aliases"] + c["nicknames"])),
        "first_chapter": c["first_chapter"], "pronoun": c["pronoun"] or None,
        "known_through": c["known_through"],
        "confirmed": c["confirmed"],
        "source_refs": c["references"],
        "import_sources": list(dict.fromkeys(i["reference"] for i in c.get("imports", []))),
    } for c in records]}


def artifact(data):
    content = data["content"]
    text(content, 2 * 1024 * 1024)
    try:
        source = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise ValueError("Không đọc được JSON/YAML.") from exc
    if not isinstance(source, dict) or not isinstance(source.get("characters"), list):
        raise ValueError("Chọn roster hoặc STORY_GLOSSARY/v0 có danh sách characters.")
    if source.get("format") not in (None, "story_memory_recap/v0", glossary_v0.GLOSSARY_FORMAT):
        raise ValueError("Định dạng glossary không tương thích.")
    if source.get("story_id") not in (None, data["story"]):
        raise ValueError("Tệp thuộc truyện khác.")
    through = chapter(data["known_through"], optional=False)
    for n in source.get("covers_chapters", []):
        if chapter(n, optional=False) > through:
            raise ValueError("Tệp chứa chương sau phạm vi thông tin đã khai báo.")
    if source.get("through_chapter") is not None and chapter(source["through_chapter"], optional=False) > through:
        raise ValueError("Tệp đã khai báo phạm vi muộn hơn.")
    reference = required(data["reference"])
    entries = []
    for raw in source["characters"]:
        if not isinstance(raw, dict):
            raise ValueError("Mỗi nhân vật cần là một đối tượng.")
        is_glossary = source.get("format") == glossary_v0.GLOSSARY_FORMAT
        first = chapter(raw.get("first_chapter"))
        for n in [*raw.get("chapters", []), raw.get("known_through")]:
            if n is not None and chapter(n, optional=False) > through:
                raise ValueError("Nhân vật có thông tin sau phạm vi đã khai báo.")
        if first and first > through:
            raise ValueError("Chương thông tin không được trước lần xuất hiện đầu.")
        original = names(raw.get("source_names", [])) if is_glossary else [required(raw["name"])]
        romanized = [] if is_glossary else [required(raw["romanized_name"])]
        display = required(raw["display"]) if is_glossary else romanized[0]
        aliases = names(raw.get("also_allowed" if is_glossary else "aliases", []))
        refs, reference_chapters, unknown_refs = reference_evidence([
            *raw.get("refs", []), *raw.get("source_refs", [])])
        if reference_chapters and max(reference_chapters) > through:
            raise ValueError("Tham chiếu chứa thông tin sau phạm vi đã khai báo.")
        identity = digest([source.get("format", "roster"), sorted(key(n) for n in original) or [key(display)]])
        entry = validate(dict(original_names=original, romanized_names=romanized, display=display,
                              aliases=aliases, first_chapter=first, known_through=through,
                              pronoun=raw.get("pronoun") or "", references=refs, notes=raw.get("notes", "")))
        entry["source"] = {"reference": reference, "identity": identity, "key": text(raw.get("key", "")),
                           "artifact_sha256": hashlib.sha256(content.encode()).hexdigest(),
                           "imported_confirmation": raw.get("confirmed") is True,
                           "known_through": through, "chapter_evidence": sorted(set(reference_chapters)),
                           "cutoff_verified": not unknown_refs}
        entries.append(entry)
    if len(entries) > 500 or len({e["source"]["identity"] for e in entries}) != len(entries):
        raise ValueError("Quá nhiều hoặc trùng danh tính trong tệp. Tách và làm rõ nhân vật trước khi nhập.")
    return entries


def preview(state, entries):
    proposals = []
    for incoming in entries:
        source = incoming["source"]
        matches = [c for c in state["characters"] if any(
            ref["reference"] == source["reference"] and ref["identity"] == source["identity"]
            for ref in c.get("imports", []))]
        incoming_names = {key(n) for n in [incoming["display"], *incoming["original_names"],
                                          *incoming["romanized_names"], *incoming["aliases"]]}
        candidates = [c for c in state["characters"] if incoming_names & {
            key(n) for n in [c["display"], *c["original_names"], *c["romanized_names"], *c["aliases"], *c["nicknames"]]}]
        matched = matches[0] if len(matches) == 1 else None
        proposals.append({
            "incoming": incoming, "target": matched["id"] if matched else None,
            "status": "update" if matched else ("conflict" if candidates or matches else "add"),
            "candidates": [{"id": c["id"], "display": c["display"]} for c in candidates],
            "protected": bool(matched and protected_naming(matched)),
            "current": {field: matched[field] for field in NAMING} if matched else None,
        })
    return proposals


def protected_naming(character):
    return character["confirmed"] or any(source.get("imported_confirmation") for source in character.get("imports", []))


def apply_import(state, proposals, choices):
    if not isinstance(choices, list) or len(choices) != len(proposals):
        raise ValueError("Cần chọn cách xử lý cho từng nhân vật.")
    for proposed, choice in zip(proposals, choices):
        if choice == "skip":
            continue
        target = next((c for c in state["characters"] if c["id"] == choice), None)
        if choice != "new" and target is None:
            raise ValueError("Chọn nhân vật đích hoặc tạo mới.")
        incoming = copy.deepcopy(proposed["incoming"])
        source = incoming.pop("source")
        if target is None:
            target = dict(incoming, id=uuid4().hex, archived=False, origin="imported", imports=[])
            state["characters"].append(target)
        else:
            # Confirmed editorial naming belongs to the owner. Imports can add
            # references and move disclosure later, but never replace decisions.
            if not protected_naming(target):
                for field in NAMING:
                    target[field] = incoming[field]
            target["references"] = list(dict.fromkeys(target["references"] + incoming["references"]))
            target["first_chapter"] = min(filter(None, [target["first_chapter"], incoming["first_chapter"]]), default=None)
            target["known_through"] = max(target["known_through"] or 0, incoming["known_through"]) or None
        existing = next((r for r in target["imports"] if r["reference"] == source["reference"] and
                         r["identity"] == source["identity"]), None)
        if existing is not None:
            source["imported_confirmation"] |= existing.get("imported_confirmation", False)
            target["imports"].remove(existing)
        target["imports"].append(source)


def inspect_script(db, data, records):
    row = db.execute("""SELECT v.script,e.chapters FROM versions v JOIN episodes e ON e.id=v.episode
        WHERE v.id=? AND e.id=? AND e.story=?""", (data["version"], data["episode"], data["story"])).fetchone()
    if row is None:
        raise ValueError("Phiên bản không thuộc tập / truyện đang chọn.")
    cutoff = chapter(data["cutoff"], optional=False)
    if row["chapters"]:
        end = int(re.split("[–-]", row["chapters"])[-1])
        if cutoff > end:
            raise ValueError("Phạm vi nhân vật không được vượt chương cuối của tập.")
    return json.loads(row["script"]), scoped(records, cutoff)


def export_scope(db, data, cutoff):
    if data.get("episode") is None:
        return
    episode = db.execute("SELECT chapters FROM episodes WHERE id=? AND story=?",
                         (data["episode"], data["story"])).fetchone()
    if episode is None:
        raise ValueError("Tập không thuộc truyện.")
    if episode[0] and cutoff > int(re.split("[–-]", episode[0])[-1]):
        raise ValueError("Bản xuất không được chứa thông tin sau chương cuối của tập.")


def scan(script, records):
    findings = []
    units = [{"unit_id": section["beat_id"], "text": section["text"]} for section in script["sections"]]
    vi = lexicon.load("vi")
    # Run each identity independently so shared aliases cannot merge checker inputs.
    for c in records:
        gs = glossary([c])
        roster = {"characters": [{"name": n, "romanized_name": c["display"],
                                  "aliases": c["romanized_names"] + c["original_names"]}
                                 for n in (c["original_names"] or [c["display"]])]}
        for result in glossary_v0.check(units, gs, roster):
            shared = any(other["id"] != c["id"] and key(result["claim"]) in {
                key(n) for n in [other["display"], *other["aliases"], *other["nicknames"],
                                 *other["original_names"], *other["romanized_names"]]}
                         for other in records)
            findings.append({"section": result["unit_id"], "character": c["id"],
                             "kind": "ambiguous_name" if shared else ("confirmed_name" if c["confirmed"] else "proposed_name"),
                             "message": result["explanation"],"claim":result["claim"]})
    for result in glossary_v0.pronoun_check(units, glossary(records), vi.third_person_pronouns, vi.pronoun_exceptions):
        findings.append({"section": result["unit_id"], "kind": "pronoun_warning", "message": result["explanation"],"claim":result["claim"]})
    return findings


def pronunciation_policy(records):
    identities, forms = {}, {}
    for c in records:
        for name in [c["display"], *c["original_names"], *c["romanized_names"], *c["aliases"],
                     *c["nicknames"], *c["pronunciation"]["aliases"]]:
            identities.setdefault(key(name),set()).add(c["id"])
            forms.setdefault(key(name),set()).add(name)
    conflicts = [{"normalized_name":name,"names":sorted(forms[name]),"character_ids":sorted(owners)}
                 for name,owners in sorted(identities.items()) if len(owners)>1]
    ambiguous = sorted({name for conflict in conflicts for name in conflict["names"]})
    rules = []
    for c in records:
        pronunciation = c["pronunciation"]
        if pronunciation["confirmed"] and pronunciation["hint"]:
            for name in dict.fromkeys([c["display"], *pronunciation["aliases"]]):
                if len(identities[key(name)]) == 1:
                    rules.append({"name":name,"normalized_name":key(name),"character_id":c["id"],
                                  "hint":pronunciation["hint"],"variants":pronunciation["variants"]})
    return {"rules":rules,"ambiguous":ambiguous,"conflicts":conflicts}


def pronunciation_preview(script, records):
    policy = pronunciation_policy(records)
    usable = {rule["name"]:rule["hint"] for rule in policy["rules"]}
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(usable, key=len, reverse=True)) + r")(?!\w)") if usable else None
    return {"sections": [{"beat_id": s["beat_id"],
                          "text": pattern.sub(lambda m: usable[m[0]], s["text"]) if pattern else s["text"]}
                         for s in script["sections"]], **policy}


def execute(db, action, data):
    story = data["story"]
    row = db.execute("SELECT metadata FROM stories WHERE id=?", (story,)).fetchone()
    if row is None:
        raise ValueError("Chưa chọn truyện.")
    metadata = json.loads(row[0])
    state = metadata.get("character_workspace", {"format": FORMAT, "revision": 0, "characters": []})
    if state.get("format") != FORMAT:
        raise ValueError("Phiên bản dữ liệu nhân vật không tương thích.")
    cutoff = chapter(data.get("cutoff"))
    if action == "characters":
        records = scoped(state["characters"],cutoff) if cutoff else state["characters"]
        return {"revision":state["revision"],"characters":[
            {**c,"scope_minimum":cutoff_evidence(c)[0],"scope_verified":not cutoff_evidence(c)[1]} for c in records]}
    if action == "character_preview":
        proposals = preview(state, artifact(data))
        return {"revision": state["revision"], "token": digest([state, proposals]), "proposals": proposals}
    if action in ("character_scan", "pronunciation_preview"):
        script, records = inspect_script(db, data, state["characters"])
        return {"findings": scan(script, records)} if action == "character_scan" else pronunciation_preview(script, records)
    if action in ("glossary_export", "pronunciation_export"):
        cutoff = chapter(data.get("cutoff"), optional=False)
        export_scope(db, data, cutoff)
        records = scoped(state["characters"], cutoff)
        if action == "glossary_export":
            return {**glossary(records), "story_id": story, "through_chapter": cutoff}
        policy = pronunciation_policy(records)
        safe_names = {(rule["character_id"],rule["name"]) for rule in policy["rules"]}
        result = {"format":"PRONUNCIATION_DICTIONARY/v1","story_id":story,"through_chapter":cutoff,
                  "library_revision":state["revision"],"conflict_policy":"exclude_shared_identity_names",
                  **policy,"characters":[
                      {"id":c["id"],"display":c["display"],"first_chapter":c["first_chapter"],
                       "pronunciation":{**c["pronunciation"],"aliases":[
                           name for name in c["pronunciation"]["aliases"] if (c["id"],name) in safe_names]}}
                      for c in records if (c["id"],c["display"]) in safe_names]}
        result["version"] = digest(result)
        return result
    if data.get("revision") != state["revision"]:
        raise ValueError("Thư viện nhân vật đã đổi. Tải lại trước khi lưu.")
    before = copy.deepcopy(state)
    if action == "character_save":
        raw = data["character"]
        existing = next((c for c in state["characters"] if c["id"] == raw.get("id")), None)
        if raw.get("id") and existing is None:
            raise ValueError("Nhân vật không thuộc truyện.")
        character = validate(raw)
        if existing:
            minimum, _ = cutoff_evidence(existing)
            if minimum and (character["known_through"] is None or character["known_through"] < minimum):
                raise ValueError("Không thể hạ mốc thông tin đã lưu. Giữ mốc hiện tại hoặc tăng để bao phủ nguồn.")
        character.update(id=existing["id"] if existing else uuid4().hex, archived=existing.get("archived", False) if existing else False,
                         origin=existing["origin"] if existing else "manual", imports=existing.get("imports", []) if existing else [])
        character["edited_manually"] = True
        if existing and existing.get("portrait"):
            character["portrait"] = existing["portrait"]
        if raw.get("portrait_bytes"):
            content, mime = image_payload(raw["portrait_bytes"])
            character["portrait"] = {"bytes": base64.b64encode(content).decode(), "mime": mime}
        if existing:
            state["characters"][state["characters"].index(existing)] = character
        else:
            state["characters"].append(character)
    elif action == "character_archive":
        character = next((c for c in state["characters"] if c["id"] == data["id"]), None)
        if character is None or type(data["archived"]) is not bool:
            raise ValueError("Nhân vật hoặc trạng thái không hợp lệ.")
        character["archived"] = data["archived"]
    elif action == "character_apply":
        proposals = preview(state, artifact(data))
        if data.get("token") != digest([state, proposals]):
            raise ValueError("Bản xem trước đã đổi. Xem lại trước khi áp dụng.")
        apply_import(state, proposals, data["choices"])
    else:
        raise ValueError("Thao tác nhân vật không hợp lệ.")
    if state != before:
        state["revision"] += 1
        metadata["character_workspace"] = state
        db.execute("UPDATE stories SET metadata=? WHERE id=?", (json.dumps(metadata, ensure_ascii=False), story))
    return {"revision": state["revision"], "id": character["id"]} if action == "character_save" else {"revision": state["revision"]}
