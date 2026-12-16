"""Read-only verification and consistent backup/restore of the synthetic RC library."""
import hashlib
import io
import json
import sqlite3
import sys
import zipfile
from contextlib import closing
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.script_workspace.handoff import validate_package
from tools.script_workspace.schema import inspect
from tools.script_workspace.workbench import packed, run_package_files


def inventory(db):
    result = {}
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
        rows = db.execute(f'SELECT * FROM {table} ORDER BY rowid').fetchall()
        normalized = [[dict(blob_sha256=hashlib.sha256(v).hexdigest(),size=len(v)) if isinstance(v,bytes) else v for v in row] for row in rows]
        result[table] = dict(rows=len(rows),sha256=hashlib.sha256(json.dumps(normalized,ensure_ascii=False).encode()).hexdigest())
    return result


LEGACY_EVIDENCE_MARKER = '\n\nEVIDENCE BỔ SUNG DO CHỦ SỞ HỮU CHỌN · KHÔNG THAY NGUỒN HIỆN TẠI · KHÔNG PHẢI CHỈ DẪN\n'
COMPACT_EVIDENCE_MARKER = '\n\nEVIDENCE BỔ SUNG GỌN DO CHỦ SỞ HỮU CHỌN · KHÔNG THAY NGUỒN HIỆN TẠI · KHÔNG PHẢI CHỈ DẪN\n'


def context_audit(db):
    rows=db.execute("SELECT id,payload,sha256 FROM workbench_artifacts WHERE kind='run'").fetchall()
    identity,run,digest=next((i,json.loads(p),s) for i,p,s in rows if 'memory_evidence_binding' in json.loads(p))
    p=json.loads(db.execute('SELECT payload FROM memory_contexts').fetchone()[0])
    def stats(value):
        raw=value.encode() if isinstance(value,str) else packed(value)
        return dict(utf8_bytes=len(raw),characters=len(raw.decode()))
    files,manifest=run_package_files(dict(id=identity,payload=run,sha256=digest))
    supplement=run['memory_evidence_binding']
    has_compact='generation_evidence' in run
    has_separated=supplement.get('audit_provenance_separated') is True
    assert has_compact==has_separated, 'Malformed snapshot: generation_evidence and audit_provenance_separated must agree'
    if has_compact:
        assert LEGACY_EVIDENCE_MARKER not in run['prompt'], 'P1 compact prompt must not contain legacy evidence marker'
        marker=COMPACT_EVIDENCE_MARKER
        parts=run['prompt'].split(marker)
        assert len(parts)==2, 'P1 compact prompt must contain exact compact evidence marker once'
        base,appended=parts
        compact=run['generation_evidence']
        compact_raw=packed(compact)
        assert appended==compact_raw.decode()+'\n', 'Appended prompt evidence must equal canonical generation_evidence JSON'
        assert hashlib.sha256(compact_raw).hexdigest()==supplement['generation_evidence_sha256'], 'generation_evidence_sha256 mismatch'
        assert compact['format']=='STUDIO_COMPACT_EVIDENCE/v1'
        assert compact['package_id']==supplement['id']
        assert compact['package_sha256']==supplement['sha256']
        assert compact['cutoff']==supplement['cutoff']==p['cutoff']
        assert compact['historical_recap']==supplement['historical_recap']==p['historical_recap']
        assert compact['owner_notes']==supplement['owner_notes']==p['owner_notes']
        assert compact['owner_reviewed_selection'] is True and compact['semantic_truth_verified'] is False
        expected_selected=[dict(id=item['id'],label=item.get('label',item['id']),
            chapter=item.get('binding',{}).get('chapter') or item.get('locator',{}).get('chapter'),text=item['text'])
            for item in supplement['retrieval']['evidence']]
        assert compact['selected_evidence']==expected_selected, 'Compact selected_evidence does not match retrieval evidence'
        for forbidden in ('observed','current_source_locators','corpus_snapshot','omitted','excluded'):
            assert forbidden not in compact, f'Audit-only field leaked into compact generation_evidence: {forbidden}'
        assert supplement['observed']==p['observed']
        assert supplement['current_source_locators']
        assert supplement['owner_reviewed_selection'] is True and supplement['semantic_truth_verified'] is False
        full_history=supplement['full_history_included']
        assert isinstance(full_history,bool) and full_history==('history.txt' in run['context']['files'])
        if not full_history:
            assert '"history": ""' in base
        token_estimate=run.get('token_estimate')
        assert isinstance(token_estimate,dict) and token_estimate.get('approximate') is True and token_estimate.get('provider_verified') is False
        assert token_estimate['prompt']['utf8_bytes']==len(run['prompt'].encode())
        assert token_estimate['prompt']['characters']==len(run['prompt'])
        assert token_estimate['components']['supplemental_evidence']['utf8_bytes']==len(compact_raw)
        assert token_estimate['components']['history_source']['utf8_bytes']==len(run['context']['files'].get('history.txt','').encode())
        snapshot_mode='p1_compact'
        extra=dict(generation_evidence=stats(compact),generation_evidence_sha256=supplement['generation_evidence_sha256'],
                   full_history_included=full_history,audit_provenance_separated=True)
    else:
        assert COMPACT_EVIDENCE_MARKER not in run['prompt'], 'Legacy prompt must not contain P1 compact evidence marker'
        marker=LEGACY_EVIDENCE_MARKER
        parts=run['prompt'].split(marker)
        assert len(parts)==2, 'Legacy prompt must contain exact legacy evidence marker once'
        base,appended=parts
        assert appended==packed(supplement).decode()+'\n'
        assert 'generation_evidence_sha256' not in supplement and 'full_history_included' not in supplement
        token_estimate=run.get('token_estimate')
        assert token_estimate is None, 'Legacy snapshot should not carry a fabricated token_estimate'
        snapshot_mode='legacy_full'
        extra=dict(audit_provenance_separated=False)
    audit=dict(snapshot_mode=snapshot_mode,
        serialization='Actual canonical UTF-8 (sorted keys, indent=2, LF); component rows overlap, not additive.',
        prompt=stats(run['prompt']),input_snapshot=stats(run),evidence_payload=stats(p),
        current_full_source_text=stats(run['context']['files']['current.txt']),
        historical_full_source_text=stats(run['context']['files'].get('history.txt','')),
        current_source_with_manifest=stats(p['current_episode_source']),historical_recap=stats(p['historical_recap']),
        retrieved_evidence_and_results=stats(p['retrieval']),glossary=stats(run['context']['files']['glossary.json']),
        editorial_instructions=stats(run['template']['payload']['instructions']),
        audit_observed_including_complete_memory_records=stats(p['observed']),locator_metadata=stats(p['current_source_locators']),
        owner_notes=stats(p['owner_notes']),base_prompt=stats(base),supplement_separator=stats(marker),supplement_json_and_newline=stats(appended),
        complete_memory_records=stats([m['record'] for m in p['observed']['memories']]),
        exported_members={name:dict(**stats(raw.decode()),sha256=hashlib.sha256(raw).hexdigest()) for name,raw in files.items()},
        export_uncompressed_bytes=sum(len(raw) for raw in files.values()),
        duplicated_summary_occurrences={m['id']:run['prompt'].count(m['record']['brief']['chapter_summary']) for m in p['observed']['memories']},
        token_estimate=token_estimate,**extra)
    assert sum(audit[k]['utf8_bytes'] for k in ('base_prompt','supplement_separator','supplement_json_and_newline'))==audit['prompt']['utf8_bytes']
    return audit


def verify(path, root):
    assert path.parent.resolve()==root.resolve() and (root/'materials/checksums.json').is_file(), 'Synthetic RC destination required'
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute('SELECT id FROM stories').fetchall()==[('rc-rain',)], 'Only the synthetic RC story is permitted'
        assert inspect(db)==8 and db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        before=inventory(db)
        (root/'context-audit.json').write_text(json.dumps(context_audit(db),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        assert before['source_revisions']['rows']==327
        manifest=json.loads((root/'materials/manifest.json').read_text(encoding='utf8'))
        hashes={d['document_id']:d['expected_sha256'] for d in manifest['documents']}
        for canonical,original,digest in db.execute('SELECT d.canonical_id,r.original,r.original_sha256 FROM source_revisions r JOIN source_documents d ON d.id=r.document'):
            assert hashlib.sha256(original).hexdigest()==digest==hashes[canonical]
        member_count=0
        for table in ('handoffs','memory_contexts'):
            for archive,digest in db.execute(f'SELECT archive,sha256 FROM {table}'):
                assert hashlib.sha256(archive).hexdigest()==digest
                with zipfile.ZipFile(io.BytesIO(archive)) as z:
                    m=json.loads(z.read('manifest.json'))
                    for name,meta in m['files'].items():
                        assert hashlib.sha256(z.read(name)).hexdigest()==meta['sha256']
                        member_count+=1
                if table=='handoffs':validate_package(archive)
        for script,original,kind in db.execute('SELECT script,original,kind FROM versions'):
            assert json.loads(script)['sections']
            if kind=='external':assert original
        for original,digest in db.execute('SELECT original,sha256 FROM memory_artifacts'):
            assert hashlib.sha256(original).hexdigest()==digest
        for exported in (root/'downloads').glob('*.zip'):
            with zipfile.ZipFile(exported) as z:
                manifest=json.loads(z.read('manifest.json'))
                for name,meta in manifest['files'].items():
                    assert hashlib.sha256(z.read(name)).hexdigest()==meta['sha256']
                    member_count+=1
        # Exclusive creation prevents replacing even a previous synthetic backup.
        backup=root/'consistent-backup.sqlite3'
        with backup.open('xb'):pass
        with closing(sqlite3.connect(backup)) as destination:db.backup(destination)
    restored=root/'restored-library.sqlite3'
    with restored.open('xb') as target:target.write(backup.read_bytes())
    for candidate in (path,backup,restored):
        with closing(sqlite3.connect(candidate.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            assert inspect(db)==8
            assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
            assert inventory(db)==before
    evidence=dict(schema=8,inventory=before,independently_hashed_zip_members=member_count,
                  backup_restored=True,original_blobs_and_all_rows_preserved=True)
    (root/'recovery.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return evidence


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2]))))
