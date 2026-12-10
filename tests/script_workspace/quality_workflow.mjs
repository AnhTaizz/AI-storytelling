import assert from 'node:assert/strict';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';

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

export async function qualityReviewWorkflow({js,ready,send,tmp,python}) {
  const q=JSON.stringify;
  async function click(id,condition){await js(`el(${q(id)}).click()`);await ready(condition);}
  await js(`(async()=>{window.confirm=()=>true;await api('catalog',{story_id:'quality-review',episodes:[{episode:1,chapters:[2,3]}]});await reloadLibrary('quality-review');const v=await api('import',{episode:library.episode,parent:null,filename:'review.txt',kind:'external',bytes:btoa('Original exact narration.')});window.reviewOlder=v.version;const h=await api('edit',{episode:library.episode,parent:v.version,texts:['Latest exact narration for review.']});window.reviewHead=h.version;await reloadLibrary();const col=(await api('source_collection',{story:library.story,title:'Review source',language:'vi'})).collection;const req={story:library.story,collection:col,layout:'keep',files:[2,3].map(n=>({path:'chapter_'+n+'.txt',order:n,bytes:btoa('Original source '+n)}))};const p=await api('source_preview',req),ids=(await api('source_apply',{...req,token:p.token})).revisions;await api('source_select',qcData({expected:0,selection:{collection:col,current:ids,history:[]}}));const source=await api('source_read',{story:library.story,collection:col,revision:ids[0]});window.reviewLink=qcData({collection:col,revision:ids[0],passage:source.passages[0].id,section:'B1'});})()`);
  await js("showWorkspace('quality');el('qcMinimum').value=el('qcMaximum').value='';el('qcSavedContext').checked=true");
  await click('qcLoad','qc.catalog.versions.length===2');
  // Autoload can have observed the first imported version before the edit above.
  // Select the exact head under review rather than relying on catalog defaults.
  await js("el('qcTarget').value='editorial:'+reviewHead;el('qcTarget').dispatchEvent(new Event('input',{bubbles:true}))");
  await click('qcInspect','qc.preview');await click('qcCreate','qc.report');
  assert.equal(await js('qc.report.payload.target.id'),await js('reviewHead'));
  const first=await js('qc.report.id'),payload=await js('JSON.stringify(qc.report.payload)'),hash=await js('qc.report.sha256');
  const selection=await js('api("source_state",qcData()).then(r=>r.selection_revision)');
  assert.equal(await js('qc.report.payload.metrics.linked_sections'),0);
  await js("api('source_link',{...reviewLink,script_version:reviewOlder,notes:'Unrelated older version'})");
  await click('qcLoad',"!qc.report.stale.source_links_fingerprint");
  await click('qcCriticPreview','qc.critic');
  await js("api('source_link',{...reviewLink,script_version:reviewHead,notes:'Added exact-version link'})");
  await click('qcCriticCreate',"el('message').textContent.includes('Báo cáo đã cũ')");
  await js("{const n=document.querySelector('#sections textarea');n.value='Draft preserved during link refresh';n.dispatchEvent(new Event('input',{bubbles:true}));el('episodeNotes').value='Metadata preserved';el('episodeNotes').dispatchEvent(new Event('input',{bubbles:true}));}");
  await click('qcLoad',"qc.report.stale.source_links_fingerprint");
  assert.equal(await js("el('qcStale').textContent.includes('Liên kết nguồn của đúng version đã đổi')"),true);
  assert.equal(await js('JSON.stringify(qc.report.payload)'),payload);assert.equal(await js('qc.report.sha256'),hash);
  assert.equal(await js('qc.report.payload.metrics.linked_sections'),0);
  assert.equal(await js('Object.entries(qc.report.stale).filter(([k,v])=>v&&k!=="source_links_fingerprint").length'),0);
  await click('qcInspect','qc.preview');await click('qcCreate',`qc.report.id!==${q(first)}`);
  assert.equal(await js('qc.report.payload.metrics.linked_sections'),1);
  const second=await js('qc.report.id');
  await js("api('source_link',{...reviewLink,script_version:reviewHead,notes:'Updated notes without selection revision'})");
  await click('qcLoad',"qc.report.stale.source_links_fingerprint");
  assert.equal(await js('api("source_state",qcData()).then(r=>r.selection_revision)'),selection);
  assert.equal(await js("qc.report.payload.references.links[0].notes"),'Added exact-version link');
  await click('qcCriticPreview',"el('message').textContent.includes('Báo cáo đã cũ')");
  await click('qcInspect','qc.preview');await click('qcCreate',`qc.report.id!==${q(second)}`);
  assert.equal(await js("qc.report.payload.references.links[0].notes"),'Updated notes without selection revision');
  assert.equal(await js('qcFreshness({stale:{source_links_fingerprint:true},payload:{observed:{}}}).includes("báo cáo cũ")'),true);
  assert.deepEqual(await js("[document.querySelector('#sections textarea').value,el('episodeNotes').value]"),['Draft preserved during link refresh','Metadata preserved']);
  // Real export from the exact critic run shown in Workbench, with independent ZIP checks.
  await click('qcCriticPreview','qc.critic');await click('qcCriticCreate','qc.criticRun');
  const run=await js('qc.criticRun');await click('qcCriticOpen',`wb.run.id===${q(run)}`);
  const directory=path.join(tmp,'quality-review-packages');await mkdir(directory);
  await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:directory});
  await click('wbPackage',"el('wbPackageStatus').textContent.includes('Đã tải gói')&&el('wbPackageStatusTechnical').textContent.includes(wb.run.id)");
  async function downloaded(id){for(let i=0;i<100;i++){try{return await readFile(path.join(directory,'workbench-'+id+'.zip'));}catch{await new Promise(r=>setTimeout(r,100));}}throw Error('Critic ZIP download timed out');}
  function verify(raw,id,nearLimit=false){const filename=path.join(directory,'workbench-'+id+'.zip');const result=spawnSync(python,['-c',[
    'import sys,zipfile,json,hashlib',
    'z=zipfile.ZipFile(sys.argv[1]);m=json.loads(z.read("manifest.json"));s=json.loads(z.read("input.json"))',
    'assert set(z.namelist())=={"input.json","prompt.txt","manifest.json"}',
    'assert m["run"]==sys.argv[2] and s["strategy"]=="quality_critic"',
    'assert hashlib.sha256(z.read("input.json")).hexdigest()==m["input_sha256"]',
    'assert all(hashlib.sha256(z.read(n)).hexdigest()==r["sha256"] and len(z.read(n))==r["bytes"] for n,r in m["files"].items())',
    'assert z.read("prompt.txt")==s["prompt"].encode() and s["quality_binding"]["script"]["sections"]',
    'total=sum(len(z.read(n)) for n in z.namelist());assert total<=8*1024*1024',
    'assert sys.argv[3]!="near" or total>8*1024*1024*.98'
  ].join('\n'),filename,id,nearLimit?'near':'small'],{windowsHide:true,encoding:'utf8'});assert.equal(result.status,0,result.stderr);assert.ok(raw.length>0);}
  const raw=await downloaded(run);verify(raw,run);
  assert.equal(createHash('sha256').update(raw).digest('hex'),await js('api("workbench_export",wbData({id:wb.run.id})).then(r=>r.sha256)'));
  // Complete 8 MiB inventory boundary through the browser API and actual download.
  for(const [extent,valid] of [[1380000,true],[1420000,false]]){
    const result=await js(`(async()=>{const col=(await api('source_collection',{story:library.story,title:'Boundary '+${extent},language:'vi'})).collection;const request={story:library.story,collection:col,layout:'keep',files:[2,3].map(n=>({path:'chapter_'+n+'.txt',order:n,bytes:btoa(String(n)+'A'.repeat(${extent}))}))};const p=await api('source_preview',request),ids=(await api('source_apply',{...request,token:p.token})).revisions,state=await api('source_state',qcData());const selected=await api('source_select',qcData({expected:state.selection_revision,selection:{collection:col,current:ids,history:[]}}));const inspection=qcData({target:{kind:'editorial',id:reviewHead},expected:selected.revision,use_saved_context:true,config:{}}),preview=await api('quality_preview',inspection),report=await api('quality_create',{...inspection,token:preview.token,confirm:true});const req=qcData({report:report.id,template:'builtin-review-v1'}),before=(await api('workbench_list',qcData())).items.length;try{const p=await api('quality_critic_preview',req),r=await api('quality_critic_create',{...req,token:p.token,confirm:true}),e=await api('workbench_export',qcData({id:r.id}));wbDownload(e.bytes,e.filename);return {ok:true,id:r.id,sha256:e.sha256};}catch(error){return {ok:false,error:error.message,before,after:(await api('workbench_list',qcData())).items.length};}})()`);
    assert.equal(result.ok,valid);
    if(valid){const raw=await downloaded(result.id);verify(raw,result.id,true);assert.equal(createHash('sha256').update(raw).digest('hex'),result.sha256);}
    else{assert.match(result.error,/Giảm nguồn/);assert.equal(result.after,result.before);}
  }
  console.log('PR72 F1–F2 browser regressions passed: exact-version links/notes, unrelated version isolation, immutable evidence, explicit stale critic rejection, unchanged head/selection, preserved drafts, near-limit real ZIP/checksums and oversized pre-persistence rejection.');
}
