import assert from "node:assert/strict";
import {mkdir,writeFile,readFile} from "node:fs/promises";
import path from "node:path";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";

export async function batchWorkflow({js,ready,send,tmp,python,screenshot,waitFor}) {
  async function selectFiles(selector,files){const {root}=await send('DOM.getDocument');const {nodeId}=await send('DOM.querySelector',{nodeId:root.nodeId,selector});await send('DOM.setFileInputFiles',{nodeId,files});}
  async function click(id){
    const r=await js(`(()=>{const n=el(${JSON.stringify(id)});n.scrollIntoView({block:'center'});const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height};})()`);
    assert.ok(r.w>0 && r.h>0,'Visible batch control '+id);
    await send('Input.dispatchMouseEvent',{type:'mousePressed',x:r.x,y:r.y,button:'left',clickCount:1});
    await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:r.x,y:r.y,button:'left',clickCount:1});
  }
  console.log('Phase 7 browser: retaining cross-workspace drafts');
  const snapshot="[library.story,library.season,library.episode,...[...el('sections').querySelectorAll('textarea')].map(n=>n.value),el('description').value,el('episodeNotes').value,el('productionNotes').value,[...el('file').files].map(f=>f.name),handoffPreviewRequest?.token]";
  await js("showWorkspace('production');document.querySelector('#handoffForm button').click()");await ready("handoffPreviewRequest!==null");
  await js("(()=>{for(const id of ['description','episodeNotes','productionNotes']){el(id).value='Nháp giữ lại '+id;el(id).dispatchEvent(new Event('input',{bubbles:true}));}const t=document.querySelector('#sections textarea');t.value='Lời dẫn chưa lưu trong thử lô 😀';t.dispatchEvent(new Event('input',{bubbles:true}));showWorkspace('library');el('batchPanel').open=true;el('bootstrapSteps').open=true;})()");
  const pendingFile=path.join(tmp,'Narration chưa nhập.txt');await writeFile(pendingFile,'Tệp chờ nhập trong editor.');await selectFiles('#file',[pendingFile]);
  const held=await js(snapshot);
  console.log('Phase 7 browser: previewing bootstrap');
  await js("el('bootId').value='batch-327';el('bootTitle').value='Truyện 327 chương';el('bootSeason').value='Mùa thử';el('bootCollection').value='Nguồn Nhật'");await click('bootPreviewButton');
  await ready("!el('bootApply').disabled");
  await js("window.batchFetchBase=window.fetch;window.batchFail=null;window.fetch=(url,init)=>String(url)==='/api/'+batchFail ? Promise.resolve(Response.json({error:'Lỗi thử lô'},{status:503})) : batchFetchBase(url,init);batchFail='batch_bootstrap_apply'");await click('bootApply');
  try {
    await ready("el('message').textContent==='Lỗi thử lô'");assert.deepEqual(await js(snapshot),held);
    await js("batchFail=null");await click('bootApply');await ready("el('batchStory').value==='batch-327'");
    assert.equal(await js("[...document.querySelectorAll('.batch-target')].every(p=>p.textContent.includes('Truyện 327 chương'))&&JSON.parse(el('batchStoryTechnical').querySelector('pre').textContent).story==='batch-327'"),true);
    assert.deepEqual(await js(snapshot),held);
    await js("el('bootstrapSteps').scrollIntoView()");await screenshot("phase7-bootstrap");
    const sourceDir=path.join(tmp,"327 synthetic chapters");await mkdir(sourceDir);
    const chapterFiles=[];
    for(let n=1;n<=327;n++){const f=path.join(sourceDir,`chapter_${String(n).padStart(3,'0')}.txt`);await writeFile(f,`第${n}章\r\n\r\nNguyên tác tổng hợp chương ${n}. 😀\r\n`);chapterFiles.push(f);}
    await js("el('batchChapterPanel').open=true");await selectFiles('#batchChapterFiles',chapterFiles);await ready("batchState.chapters.length===327");
    await js("batchState.chapters[1].order.value=1;el('batchChapterPreview').click()");await ready("el('message').textContent.toLowerCase().includes('trùng')");
    assert.equal(await js("batchState.chunks.length"),0);
    await js("batchState.chapters[1].order.value=2;el('batchChapterPreview').click()");await ready("batchState.chunks.length===14");
    assert.doesNotMatch(await js("el('batchChapterStatus').textContent"),/[a-f\d]{32}/i);
    assert.ok((await js("JSON.parse(el('batchSourcePlanReport').textContent).approved_stream")).includes(await js("el('batchCollection').value")));
    const verified=await js("JSON.parse(el('batchSourcePlanReport').textContent).observed.verified_batches");
    assert.deepEqual(verified,await js("batchState.chunks.map(c=>({index:c.request.index,documents:c.report.documents}))"));
    assert.equal(verified[0].documents[0].original_sha256,createHash('sha256').update(await readFile(chapterFiles[0])).digest('hex'));
    assert.equal(await js("el('batchSourcePlanReport').closest('details').open"),false);
    await js("el('batchSourcePlanReport').closest('details').open=true");
    assert.ok((await js("el('batchSourcePlanReport').textContent")).includes(verified[0].documents[0].document_id));
    await js("el('batchSourcePlanReport').closest('details').open=false");
    assert.equal(await js("batchState.chunks.every(c=>c.request.files.length<=25)"),true);
    await js("el('batchChapterApply').click()");await ready("batchState.next===1");
    await js("batchFail='batch_sources_apply';el('batchChapterApply').click()");await ready("el('message').textContent==='Lỗi thử lô'");
    assert.equal(await js("batchState.next"),1);
    await js("batchFail=null");
    for(let n=2;n<=14;n++){await click('batchChapterApply');await ready("batchState.next==="+n);}
    const target=await js("({...batchTargets(),collection:el('batchCollection').value})");
    assert.equal(await js("api('source_state',{story:'batch-327'}).then(s=>s.revisions.length)"),327);
    assert.deepEqual(await js(snapshot),held);
    await js("el('batchChapterPreview').click()");await ready("batchState.chunks.length===14 && batchState.next===0");
    assert.equal(await js("batchState.chunks.every(c=>c.report.documents.every(d=>d.status==='identical'))"),true);
    await js("el('batchChapterApply').click()");await ready("batchState.next===1");
    assert.equal(await js("api('source_state',{story:'batch-327'}).then(s=>s.revisions.length)"),327);
    await js("el('batchChapterPanel').scrollIntoView()");await screenshot("phase7-chapters");
    await js("el('batchPlanPanel').open=true;el('planLast').value=5;el('planSize').value=2;el('batchSuggest').click()");await ready("el('batchPlanText').value.includes('3 | 5')");
    await js("el('batchPlanText').value="+JSON.stringify("1 | 1–3 | Mở đầu\n2 | 4–5 | Tiếp nối")+";el('batchPlanPreview').click()");await ready("!el('batchPlanApply').disabled");
    await js("el('batchPlanApply').click()");await ready("el('batchPlanApply').disabled");
    await js("el('batchPlanPreview').click()");await ready("batchState.previews.plan?.report.every(r=>r.status==='existing')");
    const jsonFile=path.join(tmp,'Tập một.json'),textFile=path.join(tmp,'Tập hai.txt');
    await writeFile(jsonFile,JSON.stringify({title_idea:"Đèn sáng",sections:[{beat_id:"B1",text:"Bản gốc một. 😀"}]}));await writeFile(textFile,'Bản gốc hai.\r\n\r\nLời kể tiếp.');
    await js("el('batchScriptPanel').open=true");await selectFiles('#batchScriptFiles',[jsonFile,textFile]);await ready("batchState.scripts.length===2");
    await js("el('batchScriptPreview').click()");await ready("el('message').textContent.includes('Chọn mã tập')");
    await js("batchState.scripts.forEach((r,i)=>{r.choice.selectedIndex=i+1;r.kind.value=i?'external':'generated';});el('batchScriptPreview').click()");await ready("!el('batchScriptApply').disabled");
    await js("batchFail='batch_script_apply';el('batchScriptApply').click()");await ready("el('message').textContent==='Lỗi thử lô'");
    await js("batchFail=null;el('batchScriptApply').click()");await ready("el('batchScriptApply').disabled && el('batchScriptReport').textContent.includes('versions')");
    assert.deepEqual(await js(snapshot),held);
    const imported=await js("JSON.parse(el('batchScriptReport').textContent).versions");
    await js("el('batchScriptPreview').click()");await ready("batchState.previews.script?.report.every(r=>r.status==='identical')");
    await js("el('batchScriptApply').click()");await ready("el('batchScriptApply').disabled");
    assert.deepEqual(await js("JSON.parse(el('batchScriptReport').textContent).versions"),imported);
    await js("el('batchScriptPanel').scrollIntoView()");await screenshot("phase7-script-import");
    // Changing batch targets invalidates previews and mapping while keeping selected files.
    const secondSeason=await js("api('season',{story:'batch-327',title:'Mùa thay thế'}).then(r=>r.season)");
    await js("el('batchRefresh').click()");await ready("batchState.seasons.some(s=>s.id==="+secondSeason+")");
    await js("el('batchSeason').value="+secondSeason+";el('batchSeason').dispatchEvent(new Event('change'))");await ready("el('batchScriptApply').disabled");
    assert.equal(await js("el('batchScriptFiles').files.length"),2);assert.equal(await js("batchState.scripts.every(r=>!r.choice.value)"),true);
    await js("el('batchSeason').value="+target.season+";el('batchSeason').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
    await js("("+(async function(){
      const t=batchTargets(),rows=(await api('library')).filter(r=>r.story===t.story&&r.season===t.season),state=await api('source_state',{story:t.story});
      for(const row of rows){const [first,last]=row.chapters.split('–').map(Number);await api('source_select',{story:t.story,episode:row.id,expected:0,selection:{collection:el('batchCollection').value,current:state.revisions.filter(r=>r.chapter>=first&&r.chapter<=(last||first)).map(r=>r.id),history:[]}});}
      await api('production',{episode:rows[0].id,version:importedVersions[0],review:'done'});
    }).toString().replace('importedVersions',JSON.stringify(imported))+ ")()");
    await js("el('batchExportPanel').open=true;el('batchExportList').click()");await ready("batchState.exports?.length===2");
    assert.equal(await js("[...el('batchExportRows').querySelectorAll('label')].every(l=>l.textContent==='Kèm bộ nguồn đã ghim')"),true);
    assert.deepEqual(await js("[...el('batchExportRows').querySelectorAll('details')].map(d=>{const s=JSON.parse(d.querySelector('pre').textContent);return {open:d.open,episode:s.episode,revision:s.selection_revision,collection:s.selection.collection};})"),await js("batchState.exports.map(r=>({open:false,episode:r.row.id,revision:r.expected,collection:el('batchCollection').value}))"));
    await js("batchState.exports.forEach(r=>{r.check.checked=true;r.context.checked=true;});batchState.exports[0].version.value='production:'+"+imported[0]+";el('batchExportPreview').click()");await ready("!el('batchExportApply').disabled");
    await js("api('source_state',{story:'batch-327',episode:batchState.exports[0].row.id}).then(s=>api('source_select',{story:'batch-327',episode:batchState.exports[0].row.id,expected:s.selection_revision,selection:s.selection}))");
    await js("el('batchExportApply').click()");await ready("el('message').textContent.includes('Lựa chọn nguồn đã đổi')");
    assert.deepEqual(await js(snapshot),held);
    await js("el('batchExportList').click()");await ready("batchState.exports[0].expected===2");
    await js("batchState.exports.forEach(r=>{r.check.checked=true;r.context.checked=true;});batchState.exports[0].version.value='production:'+"+imported[0]+";el('batchExportPreview').click()");await ready("!el('batchExportApply').disabled");
    await js("api('edit',{episode:batchState.exports[0].row.id,parent:"+imported[0]+",texts:['Nháp mới sau preview.']})");
    const downloadDir=path.join(tmp,'batch downloads');await mkdir(downloadDir);
    await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloadDir});
    await js("el('batchExportApply').click()");await ready("el('batchExportReport').textContent.includes('Đã tải đúng gói')");
    const archive=await waitFor(async()=>{try{return await readFile(path.join(downloadDir,'studio-batch-export.zip'));}catch{return false;}});
    const sha=createHash('sha256').update(archive).digest('hex');assert.ok((await js("el('batchExportReport').textContent")).includes(sha));
    const checked=spawnSync(python,['-c',"import zipfile,json,hashlib,sys,io;z=zipfile.ZipFile(sys.argv[1]);m=json.loads(z.read('manifest.json'));assert all(hashlib.sha256(z.read(p)).hexdigest()==v['sha256'] for p,v in m['files'].items());assert all('Nháp mới' not in z.read(p).decode() for p in m['files'] if p.endswith('narration.txt'));assert len(m['items'])==2;print('ZIP integrity passed')",path.join(downloadDir,'studio-batch-export.zip')],{windowsHide:true,encoding:'utf8'});
    assert.equal(checked.status,0,checked.stderr);
    assert.deepEqual(await js(snapshot),held);
    await js("el('batchExportPanel').scrollIntoView()");await screenshot("phase7-batch-export");
    for(const width of [1366,390]){await send('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:width===390});assert.equal(await js("document.documentElement.scrollWidth<=innerWidth+1"),true,'Batch layout '+width);}
    await send('Emulation.setDeviceMetricsOverride',{width:1366,height:900,deviceScaleFactor:1,mobile:false});
    console.log('Phase 7 browser passed: bootstrap, 327 chapters / 14 bounded batches, failed request retry, duplicate resume, editable plans, explicit JSON/TXT mapping, target invalidation, stale context rejection, actual ZIP checksums and cross-workspace drafts.');
  } finally {await js("window.fetch=window.batchFetchBase");}
}
