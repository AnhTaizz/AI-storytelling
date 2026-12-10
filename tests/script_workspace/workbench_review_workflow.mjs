import assert from "node:assert/strict";
import {writeFile} from "node:fs/promises";
import path from "node:path";

export async function workbenchReviewWorkflow({js,ready,choose,send,output}) {
  const q=JSON.stringify;
  async function click(id,condition){await js(`el(${q(id)}).click()`);await ready(condition);}
  async function fill(id,value){await js(`el(${q(id)}).value=${q(value)};el(${q(id)}).dispatchEvent(new Event('input',{bubbles:true}))`);}
  async function concurrent(id,changes){return js(`(async()=>{const r=await api('workbench_read',wbData({id:${q(id)}}));return api('workbench_review',wbData({id:r.id,revision:r.review.revision,review:{...r.review,...${q(changes)}}}));})()`);}
  const a=await js("wb.run.id");
  await js("uxOpenInspector('task')");await ready("ux.active?.binding?.run===wb.run.id");
  await choose('#wbResponse','review-A.json',JSON.stringify({title_idea:'Run A',sections:[{beat_id:'B1',text:'A response'}]}));
  await click('wbOutputPreview','wb.output');
  const old=await js("wb.output"),count=await js("api('workbench_list',wbData()).then(s=>s.items.filter(i=>i.kind==='candidate').length)");
  await click('wbPreview','wb.preview');
  const held="[wb.run.id,wb.run.review,wb.output,wb.preview,[...el('wbResponse').files].map(f=>f.name),el('wbProvenance').value,el('wbRunNotes').value]";
  const before=await js(held);
  await js("window.confirm=()=>false");await click('wbPrepare',`wb.run.id===${q(a)}`);assert.deepEqual(await js(held),before);
  await js("window.confirm=()=>true;window.reviewFetch=window.fetch;window.fetch=async(url,o)=>String(url).endsWith('/workbench_prepare')?new Response(JSON.stringify({error:'Failed run creation'}),{status:503}):reviewFetch(url,o)");
  await click('wbPrepare',"el('message').textContent.includes('Failed run creation')");assert.deepEqual(await js(held),before);
  await js("window.fetch=reviewFetch");await click('wbPrepare',`wb.run.id!==${q(a)}`);
  const b=await js("wb.run.id");
  assert.equal(await js('ux.active.binding.run'),b);
  assert.equal(await js('ux.active.binding.input_sha256'),await js('wb.run.sha256'));
  assert.equal(await js("wb.output"),null);assert.equal(await js("el('wbResponse').files.length"),0);assert.equal(await js("el('wbOutputApply').disabled"),true);
  await js(`wb.output=${q(old)};el('wbOutputApply').disabled=false`);
  await click('wbOutputApply',"el('message').textContent.includes('không thuộc phiên')");
  assert.equal(await js(`api('workbench_output',{...${q(old.request)},committed_run:wb.run.id,token:${q(old.token)},confirm:true}).then(()=>false,()=>true)`),true);
  assert.equal(await js("api('workbench_list',wbData()).then(s=>s.items.filter(i=>i.kind==='candidate').length)"),count);
  await js("wbResetOutput()");
  // Clean forms adopt all values and revision atomically; dirty forms retain their snapshot.
  const clean=await concurrent(b,{provider:'Other provider',model:'Other model',notes:'Other notes',executed_on:'2026-12-07',input_tokens:123,output_tokens:45,duration_seconds:6});
  await click('wbLoad',`wb.run.review.revision===${clean.revision}`);
  assert.deepEqual(await js("[el('wbProvider').value,el('wbModel').value,el('wbRunNotes').value,el('wbDate').value,el('wbInputTokens').value,el('wbOutputTokens').value,el('wbSeconds').value]"),['Other provider','Other model','Other notes','2026-12-07','123','45','6']);
  await fill('wbRunNotes','Dirty run notes');await fill('wbProvider','Dirty provider');
  const expected=await js("wb.run.review.revision"),newer=await concurrent(b,{provider:'Newest provider',notes:'Newest notes'});
  await click('wbLoad',`wb.run.review.revision===${expected}`);
  assert.equal(await js("el('wbProvider').value"),'Dirty provider');assert.equal(await js("el('wbRunNotes').value"),'Dirty run notes');
  await click('wbSaveRun',"el('message').textContent.includes('cửa sổ khác')");
  assert.equal(await js(`api('workbench_read',wbData({id:${q(b)}})).then(i=>i.review.provider)`),'Newest provider');
  await js(`el('wbRuns').value=${q(b)}`);await click('wbOpenRun',`wb.run.review.revision===${newer.revision}`);
  assert.equal(await js("el('wbRunNotes').value"),'Newest notes');
  async function response(name,content){await choose('#wbResponse',name,content);await click('wbOutputPreview','wb.output');const report=await js("wb.output.report");await click('wbOutputApply','!wb.output');return {report,id:await js("wb.state.items.find(i=>i.parent===wb.run.id&&['candidate','plan'].includes(i.kind)).id")};}
  const c=await response('review-B.json',JSON.stringify({title_idea:'Run B',sections:[{beat_id:'B1',text:'B response'}]}));
  await js(`el('wbReviewItem').value=${q(c.id)}`);await click('wbReadReview',`wb.reviewItem?.id===${q(c.id)}`);
  const r1=await concurrent(c.id,{status:'reviewed',notes:'Concurrent review',ratings:{flow:'New flow'},provider:'Keep unseen metadata',alignment_confirmed:true});
  await click('wbLoad',`wb.reviewItem.review.revision===${r1.revision}`);
  assert.equal(await js("el('wbReviewNotes').value"),'Concurrent review');assert.equal(await js("el('wbRating-flow').value"),'New flow');assert.equal(await js("el('wbAlignmentConfirmed').checked"),true);
  await click('wbSaveReview',`wb.reviewItem.review.revision===${r1.revision+1}`);
  assert.equal(await js(`api('workbench_read',wbData({id:${q(c.id)}})).then(i=>i.review.provider)`),'Keep unseen metadata');
  await fill('wbReviewNotes','Dirty review');await fill('wbRating-flow','Dirty flow');const cr=await js("wb.reviewItem.review.revision");
  const r2=await concurrent(c.id,{notes:'Newest review',ratings:{flow:'Latest flow'}});
  await click('wbLoad',`wb.reviewItem.review.revision===${cr}`);assert.equal(await js("el('wbReviewNotes').value"),'Dirty review');
  await click('wbSaveReview',"el('message').textContent.includes('cửa sổ khác')");
  assert.equal(await js(`api('workbench_read',wbData({id:${q(c.id)}})).then(i=>i.review.notes)`),'Newest review');
  await click('wbReadReview',`wb.reviewItem.review.revision===${r2.revision}`);
  // Historical registration has no reconstructed source or fake original prompt.
  await fill('wbOrigin','historical_unknown');await fill('wbHistoricalNotes','Recovered; original input/model unknown');
  await click('wbPreview',"wb.preview?.snapshot.origin==='historical_unknown'");assert.equal(await js("wb.preview.snapshot.context"),null);
  await click('wbPrepare',"wb.run.payload.origin==='historical_unknown'");const unknown=await js("wb.run.id");
  assert.equal(await js("el('wbProvider').value"),'');assert.equal(await js("el('wbPrompt').value"),'');
  const hu=await response('historical-unknown.txt','Recovered narration.');
  const unknownExport=await js("api('workbench_export',wbData({id:wb.run.id}))");assert.equal(unknownExport.prompt_bytes,null);assert.equal(unknownExport.manifest.input_provenance.origin,'historical_unknown');
  await choose('#wbHistoricalInputs','original-prompt.txt','\ufeffOriginal input\r\n');await fill('wbOrigin','historical_exact');
  await js("el('wbOriginalAttested').checked=true");await click('wbPreview',"wb.preview?.snapshot.origin==='historical_exact'");await click('wbPrepare',`wb.run.id!==${q(unknown)}`);
  const he=await response('historical-exact.txt','Recovered narration.');
  await js(`for(const n of el('wbCandidates').querySelectorAll('input'))n.checked=[${q(hu.id)},${q(he.id)}].includes(n.dataset.wbCandidate)`);
  await click('wbCompare',"wb.compare?.length===2");assert.deepEqual(await js("wb.compare.map(r=>r.run.input_provenance.origin).sort()"),['historical_exact','historical_unknown']);
  assert.equal(await js("el('wbComparison').textContent.includes('không biết input gốc') && el('wbComparison').textContent.includes('tự xác nhận')"),true);
  assert.equal(await js("el('wbComparison').textContent.includes('Không biết mục tiêu gốc') && !el('wbComparison').textContent.includes('Ngoài mục tiêu')"),true);
  assert.deepEqual(await js("[...el('wbComparison').querySelectorAll('h2')].map(h=>h.textContent)"),[
    "historical-exact.txt","historical-unknown.txt"]);
  for(const [item,filename] of [[hu,'historical-unknown.txt'],[he,'historical-exact.txt']]) {
    assert.equal(await js(`el('wbCandidates').querySelector('input[data-wb-candidate="${item.id}"]').parentElement.textContent.includes(${q(filename)})`),true);
    assert.equal(await js(`[...el('wbReviewItem').options].find(o=>o.value===${q(item.id)}).text.includes(${q(filename)})`),true);
  }
  await js("el('qcLoad').click()");await ready("qc.catalog.candidates.some(c=>c.id==='"+hu.id+"')");
  assert.equal(await js(`[...el('qcTarget').options].find(o=>o.value==='candidate:${hu.id}').text`),"Bản viết historical-unknown.txt");
  assert.equal(await js(`el('wbCandidates').querySelector('input[data-wb-candidate="${hu.id}"]').closest('.card').querySelector('details pre').textContent.includes(${q(hu.id)})`),true);
  assert.deepEqual(await js("wb.compare.map(r=>r.candidate.id)"),[he.id,hu.id]);
  const hp=await js(`api('workbench_promote_preview',wbData({id:${q(hu.id)}}))`);assert.equal(hp.report.provenance.input_provenance.origin,'historical_unknown');
  // Exact reviewed plan identifiers/order are checked separately from schema validity.
  await fill('wbOrigin','studio_prepared');
  await js("el('wbTemplate').value='builtin-planner-v1';el('wbTemplate').dispatchEvent(new Event('change'))");await ready("el('wbTemplate').value==='builtin-planner-v1'");
  await click('wbPreview',"wb.preview?.snapshot.strategy==='planner'");await click('wbPrepare',"wb.run.payload.strategy==='planner'");
  const plan={logline:'Test',hook:{idea:'Lamp',event_refs:[]},beats:[1,2].map(n=>({id:'B'+n,purpose:'Story',event_refs:[],emotional_note:null,commentary_idea:null,target_words:900})),callbacks:[],omitted_events:[],closing_hook:null};
  const savedPlan=await response('reviewed-plan.json',JSON.stringify(plan));await js(`el('wbReviewItem').value=${q(savedPlan.id)}`);await click('wbReadReview',`wb.reviewItem.id===${q(savedPlan.id)}`);await js("el('wbReviewStatus').value='reviewed'");await click('wbSaveReview',"wb.reviewItem.review.status==='reviewed'");
  await js("el('wbTemplate').value='builtin-writer-v1';el('wbTemplate').dispatchEvent(new Event('change'))");await ready("el('wbTemplate').value==='builtin-writer-v1'");await js(`el('wbDependency').value=${q(savedPlan.id)}`);
  await click('wbPreview',"wb.preview?.snapshot.strategy==='writer'");await click('wbPrepare',"wb.run.payload.strategy==='writer'");
  for(const ids of [['B1'],['B1','B1','B2'],['B1','B2','B3'],['B2','B1']]){
    const candidate=await response('noncompliant.json',JSON.stringify({title_idea:'Test',sections:ids.map(beat_id=>({beat_id,text:'Narration'}))}));
    assert.equal(candidate.report.contract.compliant,false);assert.equal(candidate.report.schema_valid,ids[0]!==ids[1]);
    assert.equal(await js(`api('workbench_promote_preview',wbData({id:${q(candidate.id)}})).then(()=>false,()=>true)`),true);
  }
  const wrong=await response('wrong-format.txt','Plain narration');assert.equal(wrong.report.schema_valid,true);assert.equal(wrong.report.contract.format_compliant,false);
  await fill('wbFormat','txt');await click('wbPreview',"wb.preview?.snapshot.output==='txt'");await click('wbPrepare',"wb.run.payload.output==='txt'");
  const txt=await response('writer-txt.txt','Narration without explicit beats');assert.equal(txt.report.contract.alignment,'unverifiable_txt');
  assert.equal(await js(`api('workbench_promote_preview',wbData({id:${q(txt.id)}})).then(()=>false,()=>true)`),true);
  await js(`el('wbReviewItem').value=${q(txt.id)}`);await click('wbReadReview',`wb.reviewItem.id===${q(txt.id)}`);await js("el('wbReviewStatus').value='reviewed';el('wbAlignmentConfirmed').checked=true");await click('wbSaveReview',"wb.reviewItem.review.alignment_confirmed===true");
  assert.equal(await js(`api('workbench_promote_preview',wbData({id:${q(txt.id)}})).then(p=>p.report.contract.manual_alignment_review.alignment_confirmed)`),true);
  if(output){await js("el('wbComparison').scrollIntoView({block:'start'});window.scrollBy(0,-100)");const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(output,'phase8-review-provenance.png'),Buffer.from(data,'base64'));}
  console.log('PR71 F1–F4 passed: committed run binding, cancellation/failure state retention, three provenance modes, exact format/beat contracts, TXT manual alignment and clean/dirty optimistic metadata/review refresh.');
}
