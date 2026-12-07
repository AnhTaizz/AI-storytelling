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
