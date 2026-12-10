import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import path from 'node:path';

export async function intelligenceWorkflow({js,ready,send,choose,tmp,python,output}) {
  const q=JSON.stringify;
  const click=async(id,condition)=>{await js(`el(${q(id)}).click()`);await ready(condition);};
  const fill=async(id,value)=>js(`el(${q(id)}).value=${q(value)};el(${q(id)}).dispatchEvent(new Event('input',{bubbles:true}))`);
  async function shot(name,target){if(!output)return;await mkdir(output,{recursive:true});await js(`showWorkspace('intelligence',false);el(${q(target)}).scrollIntoView({block:'start'});window.scrollBy(0,-el('selectionBar').getBoundingClientRect().bottom-24)`);const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,name+'.png'),Buffer.from(data,'base64'));}
  const fixture=spawnSync(python,['-c',"import sys,json;sys.path.insert(0,'tests/script_workspace');from test_intelligence import brief;print(json.dumps([brief(n) for n in range(1,5)]))"],{windowsHide:true});
  assert.equal(fixture.status,0,fixture.stderr.toString());const briefs=JSON.parse(fixture.stdout);
  await js(`(async()=>{window.confirm=()=>true;await api('catalog',{story_id:'memory-acceptance',episodes:[{episode:1,chapters:[2,3]},{episode:2,chapters:[4,4]}]});await reloadLibrary('memory-acceptance');})()`);
  const saved=await js(`(async()=>{const col=(await api('source_collection',{story:library.story,title:'Nguyên tác thử nghiệm',language:'vi',edition:'Bản synthetic'})).collection;const req={story:library.story,collection:col,layout:'keep',files:[1,2,3,4].map(n=>({path:'chapter_'+n+'.txt',order:n,bytes:btoa('Chapter '+n+'\\n\\nSOURCE ONLY SECRET '+n)}))};const p=await api('source_preview',req),revs=(await api('source_apply',{...req,token:p.token})).revisions;await api('source_select',{story:library.story,episode:library.episode,expected:0,selection:{collection:col,current:revs.slice(1,3),history:revs.slice(0,1)}});const v=await api('import',{episode:library.episode,parent:null,kind:'external',filename:'script.txt',bytes:btoa('Saved narration')});await api('production',{episode:library.episode,version:v.version,review:'done'});const other=(await api('source_collection',{story:library.story,title:'Edition khác',language:'en'})).collection;await reloadLibrary();return {col,revs,other,version:v.version};})()`);
  await js("showWorkspace('intelligence')");await click('miLoad','mi.meta?.revisions.length===4');
  await js(`el('miCollection').value=${q(saved.col)};el('miCutoff').value=3`);await click('miApplyScope','mi.scope?.cutoff===3');
  const revisions=await js('mi.meta.revisions');
  const owner=await js("(async()=>{const c=await api('characters',{story:library.story});await api('character_save',{story:library.story,revision:c.revision,character:{display:'Minh đã xác nhận',aliases:['Chung'],first_chapter:1,known_through:1,confirmed:true}});return (await api('characters',{story:library.story})).characters.at(-1).id})()");
  const files=[];
  for(let n=1;n<=3;n++) {const r=revisions.find(r=>r.id===saved.revs[n-1]);const wrapper={format:'story_memory/v0',chapter_order:n,source_version:r.original_sha256,brief_fingerprint:'synthetic-setup',producer:'synthetic-only',brief:briefs[n-1]};const filename=path.join(tmp,'memory_'+n+'.json');await writeFile(filename,'\ufeff'+JSON.stringify(wrapper,null,1)+'\r\n');files.push(filename);}
  async function chooseMany(paths){const {root}=await send('DOM.getDocument');const {nodeId}=await send('DOM.querySelector',{nodeId:root.nodeId,selector:'#miFiles'});await send('DOM.setFileInputFiles',{nodeId,files:paths});await ready(`mi.files.length===${paths.length}`);}
  await js("el('miImportPanel').open=true");await chooseMany(files);await click('miSuggest',"el('miRevision0').value!==''");
  await click('miImportPreview','mi.importPreview');assert.equal(await js("mi.importPreview.items.every(i=>i.status==='verified')"),true);
  await shot('intelligence-import','miImportPanel');
  // Other workspaces retain their unsaved text, selected response and preview token.
  await js("showWorkspace('workbench');el('wbLoad').click()");await ready('wb.state?.templates.length>0');
  await fill('wbNotes','Unsent Workbench notes');await click('wbPreview','wb.preview');
  await choose('#wbResponse','memory-response.txt','Selected response, never imported');
  await js("{const n=document.querySelector('#sections textarea');n.value='Lời dẫn chưa lưu';n.dispatchEvent(new Event('input',{bubbles:true}));el('episodeNotes').value='Ghi chú tập chưa lưu';el('episodeNotes').dispatchEvent(new Event('input',{bubbles:true}));showWorkspace('intelligence');}");
  const held="[document.querySelector('#sections textarea').value,el('episodeNotes').value,el('wbNotes').value,el('wbResponse').files[0].name,wb.preview.token]";
  const before=await js(held),previewToken=await js('mi.importPreview.token');
  await fill('miOwnerNotes','Draft memory notes');
  await js(`window.confirm=()=>false;el('miCollection').value=${q(saved.other)};el('miCollection').dispatchEvent(new Event('change'))`);
  await ready(`el('miCollection').value===${q(saved.col)}`);assert.equal(await js('mi.importPreview.token'),previewToken);
  await js(`window.confirm=()=>true;window.miFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/intelligence_catalog')?new Response(JSON.stringify({error:'Failed memory scope'}),{status:503}):miFetch(url,o);el('miCollection').value=${q(saved.other)};el('miCollection').dispatchEvent(new Event('change'))`);
  await ready("el('message').textContent.includes('Failed memory scope')");assert.equal(await js('mi.scope.collection'),saved.col);assert.equal(await js('mi.importPreview.token'),previewToken);assert.equal(await js("el('miOwnerNotes').value"),'Draft memory notes');
  await js('window.fetch=miFetch');await click('miImportApply','mi.catalog?.total===3');
  await click('miSelectPage','mi.selected.size===3');await click('miViews',"el('miItems').children.length===9");
  assert.equal(await js("new Set([...el('miHistories').querySelectorAll('h3')].map(n=>n.textContent)).size>=6"),true);
  await js("el('miItems').querySelector('button').click()");await ready("el('miPassage').value.includes('SOURCE ONLY SECRET')");
  await js("[...el('miItems').querySelectorAll('button')].find(n=>n.textContent.includes('Phiếu')).click()");await ready('mi.review');
  assert.equal(await js("mi.review.data.characters.every(c=>c.identity_status==='unresolved')"),true);
  await fill('miReviewNotes','Quan sát thủ công, chưa phải sự thật');await js(`el('miReviewState').value='needs_check';el('miCallback').value='possible_foreshadowing';el('miIdentityMappings').querySelector('select').value=${q(owner)}`);await click('miSaveReview','mi.review.base.visible_revision===1');
  await fill('miReviewNotes','Unsaved annotation in this window');
  await js("(async()=>{const b=mi.review.base;await api('intelligence_review',miData({id:mi.review.id,revision:b.expected_revision,items:b.items,identities:b.identities}))})()");
  await click('miSaveReview',"el('message').textContent.includes('cửa sổ khác')");assert.equal(await js("el('miReviewNotes').value"),'Unsaved annotation in this window');assert.equal(await js('mi.review.base.expected_revision'),1);
  await js('miReadReview(mi.review.id,mi.reviewItem)');await ready('mi.review.base.expected_revision===2');
  await js("el('miChapter').value=2");await click('miViews',"el('miItems').children.length===3");assert.equal(await js("el('miItems').textContent.includes('c1.')"),false);await js("el('miChapter').value=''");await click('miViews',"el('miItems').children.length===9");
  await shot('intelligence-timeline','miTimelinePanel');
  await fill('miQueryText','Minh');await click('miSearch',"el('miSearchResults').children.length>0");assert.equal(await js("el('miSearchResults').textContent.includes('BM25')"),true);
  await js("uxOpenInspector('retrieved')");await ready("ux.active?.stage==='retrieved'");
  assert.equal(await js('ux.active.value.configuration.strategy'),'brief_bm25_v1');
  assert.equal(await js('ux.active.value.evidence.every(p=>p.binding.chapter<=mi.scope.cutoff)'),true);
  assert.equal(await js("el('uxContextBody').innerText.includes('Engine thực: BM25')"),true);
  assert.deepEqual(await js(held),before);
  await shot('intelligence-retrieval','miQuery');
  await js("el('miIncludeCurrent').checked=true;el('miOwnerReviewed').checked=true");await click('miContextPreview','mi.contextPreview');assert.deepEqual(await js(held),before);
  const token=await js('mi.contextPreview.token');await click('miLoad','mi.catalog.total===3');assert.equal(await js('mi.contextPreview.token'),token);
  await click('miContextCreate','mi.package?.id');await click('miOpenPackage','mi.package?.payload');
  await js("uxOpenInspector('evidence')");await ready("ux.active?.binding?.package===mi.package.id");
  assert.equal(await js('ux.active.binding.sha256'),await js('mi.package.sha256'));
  assert.equal(await js("JSON.stringify(mi.package.payload).includes('SOURCE ONLY SECRET 4')"),false);
  await shot('intelligence-context','miPackageStatus');
  await js("window.miDownloads=[];window.miDownload=wbDownload;wbDownload=(bytes,filename)=>miDownloads.push({bytes,filename});el('miDownloadPackage').click()");await ready('miDownloads.length===1');
  const download=await js('miDownloads[0]'),raw=Buffer.from(download.bytes,'base64');await writeFile(path.join(tmp,'memory-context.zip'),raw);
  const checked=spawnSync(python,['-c',"import json,sys,zipfile,hashlib;z=zipfile.ZipFile(sys.argv[1]);m=json.loads(z.read('manifest.json'));assert set(z.namelist())==set(m['files'])|{'manifest.json'};assert all((len(z.read(n)),hashlib.sha256(z.read(n)).hexdigest())==(e['bytes'],e['sha256']) for n,e in m['files'].items());print(len(m['files']))",path.join(tmp,'memory-context.zip')],{windowsHide:true});assert.equal(checked.status,0,checked.stderr.toString());assert.equal(Number(checked.stdout),4);
  assert.equal(createHash('sha256').update(raw).digest('hex'),await js('mi.package.sha256'));
  await click('miTaskPreview','mi.taskPreview');await click('miTaskCreate','mi.task');assert.deepEqual(await js(held),before);
  await packageTransitions({js,ready,click,held,before});
  await sourceRevisionConflict({js,ready,click,held,before});
  assert.equal(await js(`JSON.parse(library.rows.find(r=>r.id===library.episode).production).version`),saved.version);
  // A later-independent Brief and an unknown artifact stay separate; neither silently replaces selections.
  await chooseMany([files[0]]);await click('miSuggest',"el('miRevision0').value!==''");await click('miImportPreview','mi.importPreview');await click('miImportApply','!mi.importPreview');assert.equal(await js('mi.catalog.total'),3);
  const unknown={...briefs[0],chapter_summary:'Unknown source input'};await choose('#miFiles','unknown-memory.json',JSON.stringify(unknown));await ready('mi.files[0].file.name===\'unknown-memory.json\'');await click('miImportPreview','mi.importPreview');assert.equal(await js('mi.importPreview.items[0].status'),'unverified');await click('miImportApply','mi.catalog.total===4');
  assert.equal(await js("[...el('miArtifacts').querySelectorAll('input')].filter(n=>n.disabled).length"),1);
  await choose('#miFiles','invalid-memory.json','{invalid');await ready("mi.files.length===0&&el('miImportApply').disabled");assert.equal(await js('mi.importPreview'),null);
  await fill('miOwnerNotes','Keep me during failed episode navigation');const committed=await js('library.episode');
  await js("window.miFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/history')?new Response(JSON.stringify({error:'Failed memory episode'}),{status:503}):miFetch(url,o);el('episodes').value=[...el('episodes').options].find(o=>Number(o.value)!==library.episode).value;el('episodes').dispatchEvent(new Event('change'))");await ready("el('message').textContent.includes('Failed memory episode')");assert.equal(await js('library.episode'),committed);assert.equal(await js("el('miOwnerNotes').value"),'Keep me during failed episode navigation');assert.deepEqual(await js(held),before);await js('window.fetch=miFetch;wbDownload=miDownload');
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await shot('intelligence-mobile','miScopeStatus');assert.equal(await js('document.documentElement.scrollWidth<=innerWidth+1'),true);await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  console.log('Story Intelligence browser acceptance passed: import/idempotence/quarantine, scope cancellation/failure, evidence/manual notes, lexical search, immutable ZIP checksums, explicit offline task and other-workspace drafts.');
}

async function packageTransitions({js,ready,click,held,before}) {
  const q=JSON.stringify;
  const counts=()=>js("(async()=>{const c=await api('intelligence_catalog',miData()),w=await api('workbench_list',wbData());return [c.packages.length,w.items.filter(i=>i.kind==='run').length]})()");
  const identity=await js('({id:mi.package.id,sha256:mi.package.sha256,run:mi.task})');
  assert.deepEqual(await counts(),[1,1]);
  await js("el('miOwnerReviewed').checked=true;el('miOwnerReviewed').dispatchEvent(new Event('input',{bubbles:true}))");
  await click('miContextPreview','mi.contextPreview');await click('miTaskPreview','mi.taskPreview');
  await js('window.previewA=structuredClone(mi.taskPreview)');
  const state="JSON.stringify([mi.package,el('miPackages').value,el('miPackageRead').textContent,mi.taskPreview,mi.task,mi.taskPackage,el('miTaskPrompt').textContent,el('miPackageStatus').textContent])";
  const a=await js(state);
  await js('window.confirm=()=>false');await click('miContextCreate','mi.contextPreview');
  assert.equal(await js(state),a);assert.deepEqual(await counts(),[1,1]);
  await js('window.confirm=()=>true');await click('miContextCreate',`mi.package.id!==${q(identity.id)}`);
  const b=await js('({id:mi.package.id,sha256:mi.package.sha256})');
  assert.deepEqual(await js('ux.active.binding'),{package:b.id,sha256:b.sha256});
  assert.notEqual(b.sha256,identity.sha256);assert.equal(await js('mi.taskPreview'),null);assert.equal(await js('mi.task'),null);
  assert.equal(await js("el('miTaskCreate').disabled&&el('miTaskPrompt').textContent===''"),true);
  assert.equal(await js("el('miPackages').value===mi.package.id&&el('miPackageRead').dataset.sha256===mi.package.sha256&&el('miPackageRead').textContent.includes(mi.package.id)"),true);
  assert.deepEqual(await counts(),[2,1]);
  // Even a re-enabled stale control cannot write A while B is committed/displayed.
  await js("mi.taskPreview=structuredClone(previewA);el('miTaskCreate').disabled=false");
  await click('miTaskCreate',"el('message').textContent.includes('ID/SHA-256')");assert.deepEqual(await counts(),[2,1]);
  await js('mi.taskPreview=null;el("miTaskCreate").disabled=true');
  await js(`el('miPackages').value=${q(identity.id)};el('miPackages').dispatchEvent(new Event('change'))`);await ready(`mi.package.id===${q(identity.id)}`);
  await click('miTaskPreview','mi.taskPreview');const committed=await js(state);
  await js(`window.confirm=()=>false;el('miPackages').value=${q(b.id)};el('miPackages').dispatchEvent(new Event('change'))`);await ready(`el('miPackages').value===${q(identity.id)}`);
  assert.equal(await js(state),committed);
  await js(`window.confirm=()=>true;window.packageFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/intelligence_context_read')?new Response(JSON.stringify({error:'Failed package open'}),{status:503}):packageFetch(url,o);el('miPackages').value=${q(b.id)};el('miPackages').dispatchEvent(new Event('change'))`);
  await ready("el('message').textContent.includes('Failed package open')");assert.equal(await js(state),committed);assert.deepEqual(await counts(),[2,1]);
  assert.equal(await js('ux.active.binding.package'),identity.id);
  await js(`window.fetch=packageFetch;el('miPackages').value=${q(b.id)};el('miPackages').dispatchEvent(new Event('change'))`);await ready(`mi.package.id===${q(b.id)}`);
  assert.equal(await js('mi.taskPreview'),null);assert.equal(await js('mi.task'),null);
  const rejection=await js(`api('intelligence_task_create',{...previewA.request,committed_package:${q(b)},token:previewA.token,confirm:true}).then(()=>false,e=>e.message)`);
  assert.match(rejection,/ID\/SHA-256/);assert.deepEqual(await counts(),[2,1]);
  await click('miTaskPreview','mi.taskPreview');await click('miTaskCreate','mi.task');assert.deepEqual(await counts(),[2,2]);
  const runs=await js(`(async()=>{const a=await api('workbench_read',wbData({id:${q(identity.run)}})),b=await api('workbench_read',wbData({id:mi.task}));return [a.payload.memory_evidence_binding,b.payload.memory_evidence_binding]})()`);
  assert.deepEqual(runs.map(r=>({id:r.id,sha256:r.sha256})),[{id:identity.id,sha256:identity.sha256},b]);
  // Failed creation also retains B's committed content, preview and saved run reference.
  await js("el('miOwnerReviewed').checked=true;el('miOwnerReviewed').dispatchEvent(new Event('input',{bubbles:true}))");
  await click('miContextPreview','mi.contextPreview');await click('miTaskPreview','mi.taskPreview');const bState=await js(state);
  await js("window.packageFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/intelligence_context_create')?new Response(JSON.stringify({error:'Failed package create'}),{status:503}):packageFetch(url,o)");
  await click('miContextCreate',"el('message').textContent.includes('Failed package create')");assert.equal(await js(state),bState);assert.deepEqual(await counts(),[2,2]);await js('window.fetch=packageFetch');
  await js("(async()=>{const id=mi.review.id,r=await api('intelligence_views',miData({artifacts:[id]})),review=r.reviews[id],items=structuredClone(review.items);items['c1.E1']={state:'needs_check',callback:'unresolved_thread',notes:'Changed in another window'};await api('intelligence_review',miData({id,revision:review.expected_revision,identities:review.identities,items}))})()");
  await click('miContextPreview','mi.contextPreview.payload.owner_reviewed===false');
  assert.equal(await js("el('miOwnerReviewed').checked"),false);assert.deepEqual(await counts(),[2,2]);
  await js("el('miQueryText').value='Minh';el('miQueryText').dispatchEvent(new Event('input',{bubbles:true}))");assert.equal(await js("el('miOwnerReviewed').checked"),false);
  assert.deepEqual(await js(held),before);
  console.log('PR73 F2 passed: atomic A/B package transitions, cancelled/failed reads and creation, exact hashes/run counts, stale client/server rejection and unchanged Workbench/narration drafts.');
}

async function sourceRevisionConflict({js,ready,click,held,before}) {
  const original=await js("api('intelligence_context_download',miData({id:mi.package.id}))");
  const old=await js("(async()=>{const s=await api('source_state',wbData()),request={...miQueryData(),expected:s.selection_revision,include_current:true,owner_reviewed:true};return {request,...await api('intelligence_context_preview',request)}})()");
  const revisions=await js("(async()=>{const s=await api('source_state',wbData()),old=s.selection.current[0],req={story:library.story,collection:mi.scope.collection,layout:'keep',files:[{path:'chapter_2.txt',order:2,bytes:btoa('Changed chapter 2\\n\\nNew source revision.')}]};const p=await api('source_preview',req),revision=(await api('source_apply',{...req,token:p.token})).revisions[0];await api('source_select',{...wbData(),expected:s.selection_revision,selection:{...s.selection,current:[revision,...s.selection.current.slice(1)]}});return {old,revision,expected:s.selection_revision+1}})()");
  const committed=await js('({id:mi.package.id,sha256:mi.package.sha256,run:mi.task})');
  await click('miContextPreview',"el('message').textContent.includes('Xung đột chương 2')");
  assert.equal(await js(`el('errorDetails').textContent.includes('#${revisions.old}')&&el('errorDetails').textContent.includes('#${revisions.revision}')&&!el('message').textContent.includes('#${revisions.old}')`),true);
  const error=await js(`api('intelligence_context_create',{...${JSON.stringify(old.request)},expected:${revisions.expected},token:${JSON.stringify(old.token)},confirm:true}).then(()=>false,e=>e.message)`);
  assert.match(error,/Xung đột chương 2/);
  assert.equal(await js("(async()=>{const c=await api('intelligence_catalog',miData()),w=await api('workbench_list',wbData());return c.packages.length===2&&w.items.filter(i=>i.kind==='run').length===2})()"),true);
  assert.deepEqual(await js('({id:mi.package.id,sha256:mi.package.sha256,run:mi.task})'),committed);
  assert.deepEqual(await js("api('intelligence_context_download',miData({id:mi.package.id}))"),original);
  assert.equal(await js("api('intelligence_search',miQueryData()).then(r=>r.results.length>0)"),true);
  assert.deepEqual(await js(held),before);
  console.log('PR73 F1 browser passed: conflicting revisions are shown with chapter/IDs; package/run counts remain exact, standalone inspection and historical bytes survive.');
}
