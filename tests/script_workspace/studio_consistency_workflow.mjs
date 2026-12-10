import assert from "node:assert/strict";

export async function studioConsistencyWorkflow({js,ready,choose,waitFor}) {
  const encoded=value=>Buffer.from(typeof value==="string" ? value : JSON.stringify(value)).toString("base64");
  await js("window.reviewSeed="+JSON.stringify({
    script:encoded({title_idea:"Kiểm tra nhất quán",sections:[{beat_id:"B1",text:"Lời dẫn đầu tiên."},{beat_id:"B2",text:"Dòng sông yên tĩnh."}]}),
    first:encoded("第1章\n\nNguồn thứ nhất."),second:encoded("第2章\n\nNguồn thứ hai.")
  }));
  await js("("+ (async function() {
    const story="studio-review";await api("catalog",{story_id:story,episodes:[{episode:1,chapters:[1,2]},{episode:2}]});
    const rows=await api("library"),ep=rows.find(r=>r.story===story && r.number===1),other=rows.find(r=>r.story===story && r.number===2);
    const first=(await api("import",{episode:ep.id,parent:null,kind:"external",filename:"Review.json",bytes:reviewSeed.script})).version;
    const second=(await api("edit",{episode:ep.id,parent:first,texts:["Bản chỉnh sửa thứ hai.","Dòng sông vẫn yên."]})).version;
    const latest=(await api("edit",{episode:ep.id,parent:second,texts:["Bản nháp mới nhất.","Tiếp tục câu chuyện."]})).version;
    await api("production",{episode:ep.id,version:first,review:"done"});
    const collection=(await api("source_collection",{story,title:"Nguồn tổng hợp",language:"ja"})).collection;
    const req={story,collection,layout:"keep",files:[{path:"chapter_001.txt",order:1,bytes:reviewSeed.first},{path:"chapter_002.txt",order:2,bytes:reviewSeed.second}]};
    const preview=await api("source_preview",req),imported=await api("source_apply",{...req,token:preview.token});
    await api("source_select",{story,episode:ep.id,expected:0,selection:{collection,current:imported.revisions,history:[]}});
    window.reviewFixture={story,episode:ep.id,other:other.id,first,second,latest};
    await reloadLibrary(story,ep.season,ep.id,{search:"",archived:false,filter:""});
  }).toString()+")()");
  await ready("library.story==='studio-review'");
  const fixture=await js("reviewFixture");
  await js("showWorkspace('sources');el('sourceImport').closest('details').open=true");
  await choose("#sourceFiles","chapter_003.txt","第3章\n\nBản xem trước chưa áp dụng.");
  await js("document.querySelector('#sourceImport button').click()");await ready("sourcePreviewRequest!==null");
  await js("showWorkspace('characters');el('characterTools').open=true;el('characterImport').closest('details').open=true");
  await choose("#characterFile","Review glossary.json",JSON.stringify({format:"STORY_GLOSSARY/v0",characters:[{display:"Lan",first_chapter:1,known_through:2}]}));
  await js("el('characterReference').value='Tệp tổng hợp';el('importThrough').value=2;document.querySelector('#characterImport button').click()");
  await ready("importRequest!==null");
  await js("showWorkspace('production');document.querySelector('#handoffForm button').click()");await ready("handoffPreviewRequest!==null");
  await js("for(const [id,value] of [['description','Mô tả chưa lưu'],['episodeNotes','Tập chưa lưu'],['productionNotes','Sản xuất chưa lưu'],['sourceLinkNotes','Tham chiếu chưa lưu'],['char_notes','Nhân vật chưa lưu']]){el(id).value=value;el(id).dispatchEvent(new Event('input',{bubbles:true}));}const t=document.querySelector('#sections textarea');t.value='Lời dẫn chưa lưu trong kiểm tra.';t.dispatchEvent(new Event('input',{bubbles:true}));");
  const snapshot="[library.story,library.season,library.episode,...[...el('sections').querySelectorAll('textarea')].map(n=>n.value),...['description','episodeNotes','productionNotes','sourceLinkNotes','char_notes'].map(id=>el(id).value),...['sourceFiles','characterFile'].map(id=>[...el(id).files].map(f=>[f.name,f.size])),sourcePreviewRequest?.token,importRequest?.token]";
  const held=await js(snapshot);
  await js("window.reviewFetchBase=window.fetch;window.reviewCalls=[];window.reviewFailAction=null;window.reviewReadFailure=0;window.reviewReads=0;window.reviewReleaseRead=null;window.fetch=(url,init)=>{const action=String(url).replace('/api/','');reviewCalls.push(action);if(action==='read' && ++reviewReads===reviewReadFailure)return new Promise(resolve=>{window.reviewReleaseRead=()=>{window.reviewReleaseRead=null;resolve(Response.json({error:'Đọc đối chiếu thử nghiệm '+reviewReadFailure},{status:503}));};});if(action===reviewFailAction)return Promise.resolve(Response.json({error:'Tóm tắt thử nghiệm không tải được'},{status:503}));return reviewFetchBase(url,init);};");
  try {
    // No committed comparison: failed first load leaves exact-version actions disabled.
    await js("showWorkspace('script');el('prior').value="+fixture.first+";el('against').value="+fixture.second+";reviewReadFailure=1;reviewReads=0;el('versions').click()");
    await waitFor(()=>js("typeof reviewReleaseRead==='function'"));
    assert.deepEqual(await js("[el('restore').disabled,el('selectedtxt').getAttribute('href'),el('selectedjson').getAttribute('href'),el('prior').value,el('against').value]"),[true,null,null,String(fixture.second),String(fixture.latest)]);
    await js("reviewReleaseRead()");
    await ready("el('message').textContent==='Đọc đối chiếu thử nghiệm 1'");
    assert.deepEqual(await js("[el('restore').disabled,el('selectedtxt').getAttribute('href'),el('selectedjson').getAttribute('href'),el('prior').value,el('against').value]"),[true,null,null,String(fixture.second),String(fixture.latest)]);
    assert.deepEqual(await js(snapshot),held);
    await js("reviewReadFailure=0;el('prior').value="+fixture.second+";el('against').value="+fixture.first+";el('versions').click()");
    await ready("!el('history').hidden && el('selectedjson').getAttribute('aria-disabled')==='false'");
    const view="[el('prior').value,el('against').value,el('lineage').textContent,el('diff').innerHTML,el('selectedtxt').href,el('selectedjson').href,el('restore').disabled]";
    const committed=await js(view);
    for(const failedRead of [1,2]) {
      await js("reviewReads=0;reviewReadFailure="+failedRead+";el('prior').value="+fixture.first+";el('against').value="+fixture.second+";el('against').dispatchEvent(new Event('change'))");
      await waitFor(()=>js("typeof reviewReleaseRead==='function'"));
      assert.deepEqual(await js(view),committed,"Committed comparison while read "+failedRead+" is pending");
      assert.deepEqual(await js(snapshot),held);
      await js("reviewReleaseRead()");
      await ready("el('message').textContent==='Đọc đối chiếu thử nghiệm "+failedRead+"'");
      assert.equal(await js("reviewReads"),failedRead);
      assert.deepEqual(await js(view),committed,"Atomic comparison after read "+failedRead+" fails");
      assert.deepEqual(await js(snapshot),held);
      assert.equal(await js("fetch(el('selectedjson').href).then(r=>r.json()).then(s=>s.sections[0].text)"),"Bản chỉnh sửa thứ hai.");
      assert.equal(await js("fetch(el('selectedtxt').href).then(r=>r.text())"),"Bản chỉnh sửa thứ hai.\n\nDòng sông vẫn yên.\n");
    }
    await js("reviewReadFailure=0;reviewCalls=[]");
    const before=await js("api('studio_summary')");
    await js("showWorkspace('production');window.confirm=()=>true;el('handoffCreate').click()");
    await ready("el('handoffStatus').textContent.includes('Đã lưu gói')");
    assert.equal(await js("studioSummary.handed_off"),before.handed_off+1);
    assert.equal(await js("Number(document.querySelectorAll('#overviewMetrics strong')[4].textContent)"),before.handed_off+1);
    assert.deepEqual(await js(snapshot),held);
    assert.deepEqual(await js(view),committed);
    // A successful write stays successful when its independent summary refresh fails.
    await js("document.querySelector('#handoffForm button').click()");await ready("handoffPreviewRequest!==null");
    await js("reviewFailAction='studio_summary';el('handoffCreate').click()");await ready("el('handoffStatus').textContent.includes('Đã lưu gói')");
    await js("showWorkspace('overview')");await ready("!el('overviewSummaryStatus').hidden");
    assert.equal(await js("el('overviewSummaryStatus').textContent.includes('chưa cập nhật') && el('overviewSummaryStatus').textContent.includes('đã cũ')"),true);
    assert.deepEqual(await js(snapshot),held);
    await js("reviewFailAction=null;showWorkspace('overview')");await ready("el('overviewSummaryStatus').hidden");
    assert.equal(await js("studioSummary.packages"),before.packages+2);
    // Source saves update only the production summary and retain other drafts/previews.
    await js("showWorkspace('production');document.querySelector('#handoffForm button').click()");await ready("handoffPreviewRequest!==null");
    const handoffToken=await js("handoffPreviewRequest.token");
    await js("showWorkspace('sources');el('sourceSelection').open=true;document.querySelector('#sourceContextForm button').click()");
    await ready("el('message').textContent.includes('Đã ghim bộ phiên bản nguồn')");
    assert.equal(await js("JSON.parse(el('productionSourceStatusTechnical').querySelector('pre').textContent).selection_revision===2&&document.querySelector('#productionSummary .input-summary').textContent.includes('Đã ghim')"),true);
    assert.equal(await js("handoffPreviewRequest.token"),handoffToken);
    assert.deepEqual(await js(snapshot),held);
    await js("reviewFailAction='source_state';document.querySelector('#sourceContextForm button').click()");
    await ready("el('message').textContent.includes('Tóm tắt thử nghiệm không tải được')");
    assert.equal(await js("document.querySelector('#productionSummary .input-summary').textContent.includes('chưa cập nhật')"),true);
    assert.deepEqual(await js(snapshot),held);
    await js("reviewFailAction=null;showWorkspace('production')");
    await ready("JSON.parse(el('productionSourceStatusTechnical').querySelector('pre').textContent).selection_revision===3&&document.querySelector('#productionSummary .input-summary').textContent.includes('Đã ghim')");
    assert.equal(await js("handoffPreviewRequest.token"),handoffToken);
    assert.deepEqual(await js(snapshot),held);
    assert.deepEqual(await js("reviewCalls.filter(a=>['library','stories','seasons','history','read','studio_info'].includes(a))"),[],"No episode reconstruction to refresh summaries");
    assert.deepEqual(await js(view),committed);
    // Restore uses the committed comparison even if a control has a pending value.
    await js("showWorkspace('script');el('prior').value="+fixture.first+";el('restore').click()");
    await ready("el('message').textContent.includes('Đã lưu bản mới')&&JSON.parse(el('messageTechnical').querySelector('pre').textContent).version===library.history[0].id");
    assert.equal(await js("library.history[0].restored"),fixture.second);
    assert.equal(await js("library.current.script.sections[0].text"),"Bản chỉnh sửa thứ hai.");
    assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),fixture.first);
    assert.equal(await js("api('history',{episode:reviewFixture.other}).then(r=>r.length)"),0);
  } finally {await js("window.fetch=window.reviewFetchBase");}
  console.log("Studio review regressions passed: selective fresh/stale summaries preserve cross-workspace drafts, files and previews; first/second comparison-read rollback; committed exports and restore target.");
}
