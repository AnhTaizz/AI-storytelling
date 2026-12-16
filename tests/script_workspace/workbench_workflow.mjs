import assert from "node:assert/strict";
import {readFile,writeFile} from "node:fs/promises";
import path from "node:path";
import {createHash} from "node:crypto";

export async function workbenchWorkflow({js,ready,send,choose,tmp,waitFor,output}) {
  const literal=JSON.stringify,b64=v=>Buffer.from(typeof v==='string'?v:JSON.stringify(v)).toString('base64');
  await js(`(async()=>{
    await api('catalog',{story_id:'wb-synthetic',episodes:[{episode:1,chapters:[2,3]},{episode:2,chapters:[4,4]}]});
    const rows=await api('library');window.wbTestTarget=rows.find(r=>r.story==='wb-synthetic'&&r.number===1);
    const t=wbTestTarget;
    const v=await api('import',{episode:t.id,parent:null,kind:'external',filename:'baseline.json',bytes:${literal(b64({title_idea:'Đêm bên sông',sections:[{beat_id:'B1',text:'Ánh đèn trên sông.'},{beat_id:'B2',text:'Đêm yên tĩnh.'}]}))}});
    await api('production',{episode:t.id,version:v.version,review:'done'});window.wbTestPin=v.version;
    const collection=(await api('source_collection',{story:t.story,title:'Nguồn thử Workbench',language:'ja'})).collection;
    const request={story:t.story,collection,layout:'keep',files:${literal([1,2,3,4].map(n=>({path:`chapter${n}.txt`,order:n,bytes:b64(`第${n}章\n\nNội dung nguồn ${n}. 😀`)})))}};
    const p=await api('source_preview',request);const ids=(await api('source_apply',{...request,token:p.token})).revisions;
    await api('source_select',{story:t.story,episode:t.id,expected:0,selection:{collection,current:ids.slice(1,3),history:ids.slice(0,1)}});
    await api('character_save',{story:t.story,revision:0,character:{display:'Lâm',first_chapter:1,known_through:3}});
    await api('character_save',{story:t.story,revision:1,character:{display:'Future Secret',first_chapter:8,known_through:8}});
    const h={story:t.story,episode:t.id,mode:'selected_references'};const hp=await api('handoff_preview',h);await api('handoff_create',{...h,token:hp.token,confirm:true});
    window.confirm=()=>true;await reloadLibrary(t.story,t.season,t.id);showWorkspace('workbench');el('wbLoad').click();
  })()`);
  await ready("wb.state && wb.scope.story==='wb-synthetic'");
  await js("showWorkspace('script')");
  const nav=await js("(()=>{const n=document.querySelector('[data-workspace=workbench]');n.scrollIntoView();const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()");
  for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{type,...nav,button:'left',clickCount:1});
  await ready("studioPage==='workbench'");
  const heldExpr="[library.story,library.season,library.episode,...[...el('sections').querySelectorAll('textarea')].map(n=>n.value),el('description').value,el('episodeNotes').value,el('productionNotes').value,[...el('file').files].map(f=>f.name),handoffPreviewRequest?.token]";
  await choose('#file','held-workbench.txt','Unimported editor file');
  await js("el('sections').querySelector('textarea').value='Nháp phải còn nguyên. 😀';el('sections').querySelector('textarea').dispatchEvent(new Event('input',{bubbles:true}));for(const id of ['description','episodeNotes','productionNotes']){el(id).value='Ghi chú chưa lưu '+id;el(id).dispatchEvent(new Event('input',{bubbles:true}));}el('handoffForm').dispatchEvent(new Event('submit',{cancelable:true}));");
  await ready("handoffPreviewRequest");
  const held=await js(heldExpr);
  async function selectTemplate(id,dependency){await js("el('wbTemplate').value="+literal(id)+";el('wbTemplate').dispatchEvent(new Event('change'))");await ready("el('wbTemplate').value==="+literal(id));if(dependency)await js("el('wbDependency').value="+literal(dependency));}

  await js("el('wbPreview').click()");await ready("wb.preview");
  assert.equal(await js("el('wbPrompt').value.includes('Future Secret')"),false);
  assert.equal(await js("wb.preview.snapshot.context.character_cutoff"),3);
  await js("el('wbPrepare').click()");await ready("wb.run?.payload.strategy==='direct'");
  const direct=await js("wb.run.id"),snapshot=await js("wb.run.payload");
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:tmp});
  await js("el('wbPromptDownload').click()");
  const promptFile=await waitFor(()=>readFile(path.join(tmp,"workbench-prompt.txt")));
  assert.match(snapshot.prompt,/[^\x00-\x7f]/);
  assert.deepEqual(promptFile,Buffer.from(snapshot.prompt,"utf8"));
  await js("el('wbProvider').value='Provider tự khai';el('wbModel').value='Model tự khai';el('wbRunStatus').value='waiting';el('wbSaveRun').click()");await ready("wb.run.review.provider==='Provider tự khai'");
  const exported=await js("api('workbench_export',wbData({id:wb.run.id}))");
  const zip=Buffer.from(exported.bytes,'base64');assert.equal(createHash('sha256').update(zip).digest('hex'),exported.sha256);
  assert.equal(Buffer.from(exported.prompt_bytes,'base64').toString('utf8'),snapshot.prompt);
  await js("el('wbPackage').click()");await ready("el('wbPackageStatus').textContent.includes('Đã tải gói')&&el('wbPackageStatusTechnical').textContent.includes(wb.run.id)");
  async function response(name,content){await choose('#wbResponse',name,content);await js("el('wbOutputPreview').click()");await ready("wb.output");const valid=await js("wb.output.report.valid");await js("el('wbOutputApply').click()");await ready("!wb.output");return valid;}
  assert.equal(await response('candidate-a.json',JSON.stringify({title_idea:'Đêm A',sections:[{beat_id:'B1',text:'Lâm đứng bên ánh đèn. '.repeat(900)},{beat_id:'B2',text:'Đêm bên dòng sông.'}]})),true);
  const a=await js("wb.state.items.find(i=>i.kind==='candidate').id");
  await js("el('wbFormat').value='txt';el('wbPreview').click()");await ready("wb.preview");await js("el('wbPackage').click()");await ready("el('message').textContent.includes('Lưu phiên')");await js("el('wbPrepare').click()");await ready("wb.run.id!=="+literal(direct));
  assert.equal(await response('candidate-b.txt','Lời dẫn độc lập. 😀\n\nMột đêm yên tĩnh.'),true);
  const b=await js("wb.state.items.find(i=>i.kind==='candidate' && i.id!=="+literal(a)+").id");
  await js("for(const n of el('wbCandidates').querySelectorAll('input'))n.checked=["+literal(a)+","+literal(b)+"].includes(n.dataset.wbCandidate);el('wbCompare').click()");await ready("wb.compare?.length===2");
  assert.equal(await js("el('wbComparison').querySelectorAll('.wb-narration').length"),4);
  // Real pointer navigation and keyboard focus, desktop and narrow screens.
  async function capture(name,target){if(!output)return;await js("el("+literal(target)+").scrollIntoView({block:'start'});window.scrollBy(0,-100)");const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,name+'.png'),Buffer.from(data,'base64'));}
  await capture('phase8-comparison','wbComparison');
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
  assert.equal(await js("document.documentElement.scrollWidth<=innerWidth+1"),true);
  await capture('phase8-mobile','wbContext');
  await js("el('wbLoad').focus()");await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  assert.equal(await js("document.activeElement!==document.body && document.activeElement!==el('wbLoad')"),true);
  await send('Emulation.setDeviceMetricsOverride',{width:1366,height:900,deviceScaleFactor:1,mobile:false});
  await selectTemplate("builtin-planner-v1");await js("el('wbPreview').click()");await ready("wb.preview?.snapshot.strategy==='planner'");await js("el('wbPrepare').click()");await ready("wb.run?.payload.strategy==='planner'");
  const plan={logline:'Đêm',hook:{idea:'Ánh đèn',event_refs:[]},beats:[1,2].map(n=>({id:'B'+n,purpose:'Kể chuyện',event_refs:[],emotional_note:null,commentary_idea:null,target_words:900})),callbacks:[],omitted_events:[],closing_hook:null};
  assert.equal(await response('plan.json',JSON.stringify(plan)),true);
  const planId=await js("wb.state.items.find(i=>i.kind==='plan').id");
  await selectTemplate("builtin-writer-v1",planId);await js("el('wbPreview').click()");await ready("el('message').textContent.includes('duyệt thủ công')");
  await js("el('wbReviewItem').value="+literal(planId)+";el('wbReadReview').click()");await ready("wb.reviewItem?.id==="+literal(planId));
  await js("el('wbReviewStatus').value='reviewed';el('wbReviewNotes').value='Tôi đã kiểm tra plan';el('wbSaveReview').click()");await ready("wb.reviewItem?.review.status==='reviewed'");
  await js("el('wbDependency').value="+literal(planId)+";el('wbPreview').click()");await ready("wb.preview?.snapshot.strategy==='writer'");await js("el('wbPrepare').click()");await ready("wb.run?.payload.strategy==='writer'");
  assert.equal(await js("wb.run.payload.dependency.id"),planId);
  assert.equal(await response('writer.json',JSON.stringify({title_idea:'Sau plan',sections:[{beat_id:'B1',text:'Một đêm bên đèn.'},{beat_id:'B2',text:'Sông vẫn chảy.'}]})),true);
  await selectTemplate("builtin-compression-v1",a);await js("el('wbPreview').click()");await ready("wb.preview?.snapshot.strategy==='compression'");await js("el('wbPrepare').click()");await ready("wb.run?.payload.strategy==='compression'");
  assert.equal(await response('compressed.txt','Lâm nhìn ánh đèn.'),true);
  assert.equal(await js("wb.state.items.find(i=>i.kind==='candidate'&&i.payload.parent_candidate).payload.parent_candidate"),a);
  // Failed run reads restore the committed selection, keeping unrelated drafts/files.
  const currentRun=await js("wb.run.id");
  await js("el('wbRunNotes').value='Ghi chú phiên chưa lưu';el('wbRunNotes').dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>false;el('wbRuns').value="+literal(direct)+";el('wbOpenRun').click()");await ready("el('wbRuns').value==="+literal(currentRun));
  assert.equal(await js("el('wbRunNotes').value"),'Ghi chú phiên chưa lưu');await js("window.confirm=()=>true");
  await js("window.wbFetch=window.fetch;window.fetch=async(url,options)=>String(url).endsWith('/workbench_read')?new Response(JSON.stringify({error:'Simulated read failure'}),{status:503,headers:{'Content-Type':'application/json'}}):wbFetch(url,options);el('wbRuns').value="+literal(direct)+";el('wbOpenRun').click()");await ready("el('message').textContent.includes('Simulated read failure')");
  assert.equal(await js("el('wbRuns').value"),currentRun);assert.equal(await js("el('wbRunNotes').value"),'Ghi chú phiên chưa lưu');await js("window.fetch=wbFetch");
  // Template edits cannot change the exact old run snapshot.
  await selectTemplate("builtin-direct-v1");await js("el('wbTemplateTitle').value='Mẫu riêng';el('wbInstructions').value+=' Owner changed';el('wbSaveTemplate').click()");await ready("el('wbTemplate').value.startsWith('builtin-')===false");
  assert.equal(await js("api('workbench_read',wbData({id:"+literal(direct)+"})).then(r=>r.payload.prompt)"),snapshot.prompt);
  await js("el('wbRuns').value="+literal(direct)+";el('wbOpenRun').click()");await ready("wb.run.id==="+literal(direct));
  assert.equal(await response('invalid.json','```json\n{}\n```'),false);
  assert.equal(await js("wb.state.items.find(i=>i.payload.filename==='invalid.json').review.status"),'invalid');
  // Stale promotion must not write; a refreshed preview promotes exactly the saved candidate.
  await js("(async()=>{const p=await api('workbench_promote_preview',wbData({id:"+literal(b)+"}));wb.promotion={id:"+literal(b)+",...p};el('wbPromote').disabled=false;const history=await api('history',{episode:library.episode});await api('edit',{episode:library.episode,parent:history[0].id,texts:['Concurrent change.','Another section.']});el('wbPromote').click();})()");await ready("el('message').textContent.includes('Đích biên tập đã đổi')");
  await js("(async()=>{const p=await api('workbench_promote_preview',wbData({id:"+literal(b)+"}));wb.promotion={id:"+literal(b)+",...p};el('wbPromote').disabled=false;el('wbPromote').click();})()");await ready("el('wbPromotionTarget').textContent.includes('Đã tạo')");
  assert.equal(await js("api('library').then(rows=>JSON.parse(rows.find(r=>r.id===library.episode).production).version)"),await js("wbTestPin"));
  assert.deepEqual(await js(heldExpr),held);
  await capture('phase8-workbench','wbContext');await capture('phase8-input','wbScopeReport');
  // A real page reopen recovers durable runs and candidates; owner explicitly discards synthetic drafts.
  await js("library.dirty=false;window.confirm=()=>true");await send('Page.reload');await ready("library.stories?.some(s=>s.id==='wb-synthetic')");await js("reloadLibrary('wb-synthetic',"+snapshot.scope.season+","+snapshot.scope.episode+")");await ready("library.story==='wb-synthetic' && library.current");await js("showWorkspace('workbench');el('wbLoad').click()");await ready("wb.state?.items.some(i=>i.id==="+literal(direct)+")");
  await js("el('wbRuns').value="+literal(direct)+";el('wbOpenRun').click()");await ready("wb.run?.id==="+literal(direct));assert.equal(await js("wb.run.payload.prompt"),snapshot.prompt);
  console.log('Phase 8 browser passed: direct/independent candidates, reviewed plan→Writer, derived compression, quarantine, exact packages, comparison, keyboard/mobile/long text, stale promotion, reopen, template snapshots and all held drafts/pins.');
}
