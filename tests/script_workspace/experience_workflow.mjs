import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';

export async function experienceWorkflow({js,ready,send,choose,output}) {
  const q=JSON.stringify,nfd='Tiếng Việt: người kể ở bến, những chuyện cũ. Ắ ễ ộ ữ ờ 😀'.normalize('NFD');
  async function click(selector){
    await ready('true');
    const r=await js(`(()=>{const e=document.querySelector(${q(selector)});e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height,hit:hit&&(hit===e||e.contains(hit))};})()`);
    assert.ok(r.w&&r.h&&r.hit,'Visible, reachable UX control '+selector);
    for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{type,x:r.x,y:r.y,button:'left',clickCount:1});
  }
  async function fill(id,value,event='input'){await js(`el(${q(id)}).value=${q(value)};el(${q(id)}).dispatchEvent(new Event(${q(event)},{bubbles:true}))`);await ready('true');}
  async function shot(name){if(!output)return;await mkdir(output,{recursive:true});const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,name+'.png'),Buffer.from(data,'base64'));}
  const seeded=await js(`(async()=>{
    window.confirm=()=>true;
    const encoded=s=>btoa(String.fromCharCode(...new TextEncoder().encode(s)));
    await api('catalog',{story_id:'ux-unicode',episodes:[{episode:1,chapters:[2,2]}]});await reloadLibrary('ux-unicode');
    await api('story',{id:library.story,title:'Bến sông · truyện tổng hợp',language:'vi',source_type:'manual',description:'Dữ liệu tổng hợp kiểm thử giao diện'});
    const collection=(await api('source_collection',{story:library.story,title:'Nguồn tiếng Việt tổng hợp',language:'vi'})).collection;
    const request={story:library.story,collection,layout:'keep',files:[1,2,3].map(n=>({order:n,path:'chapter_'+n+'.txt',bytes:encoded(${q(nfd)}+' keyword '+n)}))};
    const preview=await api('source_preview',request),revs=(await api('source_apply',{...request,token:preview.token})).revisions;
    await api('source_select',{story:library.story,episode:library.episode,expected:0,selection:{collection,current:[revs[1]],history:[revs[0]]}});
    const imported=await api('import',{episode:library.episode,parent:null,kind:'external',filename:'NFD.txt',bytes:encoded(${q(nfd)})});
    await api('production',{episode:library.episode,version:imported.version,review:'todo'});
    await reloadLibrary();await showWorkspace('script');return {episode:library.episode,collection,revs,version:imported.version};
  })()`);
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  assert.equal(await js("studioPage"),'script');
  assert.equal(await js("document.querySelector('#sections textarea').value"),nfd);
  assert.equal(await js("fetch(el('txt').href).then(r=>r.text())"),nfd+'\n');
  assert.equal(await js("fetch(el('json').href).then(r=>r.json()).then(r=>r.sections[0].text)"),nfd);
  await shot('ux-manuscript-synthetic-1440');
  await click('#uxInspectButton');await ready("ux.active?.stage==='selected'");
  assert.deepEqual(await js('ux.active.context.manifest.documents.map(d=>d.chapter)'),[2,1]);
  assert.equal(await js("ux.active.context.files['current.txt'].includes("+q(nfd)+")"),true);
  assert.equal(await js("el('uxContextBody').innerText.includes('keyword 3')"),false);
  assert.equal(await js("el('uxContextBody').querySelectorAll('details[open] pre').length"),0);
  const sizes=await js("uxSize(ux.active.context.files['current.txt'])");assert.ok(sizes.bytes>sizes.characters);
  await js("el('uxInspectorQuery').querySelector('input').value='keyword'");await click('#uxInspectorQuery button');
  await ready("el('uxEvidenceBody').querySelectorAll('.evidence-card').length===2");
  await shot('ux-context-synthetic-1440');
  await click('#uxInspectorClose');assert.equal(await js("document.activeElement.id"),'uxInspectButton');
  await click('[data-workspace="sources"]');await ready('sourceRead!==null');
  await js("el('sourceImport').closest('details').open=true");
  await choose('#sourceFiles','chapter_004.txt','Future local import preview only.');await fill('sourceNotes','Metadata chưa lưu');
  await click('#sourceImport button');await ready('sourcePreviewRequest!==null');await click('[data-workspace="script"]');
  await js(`const box=document.querySelector('#sections textarea');box.value=${q(nfd+' chưa lưu')};box.dispatchEvent(new Event('input',{bubbles:true}));`);
  await click('[data-workspace="workbench"]');await ready('wb.state!==null');
  await fill('wbTemplate','builtin-direct-v1','change');await click('#uxStepButton-prepare');await click('#wbPreview');await ready('wb.preview!==null');
  await click('#uxInspectButton');await ready("ux.active?.stage==='preview'");
  assert.equal(await js('ux.active.binding.run'),null);
  await click('#wbPrepare');await ready("ux.active?.stage==='prepared'&&wb.run!==null");
  assert.equal(await js('ux.active.binding.run'),await js('wb.run.id'));
  assert.equal(await js('ux.active.binding.input_sha256'),await js('wb.run.sha256'));
  await choose('#wbResponse','NFD-response.txt',nfd);await click('#wbOutputPreview');await ready('wb.output!==null');
  const heldExpr="[library.story,library.episode,document.querySelector('#sections textarea').value,el('sourceNotes').value,el('sourceFiles').files[0]?.name,sourcePreviewRequest.token,el('wbResponse').files[0]?.name,wb.output.token,wb.run.id,wb.run.review.revision]";
  const held=await js(heldExpr);
  for(const name of ['library','sources','characters','script','quality','production','settings','workbench']){
    await click('[data-workspace="'+name+'"]');await ready('studioPage==='+q(name));assert.deepEqual(await js(heldExpr),held,'No reconstruction on '+name);
  }
  await js("el('uxContextMode').value='selected';el('uxContextMode').dispatchEvent(new Event('change'))");await ready("ux.active.mode==='selected'");
  const oldView=await js("[ux.active.context.manifest.selection_revision,el('uxContextBody').textContent]");
  await js("window.uxFetch=window.fetch;window.fetch=(url,o)=>String(url)==='/api/studio_context'?Promise.resolve(new Response(JSON.stringify({error:'Không đọc được nguồn thử nghiệm'}),{status:503})):uxFetch(url,o)");
  await click('#uxContextRefresh');await ready("el('uxContextStatus').dataset.state==='error'");
  assert.deepEqual(await js("[ux.active.context.manifest.selection_revision,el('uxContextBody').textContent]"),oldView);assert.deepEqual(await js(heldExpr),held);
  await js('window.fetch=uxFetch');
  await js("api('source_select',{story:library.story,episode:library.episode,expected:1,selection:sourceState.selection})");
  await click('#uxContextRefresh');await ready("el('uxContextStatus').dataset.state==='error'");
  assert.deepEqual(await js("[ux.active.context.manifest.selection_revision,el('uxContextBody').textContent]"),oldView);assert.deepEqual(await js(heldExpr),held);
  assert.equal(await js("api('history',{episode:library.episode}).then(r=>r.length)"),1);
  assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),seeded.version);
  await click('[data-workspace="script"]');await click('#focusMode');
  assert.equal(await js("document.body.classList.contains('focus-mode')"),true);
  for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  assert.equal(await js("document.body.classList.contains('focus-mode')"),false);assert.equal(await js("el('uxInspector').hidden"),false);
  for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  assert.equal(await js("el('uxInspector').hidden"),true);assert.equal(await js('document.activeElement.id'),'uxInspectButton');
  const typography=await js(`(()=>{const e=document.querySelector('#sections textarea'),s=getComputedStyle(e),c=document.createElement('canvas'),ctx=c.getContext('2d');ctx.font=s.font;const samples=[${q(nfd)},${q(nfd.normalize('NFC'))}].map(t=>{const m=ctx.measureText(t);return [m.width,m.actualBoundingBoxAscent,m.actualBoundingBoxDescent];});return {font:s.font,lineHeight:parseFloat(s.lineHeight),samples};})()`);
  assert.deepEqual(typography.samples[0],typography.samples[1]);assert.ok(typography.lineHeight>typography.samples[0][1]+typography.samples[0][2]+4);assert.match(typography.font,/Arial/);
  for(const [width,height] of [[390,844],[768,1024],[1440,1000],[1920,1080]]){
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<500});
    await click('#uxInspectButton');await ready("!el('uxInspector').hidden");
    assert.equal(await js('document.documentElement.scrollWidth<=innerWidth+1'),true,'Inspector reflows at '+width);
    await shot('ux-writing-'+width);await click('#uxInspectorClose');
  }
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await js("document.querySelector('[data-workspace=library]').focus()");
  for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  assert.equal(await js("document.activeElement.dataset.workspace==='sources'&&getComputedStyle(document.activeElement).outlineStyle!=='none'"),true);
  const contrast=await js(`(()=>{const lum=c=>{const a=c.match(/[0-9.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*a[0]+.7152*a[1]+.0722*a[2]};const s=getComputedStyle(el('workspaceTitle')),bg=getComputedStyle(document.documentElement).backgroundColor,a=lum(s.color),b=lum(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);})()`);
  assert.ok(contrast>=4.5,'Normal text contrast');
  assert.deepEqual(await js(heldExpr),held);
  console.log('UX acceptance passed: exact selected/prepared context, atomic failed reads, stale expected revision, UTF-8 NFD exports, source/response files and tokens, pin isolation, keyboard/focus and 390/768/1440/1920 reflow.');
}

export async function identityWorkflow({js,ready,send,python,output}) {
  const q=JSON.stringify;
  const factory=spawnSync(python,['-c',"import sys,json;sys.path.insert(0,'tests/script_workspace');from test_intelligence import brief;print(json.dumps([brief(1),brief(2)]))"],{windowsHide:true});
  assert.equal(factory.status,0,factory.stderr.toString());
  const brief=JSON.parse(factory.stdout);
  const fixture=await js(`(async()=>{
    window.confirm=()=>true;
    const enc=s=>btoa(String.fromCharCode(...new TextEncoder().encode(s)));
    await api('catalog',{story_id:'identity-review',episodes:[{episode:1,chapters:[2,2],title:'Chiếc ô'}]});
    await api('story',{id:'identity-review',title:'Bến mưa · kiểm thử nhãn',language:'vi'});await reloadLibrary('identity-review');
    const scope={story:library.story,episode:library.episode};
    const base=await api('import',{episode:library.episode,parent:null,filename:'ban-goc.txt',kind:'external',bytes:enc('Bản gốc được giữ nguyên.')});
    await api('production',{episode:library.episode,version:base.version,review:'todo'});
    const collection=(await api('source_collection',{story:library.story,title:'Nguyên tác · bản kiểm thử',language:'vi'})).collection;
    const request={story:library.story,collection,layout:'keep',files:[1,2].map(n=>({path:'chapter_'+n+'.txt',order:n,bytes:enc('Chapter '+n+String.fromCharCode(10,10)+'SOURCE ONLY SECRET '+n)}))};
    let p=await api('source_preview',request);const originals=(await api('source_apply',{...request,token:p.token})).revisions;
    const updated={...request,files:[{...request.files[1],bytes:enc('Chapter 2 revised'+String.fromCharCode(10,10)+'SOURCE ONLY SECRET 2')}]};
    p=await api('source_preview',updated);const latest=(await api('source_apply',{...updated,token:p.token})).revisions[0];
    await api('source_select',{...scope,expected:0,selection:{collection,current:[latest],history:[originals[0]]}});
    for(let n=0;n<2;n++){const c=await api('characters',{story:library.story});await api('character_save',{story:library.story,revision:c.revision,character:{display:'Minh',original_names:['Minh '+n],first_chapter:1,known_through:1}});}
    const candidates=[],runs=[],reports=[];
    for(let n=0;n<2;n++){
      const req={...scope,origin:'historical_unknown'};p=await api('workbench_prepare_preview',req);const run=await api('workbench_prepare',{...req,token:p.token,confirm:true});runs.push(run);
      const request={...scope,run:run.id,committed_run:run.id,file:{filename:'trung-ten.json',bytes:enc(JSON.stringify({title_idea:'Chiếc ô '+n,sections:[{beat_id:'B'+(777+n),text:'Minh giữ chiếc ô bản '+n+'.'}]}))}};
      p=await api('workbench_output',request);const candidate=await api('workbench_output',{...request,token:p.token,confirm:true});candidates.push(await api('workbench_read',{...scope,id:candidate.id}));
      const review={...scope,target:{kind:'candidate',id:candidate.id},expected:1,use_saved_context:true,config:{}};
      p=await api('quality_preview',review);reports.push(await api('quality_create',{...review,token:p.token,confirm:true}));
    }
    const state=await api('source_state',scope),revision=state.revisions.find(r=>r.id===latest);
    const memory={...scope,collection,cutoff:2,files:${q(brief)}.map((brief,index)=>{const row=state.revisions.find(r=>r.id===(index===0?originals[0]:latest));return {filename:'ghi-nho-'+(index+1)+'.json',revision:row.id,representation:'original',bytes:enc(JSON.stringify({format:'story_memory/v0',chapter_order:index+1,source_version:row.original_sha256,brief_fingerprint:'synthetic-only',producer:'synthetic-only',brief}))};})};
    p=await api('intelligence_import_preview',memory);const artifacts=(await api('intelligence_import_apply',{...memory,token:p.token,confirm:true})).artifacts,artifact=artifacts[1];
    const packages=[];
    for(const notes of ['Gói tham khảo A','Gói tham khảo B']){const request={...scope,collection,cutoff:2,artifacts,query:'Minh',strategy:'brief_bm25_v1',brief_language:'vi',k:10,max_passages:10,characters:10000,expected:1,include_current:true,owner_reviewed:true,notes};p=await api('intelligence_context_preview',request);packages.push(await api('intelligence_context_create',{...request,token:p.token,confirm:true}));}
    await reloadLibrary();
    return {scope,collection,originals,latest,candidates,runs,reports,packages,artifact,base:await api('read',{episode:library.episode,version:base.version}),pin:JSON.parse(library.rows.find(r=>r.id===library.episode).production),source:state};
  })()`);
  const secrets=[fixture.scope.story,fixture.collection,fixture.artifact,...fixture.candidates.flatMap(c=>[c.id,c.sha256]),...fixture.runs.flatMap(r=>[r.id,r.sha256]),...fixture.reports.flatMap(r=>[r.id,r.sha256]),...fixture.packages.flatMap(p=>[p.id,p.sha256]),...fixture.source.revisions.flatMap(r=>[r.canonical_id,r.document,r.original_sha256,r.prepared_sha256])].filter(v=>typeof v==='string'&&v.length>6);
  async function click(id,condition='true'){await ready('true');await js(`el(${q(id)}).click()`);await ready(condition);}
  async function clean(selector='body'){
    const text=await js(`(()=>{const root=document.querySelector(${q(selector)});const visible=e=>{if(!e.getClientRects().length)return false;for(let p=e.parentElement;p;p=p.parentElement){if(p.hidden)return false;if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector(':scope > summary')?.contains(e))return false;}return getComputedStyle(e).visibility!=='hidden';};const walk=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const parts=[];while(walk.nextNode())if(visible(walk.currentNode.parentElement))parts.push(walk.currentNode.data);for(const e of root.querySelectorAll('input,textarea,select,[title]'))if(visible(e)){if(e.tagName==='SELECT')parts.push(...[...e.options].map(o=>o.text));else if(e.matches('input,textarea'))parts.push(e.value);parts.push(e.title||'');}return parts.join(String.fromCharCode(10));})()`);
    for(const value of secrets)assert.equal(text.includes(value),false,'No normal identifier '+value+' at '+selector);
    assert.doesNotMatch(text,/\b(?:[a-f\d]{32,64}|[a-f\d]{8}(?:-[a-f\d]{4}){3}-[a-f\d]{12})\b/i);
    assert.doesNotMatch(text,/(?:nguồn|revision|bản|lựa chọn|mùa|tập|kịch bản)\s*#\d+/iu);
    assert.doesNotMatch(text,/\bB77[78]\b/);
  }
  async function advanced(id,values){
    assert.equal(await js(`(()=>{const e=el(${q(id)});return !!e?.closest('details')&&!e.closest('details').open;})()`),true,'Collapsed '+id);
    await js(`{const e=el(${q(id)});for(let p=e.closest('details');p;p=p.parentElement?.closest('details'))p.open=true;}`);
    const text=await js(`el(${q(id)}).textContent`);for(const value of values)assert.ok(text.includes(String(value)),'Exact technical value '+value);
    await js(`el(${q(id)}).closest('details').open=false`);
  }
  async function shot(name,target){if(!output)return;await mkdir(output,{recursive:true});await js(`el(${q(target)}).scrollIntoView({block:'start'});window.scrollBy(0,-160)`);const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,name+'.png'),Buffer.from(data,'base64'));}
  await js('window.identityDownloads=[];window.identityDownloadOriginal=wbDownload;wbDownload=(bytes,filename)=>identityDownloads.push({bytes,filename})');
  assert.ok(fixture.candidates.every(c=>c.payload.valid),'Valid synthetic independent candidates');
  await js("showWorkspace('workbench').then(()=>uxStep('compare'))");await ready('wb.state!==null');
  const labels=await js("[...el('wbCandidates').querySelectorAll('label strong')].map(e=>e.textContent)");assert.equal(new Set(labels).size,2);assert.ok(labels.every(s=>s.includes('trung-ten.json')));
  await clean();
  const technical=await js("[...el('wbCandidates').querySelectorAll('details')].map(d=>({open:d.open,text:d.textContent}))");
  for(const c of fixture.candidates)assert.ok(technical.some(d=>!d.open&&d.text.includes(c.id)&&d.text.includes(c.sha256)));
  await js(`{for(const e of el('wbCandidates').querySelectorAll('input'))e.checked=true;}`);await click('wbCompare','wb.compare?.length===2');assert.deepEqual((await js('wb.compare.map(c=>c.candidate.id)')).sort(),fixture.candidates.map(c=>c.id).sort());await clean();await shot('identity-candidates','wbComparison');
  const chosen=fixture.candidates[1];await js(`el('wbReviewItem').value=${q(chosen.id)}`);await click('wbReadReview',`wb.reviewItem?.id===${q(chosen.id)}`);
  await js("el('wbReviewStatus').value='reviewed';el('wbReviewNotes').value='Phiếu đúng bản thứ hai'");await click('wbSaveReview',"wb.reviewItem.review.notes==='Phiếu đúng bản thứ hai'");
  assert.equal(await js(`api('workbench_read',wbData({id:${q(fixture.candidates[0].id)}})).then(c=>c.review.notes)`),'');
  const run=fixture.runs[1];await js(`uxStep('response');el('wbRuns').value=${q(run.id)}`);await click('wbOpenRun',`wb.run?.id===${q(run.id)}`);await click('wbPackage',"identityDownloads.length===1");await clean();
  await advanced('wbPackageStatusTechnical',[run.id]);
  const exported=await js('identityDownloads[0]'),expected=await js(`api('workbench_export',wbData({id:${q(run.id)}}))`);assert.equal(createHash('sha256').update(Buffer.from(exported.bytes,'base64')).digest('hex'),expected.sha256);
  await advanced('wbPackageStatusTechnical',[expected.sha256]);
  await js("showWorkspace('quality')");await click('qcLoad','qc.catalog?.reports.length===2');
  const reportLabels=await js("[...el('qcReports').options].slice(1).map(o=>o.text)");assert.equal(new Set(reportLabels).size,2);await clean();
  await js(`el('qcReports').value=${q(fixture.reports[0].id)}`);await click('qcOpen',`qc.report?.id===${q(fixture.reports[0].id)}`);await clean();await advanced('qcDetails',[fixture.reports[0].id,fixture.reports[0].sha256,fixture.candidates[0].id]);await shot('identity-quality','qcIdentity');
  await click('qcExportJson','identityDownloads.length===2');assert.equal(JSON.parse(Buffer.from((await js('identityDownloads[1]')).bytes,'base64').toString()).id,fixture.reports[0].id);
  await click('qcCriticPreview','qc.critic');await click('qcCriticCreate','qc.criticRun');await clean();await advanced('qcStatusTechnical',[await js('qc.criticRun'),fixture.reports[0].id]);
  await js("showWorkspace('sources')");await js(`el('sourceChapter').value=2;el('sourceChapter').dispatchEvent(new Event('change'))`);await ready('sourceRead?.chapter===2');await clean();const source=fixture.source.revisions.find(r=>r.id===fixture.latest);await advanced('sourceStatsTechnical',[fixture.latest,source.original_sha256,source.prepared_sha256]);
  await js("el('sourceQuery').value='SOURCE ONLY'");
  await js("el('sourceSearchForm').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))");await ready("el('sourceSearchResults').querySelector('button')!==null");await clean();await shot('identity-source','sourceReader');
  await js("showWorkspace('intelligence')");await click('miLoad','mi.meta');await js(`el('miCollection').value=${q(fixture.collection)};el('miCutoff').value=2`);await click('miApplyScope','mi.catalog?.total===2');
  await click('miSelectPage','mi.selected.size===2');await click('miViews',"el('miItems').children.length>0");await js("[...el('miItems').children].filter(c=>c.querySelector('h3').textContent.includes('Chương 2'))[0].querySelectorAll('button')[1].click()");await ready(`mi.review?.id===${q(fixture.artifact)}`);
  const mappings=await js("[...el('miIdentityMappings').querySelector('select').options].map(o=>({value:o.value,label:o.text}))");assert.notEqual(mappings[1].label,mappings[2].label);assert.ok(mappings.slice(1).every(o=>o.label.includes('Minh')));await clean();await advanced('miReviewIdentityTechnical',[fixture.artifact]);await shot('identity-mapping','miReviewIdentity');
  await js("el('miQueryText').value='Minh'");await click('miSearch','mi.searchResult?.results.length>0');await js("uxOpenInspector('retrieved')");assert.equal(await js('ux.active.value.configuration.strategy'),'brief_bm25_v1');assert.ok((await js('ux.active.value.evidence.length'))>0);await clean();await click('uxInspectorClose');
  const packageLabels=await js("[...el('miPackages').options].slice(1).map(o=>o.text)");assert.equal(new Set(packageLabels).size,2);
  for(const pack of fixture.packages){await js(`el('miPackages').value=${q(pack.id)}`);await click('miOpenPackage',`mi.package?.id===${q(pack.id)}`);await clean();await advanced('miPackageStatusTechnical',[pack.id,pack.sha256]);}
  await click('miDownloadPackage','identityDownloads.length===3');const packageDownload=await js('identityDownloads[2]');assert.equal(createHash('sha256').update(Buffer.from(packageDownload.bytes,'base64')).digest('hex'),fixture.packages[1].sha256);
  await click('miTaskPreview','mi.taskPreview');await click('miTaskCreate','mi.task');await clean();await advanced('miPackageStatusTechnical',[fixture.packages[1].id,await js('mi.task')]);await shot('identity-package','miPackageStatus');
  await js("showWorkspace('workbench').then(()=>uxStep('compare'))");await ready('wb.state');await js(`{const c=[...el('wbCandidates').children].find(c=>c.querySelector('input')?.dataset.wbCandidate===${q(chosen.id)});[...c.querySelectorAll('button')].find(b=>b.textContent.includes('Đưa vào biên tập')).click();}`);await ready(`wb.promotion?.id===${q(chosen.id)}`);await click('wbPromote',"el('wbPromotionTarget').textContent.includes('Đã tạo bản biên tập mới')");await clean();
  for(const page of ['library','characters','overview','settings','production']){await js(`showWorkspace(${q(page)})`);await clean();}
  await js("el('handoffPanel').open=true;el('handoffForm').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))");await ready('handoffPreviewRequest!==null');await clean();await click('handoffCreate',"el('handoffStatus').textContent.includes('Đã lưu gói bàn giao')");await clean();await shot('identity-handoff','handoffHistory');
  const after=await js(`(async()=>{const history=await api('history',{episode:library.episode});return {pin:JSON.parse((await api('library')).find(r=>r.id===library.episode).production),base:await api('read',{episode:library.episode,version:${fixture.pin.version}}),head:await api('read',{episode:library.episode,version:history[0].id}),originals:await Promise.all(${q(fixture.candidates.map(c=>c.id))}.map(id=>api('workbench_read',wbData({id}))))};})()`);
  assert.deepEqual(after.pin,fixture.pin);assert.deepEqual(after.base,fixture.base);assert.deepEqual(after.head.script,chosen.payload.script);assert.deepEqual(after.originals.map(c=>[c.sha256,c.original_bytes]),fixture.candidates.map(c=>[c.sha256,c.original_bytes]));
  for(const report of fixture.reports){const current=await js(`api('quality_read',{...qcData(),report:${q(report.id)}})`);assert.equal(current.sha256,report.sha256);assert.deepEqual(current.payload,report.payload);}
  await js('wbDownload=identityDownloadOriginal');
  console.log('PR76 F1 passed: duplicate filenames, independent runs/reports/source copies/memory packages; readable normal labels, exact collapsed IDs/hashes, exact compare/review/export/promotion targets, retained originals/pin and real retrieved scope/evidence.');
}
