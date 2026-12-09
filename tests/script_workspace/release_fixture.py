"""Reproducible offline RC inputs. Refuses an existing destination; creates no database."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from test_intelligence import brief


def build(destination):
    destination.mkdir(parents=True, exist_ok=False)
    chapters = destination / 'chapters'
    chapters.mkdir()
    manifest = dict(contract_version='LIGHT_NOVEL_INGESTION/v0', story_id='rc-rain',
                    stream_id='rc-synthetic-v1', source_language='vi', documents=[])
    for n in range(1, 328):
        raw = (f'Chapter {n}\r\n\r\nSOURCE ONLY SECRET {n}. Minh gặp Lan ở bến sông trong cơn mưa. '
               'Minh giữ chiếc ô rồi trao ô cho Lan. Hai người đứng dưới mái hiên chờ mưa ngừng.').encode()
        name = f'chapter_{n:03}.txt'
        (chapters / name).write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        manifest['documents'].append(dict(path=name, order=n, document_id=f'rc-chapter-{n}', expected_sha256=digest))
        if n <= 3:
            payload = dict(format='story_memory/v0', chapter_order=n, source_version=digest,
                           brief_fingerprint='rc-synthetic-v1', producer='synthetic-only', brief=brief(n))
            (destination / f'memory_{n}.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf8')
    (destination / 'roster.json').write_text(json.dumps(dict(characters=[dict(
        key='M',name='Minh',romanized_name='Minh',aliases=['Chung'],first_chapter=1,refs=['c1.CH1'])],warnings=[]),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    plan=dict(logline='Mưa bên sông',hook=dict(idea='Chiếc ô',event_refs=[]),beats=[dict(
        id=f'B{n}',purpose='Kể chuyện',event_refs=[],emotional_note=None,commentary_idea=None,target_words=3300)
        for n in (1,2)],callbacks=[],omitted_events=[],closing_hook=None)
    (destination / 'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (destination / 'compression.txt').write_text('Minh đưa ô cho Lan. Mưa vẫn rơi.\n',encoding='utf8')
    (destination / 'README.txt').write_text(
        'Dữ liệu tổng hợp, không phải nguyên tác hay phản hồi LLM.\n'
        '327 chương; tập 1 dùng chương 2–3, lịch sử chương 1.\n'
        'Chọn manifest.json cùng 327 TXT trong chapters; memory_1..3.json có hash byte gốc.\n', encoding='utf8')
    for minutes in (30, 60):
        # Repeat a fixed sentence; verify duration with the unchanged pipeline counter.
        text = 'Minh đưa chiếc ô cho Lan rồi chờ mưa ngừng. '
        units = len(text.split())
        narration = (text * ((minutes*220)//units)).strip()
        (destination / f'narration-{minutes}m.json').write_text(json.dumps(dict(
            title_idea=f'Mưa bên bến sông · tổng hợp {minutes} phút',
            sections=[dict(beat_id='B1',text=narration),dict(beat_id='B2',text='Đèn sáng.')]),
            ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    inventory = {str(p.relative_to(destination)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(destination.rglob('*')) if p.is_file()}
    (destination / 'checksums.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf8')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    print(build(args.destination.resolve()))
