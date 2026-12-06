import assert from "node:assert/strict";
import {mkdir,readFile} from "node:fs/promises";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import path from "node:path";

export async function handoffWorkflow({js,ready,send,screenshot,tmp,python}) {
  await js("el('handoffPanel').open=true;document.querySelector('#handoffForm button').click()");
  await ready("el('handoffStatus').textContent.includes('bản sản xuất')");
  assert.equal(await js("el('handoffCreate').disabled"),true);
  await js("reloadLibrary(library.story,library.season,library.rows.find(r=>r.story===library.story && r.season===library.season && r.number===1 && JSON.parse(r.production).version).id)");
  await ready("library.rows.find(r=>r.id===library.episode).number===1");
  const reviewed={title_idea:"Chiều trở lại bến sông",sections:[
    {beat_id:"B1",text:"  Chiều ấy, An trở lại bến sông. Chiếc đò của bà ngoại vẫn neo dưới gốc bàng.\r\n"},
    {beat_id:"B2",text:"Bên kia sông, một ngọn đèn vừa sáng. An đặt giỏ ổi xuống và gọi khẽ.  "}]};
  const payload=Buffer.from(JSON.stringify(reviewed)).toString('base64');
  await js("(async()=>{const previous=JSON.parse(library.rows.find(r=>r.id===library.episode).production).version;const fresh=await api('import',{episode:library.episode,parent:library.history[0].id,filename:'Reviewed.json',kind:'external',bytes:'"+payload+"'});await api('production',{episode:library.episode,expected_version:previous,replace_from:previous,confirm_replace:true,version:fresh.version});await api('production',{episode:library.episode,expected_version:fresh.version,version:fresh.version,review:'done',script:'done'});await api('edit',{episode:library.episode,parent:fresh.version,texts:['Bản nháp mới cần đọc lại.','Lời dẫn nháp tiếp theo.']});await reloadLibrary();})()");
  const episode=await js("library.episode"),pin=await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version");
  const saved=await js("api('read',{episode:library.episode,version:"+pin+"})");
  assert.notEqual(await js("library.history[0].id"),pin);
  await js("(async()=>{const revision=sourceState.selection.current[0],collection=sourceState.selection.collection;const r=await api('source_read',{story:library.story,collection,revision});await api('source_link',{story:library.story,episode:library.episode,collection,revision,script_version:"+pin+",section:'B1',passage:r.passages[0].id});})()");
  await js("{const box=document.querySelector('#sections textarea');box.value='Lời dẫn chưa lưu lúc bàn giao';box.dispatchEvent(new Event('input',{bubbles:true}));el('episodeNotes').value='Metadata chưa lưu';el('episodeNotes').dispatchEvent(new Event('input',{bubbles:true}));el('handoffPanel').open=true;el('handoffMode').value='selected_references';el('handoffWpm').value=180;el('handoffGlossary').checked=true;document.querySelector('#handoffForm button').click();}");
  await ready("handoffPreviewRequest?.script_version==="+pin);
  assert.equal(await js("el('handoffPreview').textContent.includes('Workspace không xác nhận phê duyệt M1/M9')"),true);
  assert.deepEqual(await js("[document.querySelector('#sections textarea').value,el('episodeNotes').value]"),["Lời dẫn chưa lưu lúc bàn giao","Metadata chưa lưu"]);
  await js("el('handoffPreview').scrollIntoView({block:'start'})");
  await screenshot("handoff-preview");
  await js("window.confirm=()=>false;el('handoffCreate').click()");
  await ready("handoffPreviewRequest!==null");
  assert.equal((await js("api('handoff_history',handoffData())")).length,0);
  await js("api('source_select',sourceData({expected:sourceState.selection_revision,selection:sourceState.selection}))");
  await js("window.confirm=()=>true;el('handoffCreate').click()");
  await ready("el('handoffStatus').textContent.includes('đã đổi')");
  assert.equal(await js("el('handoffCreate').disabled"),true);
  assert.equal((await js("api('handoff_history',handoffData())")).length,0);
  assert.equal(await js("document.querySelector('#sections textarea').value"),"Lời dẫn chưa lưu lúc bàn giao");
  await js("document.querySelector('#handoffForm button').click()");
  await ready("handoffPreviewRequest!==null");
  await js("el('handoffCreate').click()");
  await ready("el('handoffStatus').textContent.includes('Đã lưu gói')");
  const history=await js("api('handoff_history',handoffData())"),identity=history[0].id;
  const directory=path.join(tmp,"handoffs");await mkdir(directory);
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:directory});
  await js("document.querySelector('#handoffHistory button').click()");
  await ready("el('handoffStatus').textContent.includes('Đã tải gói bất biến')");
  async function downloaded(dir) {
    for(let n=0;n<100;n++) {try {return await readFile(path.join(dir,'handoff-'+identity+'.zip'));}catch{await new Promise(r=>setTimeout(r,100));}}
    throw Error("Handoff ZIP download did not finish");
  }
  const first=await downloaded(directory);
  assert.equal(createHash('sha256').update(first).digest('hex'),history[0].sha256);
  const filename=path.join(directory,'handoff-'+identity+'.zip');
  const checked=spawnSync(python,["-c",[
    "import sys,zipfile,hashlib,json,base64",
    "z=zipfile.ZipFile(sys.argv[1]);m=json.loads(z.read('manifest.json'))",
    "assert m['format']=='STORYTELLING_HANDOFF/v1' and m['script_version']==int(sys.argv[2])",
    "assert m['production_version']==m['script_version'] and m['formal_m1_m9_gate']=='not_evaluated_by_workspace'",
    "assert all(hashlib.sha256(z.read(n)).hexdigest()==r['sha256'] and len(z.read(n))==r['bytes'] for n,r in m['files'].items())",
    "s=json.loads(z.read('script.json'));assert z.read('narration.txt')=='\\n\\n'.join(p['text'] for p in s['sections']).encode()",
    "assert z.read('narration.txt')==base64.b64decode(sys.argv[3])",
    "assert m['section_ids']==[p['beat_id'] for p in s['sections']]",
    "assert m['voice_studio']['native_package_import'] is False",
    "refs=json.loads(z.read('references.json'));assert refs['script_version']==m['script_version'] and refs['current']",
    "p=json.loads(z.read('pronunciation.json'));assert all(r['name']!='Lin Waner' for r in p['rules'])",
    "assert '第' not in z.read('narration.txt').decode()"
  ].join("\n"),filename,String(pin),Buffer.from(saved.script.sections.map(s=>s.text).join("\n\n")).toString('base64')],{windowsHide:true,encoding:"utf8"});
  assert.equal(checked.status,0,checked.stderr);
  await js("(async()=>{await api('edit',{episode:library.episode,parent:library.history[0].id,texts:library.current.script.sections.map((s,i)=>'Later draft '+i)});const state=await api('source_state',sourceData());await api('source_select',sourceData({expected:state.selection_revision,selection:state.selection}));const chars=await api('characters',{story:library.story});const c=chars.characters.find(c=>c.pronunciation.confirmed);c.pronunciation.hint+=' bản mới';await api('character_save',{story:library.story,revision:chars.revision,character:c});})()");
  await js("el('handoffRefresh').click()");
  await ready("el('handoffHistory').textContent.includes('Quy tắc phát âm đã khác')");
  assert.equal(await js("el('handoffHistory').textContent.includes('Có bản nháp mới hơn') && el('handoffHistory').textContent.includes('Lựa chọn nguồn đã khác')"),true);
  assert.deepEqual(await js("[document.querySelector('#sections textarea').value,el('episodeNotes').value,library.scriptDirty]"),["Lời dẫn chưa lưu lúc bàn giao","Metadata chưa lưu",true]);
  const replay=path.join(tmp,"handoff-replay");await mkdir(replay);
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:replay});
  await js("document.querySelector('#handoffHistory button').click()");
  await ready("el('handoffStatus').textContent.includes('Đã tải gói bất biến')");
  assert.deepEqual(await downloaded(replay),first);
  assert.equal(await js("(async()=>{const rows=await api('library');return JSON.parse(rows.find(r=>r.id===library.episode).production).version;})()"),pin);
  await js("el('sourcePanel').open=false;el('characterPanel').open=false;el('handoffHistoryTitle').scrollIntoView({block:'start'})");
  await screenshot("handoff-history");
  console.log("Handoff browser workflow and independent ZIP checksum verification passed");
}
