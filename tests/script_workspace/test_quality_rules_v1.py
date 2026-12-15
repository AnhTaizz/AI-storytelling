import copy
import unittest
import unicodedata

from tools.script_workspace import quality_rules_v1 as rules


def script(*texts):
    return dict(title_idea="Đêm bên sông",sections=[dict(beat_id=f"B{i}",text=t) for i,t in enumerate(texts,1)])


def options(**extra):
    return dict(language="vi",wpm=220,minimum=None,maximum=None,section_min=1,section_max=700,**extra)


def refs(count):
    return dict(available=True,links=[dict(section=f"B{i}",status="resolved",scope="current") for i in range(1,count+1)])


class QualityRulesTests(unittest.TestCase):
    def test_inserted_defects_and_controlled_false_positives(self):
        clean=script("Minh đặt quyển sách lên bàn rồi bước ra hiên để chờ người bạn cũ.","Lan khép cánh cửa và nhìn theo con đường ven sông trong ánh chiều dịu nhẹ.")
        self.assertEqual(rules.analyze(clean,options(),references=refs(2))["findings"],[])
        cases=[("schema",None,{}),("empty_section",script(""),{}),
               ("section_length",script("Ngắn."),dict(section_min=8)),
               ("target_length",clean,dict(minimum=200,maximum=300)),
               ("technical_artifact",script("```json\nĐây là lời dẫn được giữ lại.\n```"),{}),
               ("repeated_sentence",script("Minh bước qua cầu và đưa cho Lan một quyển sách mới.","Minh bước qua cầu và đưa cho Lan một quyển sách mới."),{}),
               ("near_duplicate",script("Minh bước qua cầu và đưa cho Lan một quyển sách mới vào buổi sáng.","Minh bước qua cầu và đưa cho Lan một quyển sách mới vào buổi tối."),{}),
               ("repeated_transition",script("Và rồi Minh bước vào. Và rồi Lan ngồi xuống. Và rồi đèn sáng lên. Và rồi mưa ngừng."),{}),
               ("terminology",script("Cậu gọi vật đó là smartphone và giữ nó trong túi."),dict(terminology={"smartphone":"điện thoại"}))]
        for rule,value,extra in cases:
            with self.subTest(rule=rule):
                config=options();config.update(extra)
                result=rules.analyze(value,config,references=refs(len(value["sections"]) if value else 0))
                self.assertIn(rule,{f["rule"] for f in result["findings"]})
                self.assertTrue(all(f["rule_revision"]==rules.REVISION for f in result["findings"]))
        # Intentional refrains and Japanese quotation are measured false positives, not factual errors.
        intentional=script("Tôi sẽ luôn trở về ngôi nhà này. Tôi sẽ luôn trở về ngôi nhà này.","Lan nhắc lại lời tiếng Nhật: 「大丈夫」 rồi mỉm cười.")
        findings=rules.analyze(intentional,options(),references=refs(2))["findings"]
        self.assertEqual({f["rule"] for f in findings},{"repeated_sentence","unexpected_script"})
        self.assertTrue(all(f["confidence"]=="heuristic" for f in findings))
        short=script("Đừng lo. Đừng lo. Đừng lo.","椎名真昼 bước tới và đặt chiếc cốc trên bàn.")
        self.assertEqual(rules.analyze(short,options(allowed_names=["椎名真昼"]),references=refs(2))["findings"],[])
        self.measurement=dict(format="STUDIO_QUALITY_SYNTHETIC_ACCEPTANCE/v1",rules_revision=rules.REVISION,
            inserted_defect_cases=len(cases),detected_expected_rule_cases=len(cases),clean_negative_controls=2,
            clean_control_findings=0,intentional_refrain_and_japanese_quote_control=1,
            known_heuristic_false_positive_findings=len(findings),false_positives_classified_heuristic=True,
            limitation="Small fixed synthetic UI/domain acceptance fixtures, not model evaluation or a quality score.")

    def test_unicode_locations_reference_contracts_and_long_narration_bounds(self):
        value=script("😀 Đèn sáng. Đây là câu kể dài có đủ những chi tiết cần đọc lại. Đây là câu kể dài có đủ những chi tiết cần đọc lại.")
        before=copy.deepcopy(value)
        result=rules.analyze(value,options(),references=dict(available=True,links=[dict(section="B1",status="resolved",scope="future",revision=4)]),contract=dict(compliant=False))
        for f in result["findings"]:
            if f["section"] is not None:
                self.assertEqual(f["excerpt"],value["sections"][f["section"]]["text"][f["location"]["start"]:f["location"]["end"]])
        self.assertIn("source_reference",{f["rule"] for f in result["findings"]})
        self.assertIn("reviewed_plan_contract",{f["rule"] for f in result["findings"]})
        self.assertEqual(value,before)
        decomposed=script("😀 "+unicodedata.normalize("NFD","chuyển "*12))
        frequency=rules.analyze(decomposed,options(),references=refs(1))
        vocabulary=next(f for f in frequency["findings"] if f["rule"]=="repetitive_vocabulary")
        self.assertEqual(vocabulary["confidence"],"heuristic")
        self.assertEqual(vocabulary["excerpt"],decomposed["sections"][0]["text"][vocabulary["location"]["start"]:vocabulary["location"]["end"]])
        section_limited=rules.analyze(script(*["Một đoạn."]*501),options(),references=refs(501))
        self.assertTrue(section_limited["limited"])
        self.assertIn("section_limit",{f["rule"] for f in section_limited["findings"]})
        missing=rules.analyze(value,options(),references=dict(available=True,links=[dict(section="removed-section",status="resolved",scope="current")]))
        self.assertIn("source_reference",{f["rule"] for f in missing["findings"]})
        # 13,200 narration units equals sixty minutes at the provisional 220-unit rate.
        text=" ".join(f"chữ{i}" for i in range(13200))
        long=rules.analyze(script(text),options(),references=refs(1))
        self.assertEqual(long["metrics"]["narration_units"],13200)
        self.assertEqual(long["metrics"]["seconds_estimate"],3600)
        self.assertLessEqual(len(long["findings"]),500)
        repeated=rules.analyze(script("Một câu kể đủ dài để kiểm tra giới hạn lặp. "*4500),options())
        self.assertTrue(repeated["limited"])
        self.assertLessEqual(len(repeated["findings"]),500)
        self.assertEqual(len(rules.fingerprint()),64)

    def test_spoken_text_mixed_script_placeholders_formatting_and_tts_risks(self):
        # P0-derived regression patterns: mixed-script token, redaction placeholders, guillemets, jammed turns, TTS risks.
        cases=[
            ("mixed_script_token","deterministic","Chitose hỏi cậu không thấy羨 tị với Kadowaki à?"),
            ("source_placeholder","deterministic","Hội họp tại số nhà cũ trên phố □□ của ông ×× ở làng ××."),
            ("spoken_formatting","deterministic","Mahiru ngập ngừng chọn chữ «náo nhiệt» rồi đáp “không sao đâu”."),
            ("spoken_formatting","deterministic","“Vì sao ông hiện hồn?” “Để biết danh tiếng.” “Linh hồn cũng ham danh sao?” “Tôi không thôi muốn được.”"),
            ("tts_pronunciation_risk","tts_risk","Tôi rời quán trọ ở Kamikōchi và nghe nhắc tới Sen no Rikyū."),
            ("tts_pronunciation_risk","tts_risk","Cô ấy khóc lớn rồi kêu Qur-r-r-r-r giữa phòng."),
            ("tts_pronunciation_risk","tts_risk","Viên cảnh sát bảo hãy tra điều 1285 ở nhiệt độ 50°F."),
            ("tts_pronunciation_risk","tts_risk","Nhân lúc rảnh cô còn làm thêm bánh mille-feuille cho bữa tối."),
        ]
        for expected_rule,expected_conf,sample_text in cases:
            with self.subTest(rule=expected_rule,sample=sample_text[:32]):
                value=script(sample_text)
                before=copy.deepcopy(value)
                result=rules.analyze(value,options(),references=refs(1))
                # Original narration is never mutated or rewritten.
                self.assertEqual(value,before)
                matched=[f for f in result["findings"] if f["rule"]==expected_rule]
                self.assertTrue(matched,f"Expected {expected_rule} in {[f['rule'] for f in result['findings']]}")
                self.assertTrue(all(f["confidence"]==expected_conf for f in matched))
                self.assertTrue(all(f["severity"]=="warning" for f in matched))
                for f in matched:
                    self.assertEqual(f["excerpt"],sample_text[f["location"]["start"]:f["location"]["end"]])
        # Legitimate Vietnamese prose, quotes, line-broken dialogue, em-dash dialogue, small numbers, math ×, and allowed names stay clean.
        clean_controls=script(
            "— Cậu đừng lo, tớ chỉ mua 2 cái bánh với giá 2 × 3 xu thôi.",
            "Mahiru mỉm cười đáp: “Không sao đâu, Fujimiya.” rồi đặt bát cháo xuống bàn.",
            "“Cậu ăn đi.”\n“Cảm ơn cậu.”\n“Không có gì đâu.”",
        )
        clean_result=rules.analyze(clean_controls,options(allowed_names=["Fujimiya","Mahiru"]),references=refs(3))
        self.assertEqual(clean_result["findings"],[])
        # Pure non-Latin script (e.g. Cyrillic) triggers heuristic unexpected_script only, not deterministic mixed_script_token.
        cyrillic=rules.analyze(script("Nhân vật nhắc tới từ Москва trong câu chuyện."),options(),references=refs(1))
        self.assertEqual({f["rule"] for f in cyrillic["findings"]},{"unexpected_script"})
