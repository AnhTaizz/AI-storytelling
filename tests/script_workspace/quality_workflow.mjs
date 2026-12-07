import assert from 'node:assert/strict';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import path from 'node:path';

export async function qualityWorkflow({js,ready,send,choose,tmp,output}) {
  const q=JSON.stringify;
  async function click(id,condition){await js(`el(${q(id)}).click()`);await ready(condition);}
  async function fill(id,value){await js(`el(${q(id)}).value=${q(value)};el(${q(id)}).dispatchEvent(new Event('input',{bubbles:true}))`);}
  async function shot(name,element){if(!output)return;await mkdir(output,{recursive:true});await js(`showWorkspace('quality',false);el(${q(element)}).scrollIntoView({block:'start'});window.scrollBy(0,-el('selectionBar').getBoundingClientRect().bottom-24)`);const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,name+'.png'),Buffer.from(data,'base64'));}
  // All data belongs to this temporary synthetic server database, never an owner library.
  await js(`(async()=>{window.confirm=()=>true;await api('catalog',{story_id:'quality-acceptance',episodes:[{episode:1,chapters:[2,3]},{episode:2,chapters:[4,5]}]});await reloadLibrary('quality-acceptance');})()`);
  await ready("library.story==='quality-acceptance'&&library.episode");
  const episode=await js('library.episode');
  const text='😀 Đèn sáng. Minh bước qua cầu và đưa cho Lan một quyển sách mới. Minh bước qua cầu và đưa cho Lan một quyển sách mới.';
  const script={title_idea:'Đêm bên sông · kiểm thử tổng hợp',sections:[{beat_id:'B1',text},{beat_id:'B2',text:'Ngắn.'}]};
  const saved=await js(`(async()=>{const v=await api('import',{episode:library.episode,parent:null,filename:'synthetic.json',kind:'external',bytes:${q(Buffer.from(JSON.stringify(script)).toString('base64'))}});await api('production',{episode:library.episode,version:v.version,review:'done',audio:'done',notes:'Pinned before inspection'});const col=(await api('source_collection',{story:library.story,title:'Nguồn kiểm thử',language:'vi'})).collection;const req={story:library.story,collection:col,layout:'keep',files:[1,2,3,4].map(n=>({path:'chapter_'+n+'.txt',order:n,bytes:btoa('SOURCE '+n+'. A lamp stands near the river.')}))};const p=await api('source_preview',req),revs=(await api('source_apply',{...req,token:p.token})).revisions;await api('source_select',{story:library.story,episode:library.episode,expected:0,selection:{collection:col,current:revs.slice(1,3),history:revs.slice(0,1)}});const source=await api('source_read',{story:library.story,collection:col,revision:revs[1]});await api('source_link',{story:library.story,episode:library.episode,collection:col,revision:revs[1],script_version:v.version,section:'B1',passage:source.passages[0].id});const request={story:library.story,episode:library.episode,mode:'selected_references'};const hp=await api('handoff_preview',request);const h=await api('handoff_create',{...request,token:hp.token,confirm:true});await reloadLibrary();return {version:v.version,handoff:h.id};})()`);
  await js("showWorkspace('workbench');el('wbLoad').click()");await ready('wb.state?.templates.length>0');
  await js("el('wbOrigin').value='studio_prepared';el('wbTemplate').value='builtin-direct-v1';el('wbTemplate').dispatchEvent(new Event('change'));el('wbDependency').value=''");
  await fill('wbNotes','Unsent Workbench configuration');await click('wbPreview','wb.preview');
  await js("el('handoffPanel').open=true;document.querySelector('#handoffForm button').click()");await ready('handoffPreviewRequest');
  await js("{const n=document.querySelector('#sections textarea');n.value='Lời dẫn chưa lưu giữ nguyên';n.dispatchEvent(new Event('input',{bubbles:true}));el('episodeNotes').value='Ghi chú tập chưa lưu';el('episodeNotes').dispatchEvent(new Event('input',{bubbles:true}));el('description').value='Mô tả truyện chưa lưu';el('description').dispatchEvent(new Event('input',{bubbles:true}));}");
  await choose('#wbResponse','untouched-response.txt','Selected response file remains intact');
  const held="[document.querySelector('#sections textarea').value,el('episodeNotes').value,el('description').value,[...el('wbResponse').files].map(f=>f.name),wb.preview,handoffPreviewRequest,library.story,library.episode]";
  const drafts=await js(held);
  await js("showWorkspace('quality')");await click('qcLoad','qc.catalog?.versions.length===1');
  await fill('qcMinimum','100');await fill('qcMaximum','150');
  await click('qcInspect','qc.preview');assert.equal(await js('qc.preview.report.target.id'),saved.version);
  await click('qcCreate','qc.report');const first=await js('qc.report.id');
  assert.equal(await js("qc.report.payload.findings.some(f=>f.rule==='target_length'&&f.confidence==='deterministic')"),true);
  assert.equal(await js("qc.report.payload.findings.some(f=>f.rule==='repeated_sentence'&&f.confidence==='heuristic')"),true);
  await shot('phase9-inspection','qcIdentity');
  const repeat=await js("qc.report.payload.findings.find(f=>f.rule==='repeated_sentence')");
  await js(`qcSetSection(${repeat.section},${q(repeat.location)})`);
  assert.equal(await js("el('qcNarration').value.slice(el('qcNarration').selectionStart,el('qcNarration').selectionEnd)"),repeat.excerpt);
  assert.equal(await js("el('qcEvidence').textContent.includes('SOURCE 2')"),true);
  assert.deepEqual(await js(held),drafts);
  const issueSelector=`[data-qc-issue="${repeat.id}"]`;
  await js(`{const b=document.querySelector(${q(issueSelector)});b.open=true;b.querySelector('select').value='dismissed';b.querySelector('[data-qc-field="evidence"]').value='Điệp ngữ có chủ ý trong kiểm thử';b.querySelector('select').dispatchEvent(new Event('input',{bubbles:true}));const semantic=document.querySelector('[data-qc-semantic=fidelity]');semantic.open=true;semantic.querySelector('[data-qc-field="observations"]').value='Cần đọc đối chiếu nguồn';semantic.querySelector('textarea').dispatchEvent(new Event('input',{bubbles:true}));}`);
  await click('qcSaveReview','qc.report.review.revision===1');
  assert.equal(await js(`qc.report.review.issues[${q(repeat.id)}].status`),'dismissed');
  assert.equal(await js("Object.keys(qc.catalog.semantic).length"),9);
  await js("document.querySelector('[data-qc-semantic=fidelity]').open=true");
  await shot('phase9-manual-review','qcReview');
  // Refresh retains dirty values and their original optimistic revision.
  await js("{const b=document.querySelector('[data-qc-semantic=fidelity] textarea');b.value='Dirty evidence remains';b.dispatchEvent(new Event('input',{bubbles:true}));}");
  const concurrent=await js("api('quality_review',qcData({report:qc.report.id,revision:1,issues:qc.report.review.issues,semantic:{fidelity:{status:'confirmed',evidence:'Other window'}}}))");
  await click('qcLoad','qc.report.review.revision===1');
  assert.equal(await js("document.querySelector('[data-qc-semantic=fidelity] textarea').value"),'Dirty evidence remains');
  await click('qcSaveReview',"el('message').textContent.includes('cửa sổ khác')");
  assert.equal(concurrent.review.revision,2);
  await js(`window.confirm=()=>true;el('qcReports').value=${q(first)}`);await click('qcOpen','qc.report.review.revision===2');
  // Failed reads and cancelled transitions leave the previous report, editor and draft intact.
  await click('qcInspect','qc.preview');await click('qcCreate',`qc.report.id!==${q(first)}`);const second=await js('qc.report.id');
  await js("{const b=document.querySelector('[data-qc-semantic=fidelity] textarea');b.value='Unsaved manual evidence';b.dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>false;}");
  await js(`el('qcReports').value=${q(first)}`);await click('qcOpen',`el('qcReports').value===${q(second)}`);
  await js("window.confirm=()=>true;window.qcFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/quality_read')?new Response(JSON.stringify({error:'Failed quality read'}),{status:503}):qcFetch(url,o)");
  await js(`el('qcReports').value=${q(first)}`);await click('qcOpen',"el('message').textContent.includes('Failed quality read')");
  assert.equal(await js('qc.report.id'),second);
  assert.equal(await js("document.querySelector('[data-qc-semantic=fidelity] textarea').value"),'Unsaved manual evidence');
  await js("window.fetch=qcFetch");await click('qcOpen','!library.formDirty.has("qcReview")');
  const otherEpisode=await js('library.rows.find(r=>r.story===library.story&&r.id!==library.episode).id');
  await js(`window.confirm=()=>false;el('episodes').value=${otherEpisode};el('episodes').dispatchEvent(new Event('change'))`);
  await ready(`Number(el('episodes').value)===${episode}`);assert.equal(await js('qc.report.id'),second);
  await js(`window.confirm=()=>true;window.qcFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/history')?new Response(JSON.stringify({error:'Failed episode history'}),{status:503}):qcFetch(url,o);el('episodes').value=${otherEpisode};el('episodes').dispatchEvent(new Event('change'))`);
  await ready("el('message').textContent.includes('Failed episode history')");
  assert.equal(await js('library.episode'),episode);assert.equal(await js('qc.report.id'),second);assert.deepEqual(await js(held),drafts);
  await js("window.fetch=qcFetch");
  await click('qcInspect','qc.preview');
  const head=await js(`api('edit',{episode:library.episode,parent:${saved.version},texts:['A newer exact saved draft.','Another narration section.']})`);
  await click('qcCreate',"el('message').textContent.includes('head đã đổi')");
  assert.equal(await js("api('quality_catalog',qcData()).then(c=>c.reports.length)"),2);
  await click('qcLoad',"qc.report.stale.head");assert.equal(await js("el('qcStale').textContent.includes('head')"),true);
  // Reinspection explicitly selects the new immutable head; states never carry over.
  await js(`el('qcTarget').value='editorial:${head.version}'`);await click('qcInspect',`qc.preview.report.target.id===${head.version}`);await click('qcCreate',`qc.report.payload.target.id===${head.version}`);
  const current=await js('qc.report.id');assert.deepEqual(await js('qc.report.review.issues'),{});
  await js(`el('qcOtherReport').value=${q(first)}`);await click('qcCompare',"el('qcComparison').textContent.includes('Statuses are not transferred')");
  await shot('phase9-history','qcComparison');
  await click('qcCriticPreview','qc.critic');
  await js("el('qcCriticTemplate').dispatchEvent(new Event('change'))");assert.equal(await js("el('qcCriticCreate').disabled&&!qc.critic"),true);
  await click('qcCriticPreview','qc.critic');await click('qcCriticCreate','qc.criticRun');
  const critic=await js('qc.criticRun');
  assert.equal(await js('qc.preview'),null);
  // Workbench response/configuration drafts are preserved until explicit discard.
  await js("window.confirm=()=>false");await click('qcCriticOpen',"studioPage==='quality'");assert.deepEqual(await js(held),drafts);
  await js("window.confirm=()=>true");await click('qcCriticOpen',`wb.run?.id===${q(critic)}`);
  const report=await js('qc.report');
  const response={format:'STUDIO_QUALITY_CRITIQUE/v1',report_id:current,target_sha256:report.payload.target.sha256,observations:[{section:0,excerpt:report.payload.script.sections[0].text,category:'fidelity',observation:'Nhận xét ngoài chưa xác minh',evidence:'Cần kiểm tra nguồn',proposed_edit:'Cân nhắc sửa thủ công'}]};
  async function critique(value,name){await choose('#wbResponse',name,JSON.stringify(value));await click('wbOutputPreview','wb.output');const valid=await js('wb.output.report.valid');await click('wbOutputApply','!wb.output');return valid;}
  assert.equal(await critique(response,'quality-critic.json'),true);
  assert.equal(await critique({...response,report_id:'wrong-report'},'wrong-critic.json'),false);
  await js("showWorkspace('quality')");await click('qcCritiques',"el('qcCritiqueResults').textContent.includes('advisory')");
  assert.equal(await js("api('quality_critiques',qcData({report:qc.report.id})).then(r=>r.observations.length)"),2);
  assert.deepEqual(await js('qc.report.review.issues'),{});
  await shot('phase9-offline-critic','qcCriticPrompt');
  // Exact independent candidate inspection never promotes into editorial history.
  const candidate=await js(`(async()=>{const req=qcData({origin:'historical_unknown'}),p=await api('workbench_prepare_preview',req),run=await api('workbench_prepare',{...req,token:p.token,confirm:true});const input=qcData({run:run.id,committed_run:run.id,file:{filename:'candidate.txt',bytes:btoa('Independent historical narration.')}}),preview=await api('workbench_output',input);return api('workbench_output',{...input,token:preview.token,confirm:true});})()`);
  await click('qcLoad','qc.catalog.candidates.length===1');await js(`el('qcTarget').value='candidate:${candidate.id}';el('qcSavedContext').checked=false`);
  await click('qcInspect',"qc.preview.report.target.kind==='candidate'");await click('qcCreate',"qc.report.payload.target.kind==='candidate'");
  assert.equal(await js('qc.report.payload.target.sha256'),candidate.sha256);assert.equal(await js('qc.report.payload.context'),null);
  assert.equal(await js("api('history',{episode:library.episode}).then(h=>h.length)"),2);
  const directory=path.join(tmp,'quality-downloads');await mkdir(directory);await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:directory});
  await click('qcExportJson',"!document.querySelector('main').inert");await click('qcExportText',"!document.querySelector('main').inert");
  async function download(extension){for(let n=0;n<100;n++){try{return await readFile(path.join(directory,'quality-'+await js('qc.report.id')+'.'+extension),'utf8');}catch{await new Promise(r=>setTimeout(r,100));}}throw Error('QC export not downloaded');}
  assert.equal(JSON.parse(await download('json')).payload.target.id,candidate.id);assert.match(await download('txt'),/không phải phê duyệt M1\/M9/);
  // All domain state remains fixed except the deliberate saved draft above.
  assert.equal(await js("api('library').then(rows=>JSON.parse(rows.find(r=>r.id===library.episode).production).version)"),saved.version);
  assert.equal(await js("api('handoff_history',qcData()).then(h=>h[0].id)"),saved.handoff);
  assert.deepEqual(await js("[document.querySelector('#sections textarea').value,el('episodeNotes').value,el('description').value,library.episode]"),['Lời dẫn chưa lưu giữ nguyên','Ghi chú tập chưa lưu','Mô tả truyện chưa lưu',episode]);
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await shot('phase9-mobile','qcIdentity');
  assert.equal(await js('document.documentElement.scrollWidth<=window.innerWidth'),true);
  await js("el('qcLoad').focus()");await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});await ready('qc.catalog');
  await send('Emulation.setDeviceMetricsOverride',{width:1366,height:900,deviceScaleFactor:1,mobile:false});
  console.log('Phase 9 quality browser acceptance passed: exact immutable inputs, Unicode jumps, nine manual dimensions, optimistic conflicts, cancelled/failed report reads, stale previews/head history, isolated candidates, critic contract/quarantine, JSON/TXT downloads, pin/handoff integrity and unsaved narration/metadata/Workbench files/previews.');
}
