import assert from "node:assert/strict";
import {mkdir,writeFile,readFile} from "node:fs/promises";
import path from "node:path";
import {createHash} from "node:crypto";

export async function batchReviewWorkflow({js,ready,send,tmp,screenshot}) {
  async function upload(selector,files){
    await js("document.querySelector("+JSON.stringify(selector)+").value=''");
    const {root}=await send('DOM.getDocument');const {nodeId}=await send('DOM.querySelector',{nodeId:root.nodeId,selector});
    await send('DOM.setFileInputFiles',{nodeId,files});
    if(selector==='#batchChapterFolder')await ready("batchState.chapters.length===327 && batchState.chapters.every(r=>r.file.webkitRelativePath.startsWith("+JSON.stringify(path.basename(files[0])+'/')+"))");
    else await ready("document.querySelector("+JSON.stringify(selector)+").files.length==="+files.length);
  }
  const heldExpression="[library.story,library.season,library.episode,...[...el('sections').querySelectorAll('textarea')].map(n=>n.value),el('description').value,el('episodeNotes').value,el('productionNotes').value,[...el('file').files].map(f=>f.name),handoffPreviewRequest?.token]";
  const held=await js(heldExpression),target=await js("batchTargets()");
  await js("showWorkspace('library');el('batchPanel').open=true;el('batchChapterPanel').open=true");
  const dir=path.join(tmp,'review chapters');await mkdir(dir);
  const paths=[];
  for(let n=1;n<=327;n++){const f=path.join(dir,`chapter_${String(n).padStart(3,'0')}.txt`);await writeFile(f,`第${n}章\r\n\r\nNguồn kiểm tra ${n}. 😀\r\n`);paths.push(f);}
  await writeFile(paths[1],"第2章\r\n一。\r\n二。\r\n三。\r\n四。\r\n五。\r\n");
  await writeFile(paths[25],`第1章\r\n\r\nNguồn kiểm tra 1. 😀\r\n`);
  async function collection(title){const id=await js("api('source_collection',{story:"+JSON.stringify(target.story)+",title:"+JSON.stringify(title)+",language:'ja',notes:'Reviewed metadata'}).then(r=>r.collection)");await js("loadBatchTargets({...batchTargets(),collection:"+JSON.stringify(id)+"})");return id;}
  const duplicateCollection=await collection('Cross-batch duplicates');
  await upload('#batchChapterFiles',paths.slice(0,26));await ready("batchState.chapters.length===26");
  await js("el('batchChapterPreview').click()");await ready("batchState.chunks.length===2");
  assert.deepEqual(await js("batchState.chunks[0].report.documents[0].duplicate_chapters"),[26]);
  assert.equal(await js("batchState.chapters[25].status.textContent.includes('Cảnh báo')"),true);
  assert.equal(await js("batchState.chapters[1].status.textContent.includes('Bố cục')"),true);
  await js("api('source_collection',{story:"+JSON.stringify(target.story)+",collection:"+JSON.stringify(duplicateCollection)+",title:'Cross-batch duplicates',language:'ja',notes:'Changed after preview'})");
  await js("el('batchChapterApply').click()");await ready("el('message').textContent.includes('Thông tin bộ nguồn đã đổi')");
  assert.equal(await js("api('source_state',{story:"+JSON.stringify(target.story)+"}).then(s=>s.revisions.filter(r=>r.collection==="+JSON.stringify(duplicateCollection)+").length)"),0);
  // Re-preview the changed metadata explicitly, then lose a successful HTTP reply.
  await js("el('batchChapterPreview').click()");await ready("batchState.chunks.length===2");
  await js("window.batchReviewFetch=window.fetch;window.batchLoseReply=true;window.fetch=async(url,init)=>{const result=await batchReviewFetch(url,init);if(String(url)==='/api/batch_sources_apply' && batchLoseReply && result.ok){batchLoseReply=false;await result.json();return Response.json({error:'Đã mất phản hồi sau commit'},{status:503});}return result;};el('batchChapterApply').click()");
  try {
    await ready("el('message').textContent==='Đã mất phản hồi sau commit'");assert.equal(await js("batchState.next"),0);
    assert.equal(await js("api('source_state',{story:"+JSON.stringify(target.story)+"}).then(s=>s.revisions.filter(r=>r.collection==="+JSON.stringify(duplicateCollection)+").length)"),25);
    await js("el('batchChapterApply').click()");await ready("batchState.next===1");
    await js("el('batchChapterApply').click()");await ready("batchState.next===2");
    assert.equal(await js("api('source_state',{story:"+JSON.stringify(target.story)+"}).then(s=>s.revisions.filter(r=>r.collection==="+JSON.stringify(duplicateCollection)+").length)"),26);
  } finally {await js("window.fetch=window.batchReviewFetch");}
  const manifestCollection=await collection('Manifest 327');
  await upload('#batchChapterFolder',[dir]);await ready("batchState.chapters.length===327");
  assert.equal(await js("batchState.chapters.every(r=>r.file.webkitRelativePath.includes('/'))"),true);
  await js("el('batchPathPrefix').value=batchState.chapters[0].file.webkitRelativePath.split('/')[0]+'/'");
  await js("batchState.chapters[326].order.value=20001;el('batchChapterPreview').click()");await ready("el('message').textContent.includes('Khoảng chương toàn bộ')");
  assert.equal(await js("batchState.chunks.length"),0);
  const document={contract_version:'LIGHT_NOVEL_INGESTION/v0',story_id:target.story,stream_id:'review-manifest-stream',source_language:'ja',documents:[]};
  for(let n=1;n<=327;n++){const raw=await readFile(paths[n-1]);document.documents.push({path:path.basename(paths[n-1]),order:n,document_id:'review-canonical-'+n,expected_sha256:createHash('sha256').update(raw).digest('hex')});}
  const manifestPath=path.join(tmp,'327 manifest.json');await writeFile(manifestPath,JSON.stringify(document,null,1)+'\r\n');
  const wrongDir=path.join(tmp,'incorrect manifest source');await mkdir(wrongDir);
  for(let n=0;n<327;n++)await writeFile(path.join(wrongDir,path.basename(paths[n])),n===326 ? 'Wrong final chapter' : await readFile(paths[n]));
  await upload('#batchChapterFolder',[wrongDir]);await js("el('batchPathPrefix').value=batchState.chapters[0].file.webkitRelativePath.split('/')[0]+'/'");await upload('#batchChapterManifest',[manifestPath]);
  await js("el('batchChapterPreview').click()");await ready("el('message').textContent.includes('SHA256')");
  assert.equal(await js("api('source_state',{story:"+JSON.stringify(target.story)+"}).then(s=>s.revisions.filter(r=>r.collection==="+JSON.stringify(manifestCollection)+").length)"),0);
  const correctDir=path.join(tmp,'correct manifest source');await mkdir(correctDir);
  for(let n=0;n<327;n++)await writeFile(path.join(correctDir,path.basename(paths[n])),await readFile(paths[n]));
  await upload('#batchChapterFolder',[correctDir]);await js("el('batchPathPrefix').value=batchState.chapters[0].file.webkitRelativePath.split('/')[0]+'/'");
  await js("el('batchChapterPreview').click()");await ready("batchState.chunks.length===14");
  assert.equal(await js("batchState.chunks[0].report.documents[0].document_id"),'review-canonical-1');
  const manifestHash=createHash('sha256').update(await readFile(manifestPath)).digest('hex');
  assert.equal(await js("el('batchChapterStatus').textContent.includes('review-manifest-stream') && !el('batchChapterStatus').textContent.includes("+JSON.stringify(manifestHash)+") && JSON.parse(el('batchSourcePlanReport').textContent).manifest_sha256==="+JSON.stringify(manifestHash)),true);
  for(let n=1;n<=14;n++){await js("el('batchChapterApply').click()");await ready("batchState.next==="+n);}
  assert.equal(await js("api('source_state',{story:"+JSON.stringify(target.story)+"}).then(s=>s.revisions.filter(r=>r.collection==="+JSON.stringify(manifestCollection)+").length)"),327);
  await js("el('batchChapterPreview').click()");await ready("batchState.chunks.length===14 && batchState.next===0");
  assert.equal(await js("batchState.chunks.every(c=>c.report.documents.every(d=>d.status==='identical'))"),true);
  await js("el('batchSourcePlanReport').scrollIntoView({block:'center'})");await screenshot('phase7-manifest-review');
  // Empty scope changes while the cached mapping/parent stay identical.
  const episode=await js("api('catalog',{story_id:"+JSON.stringify(target.story)+",season:"+target.season+",episodes:[{episode:55}]}).then(()=>api('library')).then(rows=>rows.find(r=>r.story==="+JSON.stringify(target.story)+"&&r.season==="+target.season+"&&r.number===55).id)");
  const candidate=path.join(tmp,'Independent candidate.txt');await writeFile(candidate,'Candidate riêng 😀.');
  await js("el('batchScriptPanel').open=true;el('batchSequential').checked=false");await upload('#batchScriptFiles',[candidate]);await ready("batchState.scripts.length===1");
  await js("batchState.scripts[0].choice.value="+episode+";el('batchScriptPreview').click()");await ready("!el('batchScriptApply').disabled");
  assert.equal(await js("batchState.previews.script.report[0].chapters"),'');
  await js("api('episode',{episode:"+episode+",chapters:'10-11',ordering:55})");
  await js("el('batchScriptApply').click()");await ready("el('message').textContent.includes('đã đổi')");
  assert.equal(await js("api('history',{episode:"+episode+"}).then(r=>r.length)"),0);
  await js("el('batchScriptPreview').click()");await ready("!el('batchScriptApply').disabled");
  assert.equal(await js("batchState.scripts[0].choice.selectedOptions[0].text.includes('10–11')"),true);
  await js("el('batchScriptApply').click()");await ready("el('batchScriptApply').disabled");
  const first=await js("JSON.parse(el('batchScriptReport').textContent).versions[0]");
  await js("api('production',{episode:"+episode+",version:"+first+",review:'done'})");
  const second=path.join(tmp,'Second independent candidate.txt');await writeFile(second,'Candidate thứ hai.');await upload('#batchScriptFiles',[second]);await ready("batchState.scripts.length===1");
  await js("batchState.scripts[0].choice.value="+episode+";el('batchScriptPreview').click()");await ready("el('message').textContent.includes('biên tập nối tiếp')");
  assert.equal(await js("api('history',{episode:"+episode+"}).then(r=>r.length)"),1);
  const alternative=await js("api('season',{story:"+JSON.stringify(target.story)+",title:'Independent experiment group'}).then(r=>r.season)");
  const alternativeEpisode=await js("api('catalog',{story_id:"+JSON.stringify(target.story)+",season:"+alternative+",episodes:[{episode:55,chapters:[10,11]}]}).then(()=>api('library')).then(rows=>rows.find(r=>r.season==="+alternative+"&&r.number===55).id)");
  await js("loadBatchTargets({story:"+JSON.stringify(target.story)+",season:"+alternative+",collection:"+JSON.stringify(manifestCollection)+"})");
  await js("batchState.scripts[0].choice.value="+alternativeEpisode+";el('batchScriptPreview').click()");await ready("!el('batchScriptApply').disabled");
  await js("el('batchScriptApply').click()");await ready("el('batchScriptApply').disabled");
  assert.equal(await js("api('history',{episode:"+alternativeEpisode+"}).then(r=>r[0].parent)"),null);
  assert.equal(await js("api('history',{episode:"+episode+"}).then(r=>r.length)"),1);
  await js("loadBatchTargets({story:"+JSON.stringify(target.story)+",season:"+target.season+",collection:"+JSON.stringify(manifestCollection)+"})");
  await js("batchState.scripts[0].choice.value="+episode);
  await js("el('batchSequential').checked=true;el('batchScriptPreview').click()");await ready("!el('batchScriptApply').disabled");
  await js("el('batchScriptApply').click()");await ready("el('batchScriptApply').disabled");
  assert.equal(await js("api('history',{episode:"+episode+"}).then(r=>r[0].parent)"),first);
  assert.equal(await js("api('library').then(rows=>JSON.parse(rows.find(r=>r.id==="+episode+").production).version)"),first);
  // Missing/overlapping ranges require explicit intentional-overlap review.
  await js("el('batchPlanPanel').open=true;el('batchAllowOverlap').checked=false;el('batchPlanText').value="+JSON.stringify('3 | 7 | Gap\n4 | 2–3 | Intentional overlap')+";el('batchPlanPreview').click()");await ready("!el('batchPlanApply').disabled");
  assert.equal(await js("el('batchPlanReport').textContent.includes('Chương thiếu: 6') && batchState.previews.plan.ranges.overlaps.length>0"),true);
  await js("el('batchPlanReport').scrollIntoView({block:'center'})");await screenshot('phase7-scope-review');
  await js("el('batchPlanApply').click()");await ready("el('message').textContent.includes('chồng lặp')");
  await js("el('batchAllowOverlap').checked=true;el('batchPlanPreview').click()");await ready("!el('batchPlanApply').disabled");
  await js("el('batchPlanApply').click()");await ready("el('batchPlanApply').disabled");
  assert.equal(await js("api('library').then(rows=>rows.find(r=>r.story==="+JSON.stringify(target.story)+"&&r.season==="+target.season+"&&r.number===1).chapters)"),'1–3');
  assert.deepEqual(await js(heldExpression),held);
  console.log('PR70 F1–F4 browser passed: scope-bound zero-write rejection, explicit editorial intent, metadata staleness, cross-batch duplicates, lost-response recovery, global extent, complete 327 manifest validation/resume, missing and intentional overlaps; drafts/files/pins retained.');
}
