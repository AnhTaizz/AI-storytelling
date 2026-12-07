"""Bounded editorial inspections. Heuristics never establish factual correctness."""
import hashlib
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from tools.story_pipeline import checks

REVISION = "STUDIO_QUALITY_RULES/v1"
MAX_FINDINGS = 500
MAX_SENTENCES = 4000
STOP = set("những người không nhưng chuyện trong được cũng này của đang rằng một các với khi thì đã lại cho đến và là có ở đó cô cậu anh nàng họ mình nó tôi bạn".split())
TRANSITIONS = ("thế nhưng", "lúc này", "thế là", "và rồi", "không chỉ vậy")


def normalize(value):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFC",value).casefold()))


def fingerprint():
    paths = [Path(__file__),Path(__file__).with_name("quality.py"),Path(checks.__file__),Path(__file__).with_name("characters.py"),
             Path(__file__).with_name("sources.py"),Path(__file__).with_name("workbench.py")]
    return hashlib.sha256(b"\0".join(p.read_bytes().replace(b"\r\n",b"\n") for p in paths)).hexdigest()


def analyze(script, config, character_findings=(), references=None, contract=None):
    from .workspace import validate
    findings = []
    sections = script.get("sections",[]) if isinstance(script,dict) else []
    sections = sections if isinstance(sections,list) else []
    texts = [s.get("text","") if isinstance(s,dict) and isinstance(s.get("text",""),str) else "" for s in sections]

    def add(rule, message, category="heuristic", section=None, start=0, end=None, evidence=None, severity="warning"):
        if len(findings)>=MAX_FINDINGS:return
        content = texts[section] if section is not None and section<len(texts) else ""
        start = max(0,min(start,len(content)))
        end = min(len(content),end if end is not None else start+200)
        findings.append(dict(rule=rule,rule_revision=REVISION,section=section,
            location=dict(start=start,end=end,unit="Unicode code points"),excerpt=content[start:end],
            section_sha256=hashlib.sha256(content.encode()).hexdigest(),severity=severity,confidence=category,
            explanation=message,evidence=evidence or {},
            suggestion="Đọc đoạn và nguồn liên quan; ghi nhận xác nhận/bác bỏ hoặc đề xuất sửa. Không tự thay lời dẫn."))
    try:
        validate(script)
    except (ValueError,TypeError,KeyError) as exc:
        add("schema",str(exc),"deterministic",severity="error")
    if len(sections)>500:
        add("section_limit","Chỉ kiểm tra chi tiết 500 đoạn đầu; báo cáo chưa đầy đủ.","deterministic",severity="warning")
    total = checks.count_words("\n\n".join(texts))
    minimum,maximum = config.get("minimum"),config.get("maximum")
    if minimum is not None and not minimum<=total<=maximum:
        add("target_length",f"{total} đơn vị lời dẫn; yêu cầu {minimum}–{maximum}.","deterministic",evidence=dict(actual=total,minimum=minimum,maximum=maximum))
    sentences, exact, index = [],{},defaultdict(list)
    counts = Counter()
    for n,content in enumerate(texts[:500]):
        units = checks.count_words(content)
        if not content.strip():add("empty_section","Đoạn lời dẫn rỗng.","deterministic",n,severity="error")
        elif units<config["section_min"] or units>config["section_max"]:
            add("section_length",f"Đoạn có {units} đơn vị; ngưỡng gợi ý {config['section_min']}–{config['section_max']}.",section=n)
        for artifact in checks.find_artifacts(content):
            add("technical_artifact",artifact,section=n)
        clean = content
        for name in config.get("allowed_names",[]):
            clean = clean.replace(name," "*len(name))
        foreign = checks.foreign_script_characters(clean,config["language"])
        if foreign:
            pos = next((i for i,c in enumerate(clean) if c in foreign),0)
            add("unexpected_script","Ký tự khác hệ chữ đích; có thể là tên Nhật hoặc trích dẫn có chủ ý, cần người đọc kiểm tra.",section=n,start=pos,evidence=dict(sample="".join(foreign[:20])))
        for term,replacement in config.get("terminology",{}).items():
            match = re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",content,re.I)
            if match:add("terminology",f"Xuất hiện thuật ngữ do người dùng yêu cầu kiểm tra: {term}; cách dùng mong muốn: {replacement}.","deterministic",n,match.start(),match.end(),dict(term=term,preferred=replacement))
        counts.update(t for t in normalize(content).split() if len(t)>=6 and t not in STOP)
        for sentence in re.finditer(r"[^.!?。！？\n]+(?:[.!?。！？]+[\"”’」』]*)?",content):
            if len(sentences)>=MAX_SENTENCES:break
            raw = sentence.group();norm = normalize(raw);tokens=norm.split()
            if len(tokens)<5:continue
            location=dict(section=n,start=sentence.start(),end=sentence.end())
            previous = exact.get(norm)
            if previous is not None:
                add("repeated_sentence","Câu lặp nguyên dạng sau chuẩn hóa khoảng trắng/chữ hoa. Có thể là điệp ngữ hoặc trích dẫn có chủ ý.",section=n,start=sentence.start(),end=sentence.end(),evidence=dict(previous=previous))
            elif len(tokens)>=10:
                grams = {tuple(tokens[i:i+3]) for i in range(len(tokens)-2)}
                candidates = Counter(j for gram in grams for j in index[gram][-16:])
                for j,_ in candidates.most_common(50):
                    old,old_location=sentences[j]
                    if old and len(old&grams)*100>=85*len(old|grams):
                        add("near_duplicate","Đoạn câu có tập cụm ba từ gần trùng; kiểm tra thủ công, không khẳng định là lỗi kể chuyện.",section=n,start=sentence.start(),end=sentence.end(),evidence=dict(previous=old_location,shared=len(old&grams),union=len(old|grams)))
                        break
                for gram in grams:index[gram].append(len(sentences))
            else:
                grams=set()
            exact.setdefault(norm,location)
            # A repeated sentence needs no further near-duplicate indexing.
            sentences.append((set() if previous is not None else {tuple(tokens[i:i+3]) for i in range(len(tokens)-2)},location))
        for transition in TRANSITIONS:
            matches=list(re.finditer(r"(?:^|[.!?]\s+)"+re.escape(transition)+r"\b",content,re.I))
            if len(matches)>=4:
                add("repeated_transition",f"Cụm chuyển ý “{transition}” lặp ít nhất bốn lần trong đoạn.",section=n,start=matches[0].start())
    if len(sentences)>=MAX_SENTENCES:
        add("sentence_limit","Đã đạt 4.000 câu; phần kiểm tra lặp câu có giới hạn, không được coi là đã kiểm tra hết.","deterministic")
    for term,count in counts.most_common(8):
        if count>=12 and count/max(1,total)>=0.06:
            for n,content in enumerate(texts[:500]):
                match=next((m for m in re.finditer(r"\S+",content) if normalize(m.group())==term),None)
                if match:
                    add("repetitive_vocabulary",f"Từ “{term}” xuất hiện {count} lần; cảnh báo tần suất, không phải lỗi đã xác nhận.",section=n,start=match.start(),evidence=dict(term=term,count=count))
                    break
    for found in character_findings:
        n=next((i for i,s in enumerate(sections) if isinstance(s,dict) and s.get("beat_id")==found["section"]),None)
        if n is None:continue
        claim=found.get("claim","");start=texts[n].find(claim) if claim else 0
        add("character_"+found["kind"],found["message"],"deterministic" if found["kind"]=="confirmed_name" else "heuristic",
            n,max(0,start),max(0,start)+len(claim) if claim else None,dict(character=found.get("character"),policy=found["kind"]))
    if contract and contract.get("compliant") is False:
        add("reviewed_plan_contract","Sai định dạng yêu cầu hoặc không khớp beat/thứ tự của đúng plan đã ghim.","deterministic",evidence=contract,severity="error")
    references=references or dict(available=False,links=[])
    linked=set()
    for link in references.get("links",[]):
        n=next((i for i,s in enumerate(sections) if isinstance(s,dict) and s.get("beat_id")==link["section"]),None)
        if n is None or link.get("status")!="resolved" or link.get("scope") in {"future","unverified"}:
            add("source_reference","Tham chiếu chưa giải quyết hoặc ngoài phạm vi được kiểm tra.","deterministic",n,evidence=link,severity="error")
        elif n is not None:linked.add(n)
    if not references.get("available"):
        add("reference_unavailable","Không có ánh xạ đoạn lời dẫn → đoạn nguồn cho input này. Không thể suy ra độ trung thành.","unavailable")
    elif len(linked)<len(texts):
        add("reference_coverage",f"{len(linked)}/{len(texts)} đoạn có tham chiếu nguồn giải quyết được. Số liên kết không đo độ đúng sự thật.","heuristic",evidence=dict(linked_sections=sorted(linked),total_sections=len(texts)))
    limited=len(findings)>=MAX_FINDINGS or len(sections)>500 or len(sentences)>=MAX_SENTENCES
    return dict(findings=findings,metrics=dict(narration_units=total,seconds_estimate=round(total*60/config["wpm"]),
        wpm=config["wpm"],sections=len(texts),target_known=minimum is not None,linked_sections=len(linked),
        reference_sections=len(texts),references_available=references.get("available",False)),limited=limited,
        disclaimer="Kiểm tra biên tập; không phải phê duyệt M1/M9, không phải đánh giá sự thật hay điểm AI tổng thể.")
