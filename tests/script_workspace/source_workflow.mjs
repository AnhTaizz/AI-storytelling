import assert from "node:assert/strict";
import {readFile,mkdir,readdir} from "node:fs/promises";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import path from "node:path";

export async function sourceWorkflow({js,ready,choose,screenshot,send,tmp,python}) {
  await js("el('stories').value='ben-song';el('stories').dispatchEvent(new Event('change'))");
  await ready("library.story==='ben-song'");
  await js("el('sourcePanel').open=true;el('sourceTitle').value='Bản Web minh họa';el('sourceLanguage').value='ko';el('sourceEdition').value='Web 2026';el('sourceReference').value='Synthetic local source';document.querySelector('#sourceCollectionForm button').click()");
  await ready("sourceCollection !== null");
  const collection=await js("sourceCollection"),savedScript=await js("library.history[0].id");
  const pin=await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version");
  const originals=["제1장\r\n\r\n안은 집으로 돌아왔다.\r\n","제2장\n\n강가에 불빛이 보였다.\n","제3장\n\n미래의 비밀.\n"];
  for(let n=1;n<=3;n++) {
    await choose("#sourceFiles","chapter_"+n+".txt",originals[n-1]);
    await js("document.querySelector('#sourceImport button').click()");
    await ready("sourcePreviewRequest !== null");
    assert.equal(await js("el('sourcePreview').textContent.includes('Chương '+"+n+")"),true);
    await js("el('sourceApply').click()");
    await ready("sourceState.revisions.length === "+n);
  }
  const count=await js("sourceState.revisions.length");
  await js("document.querySelector('#sourceImport button').click()");
  await ready("sourcePreviewRequest !== null");
  assert.equal(await js("el('sourcePreview').textContent.includes('Đã có, giữ nguyên')"),true);
  await js("el('sourceApply').click()");
  await ready("sourcePreviewRequest === null");
  assert.equal(await js("sourceState.revisions.length"),count);
  await js("el('sourceChapter').value=1;el('sourceChapter').dispatchEvent(new Event('change'))");
  await ready("sourceRead?.chapter === 1");
  const originalRevision=await js("sourceRevision");
  assert.equal(await js("el('sourceReader').textContent.includes('[1.1]')"),true);
  assert.equal(await js("el('sourceReader').textContent.includes('안은 집으로 돌아왔다.')"),true);
  await js("el('sourceScriptVersion').value="+savedScript+";el('sourceScriptVersion').dispatchEvent(new Event('change'))");
  await ready("sourceScript?.version === "+savedScript);
  await js("el('sourcePassage').selectedIndex=1;el('sourceLinkNotes').value='Tham chiếu thủ công, cần đọc lại';document.querySelector('#sourceLinkForm button').click()");
  await ready("el('sourceLinks').textContent.includes('Đúng phiên bản đang đọc')");
  const currentIds=await js("[...document.querySelectorAll('#sourceContextRows select')].filter(s=>['1','2'].includes(s.dataset.chapter)).map(s=>{s.selectedIndex=1;return Number(s.value)})");
  await js("document.querySelector('#sourceContextForm button').click()");
  await ready("sourceState.selection?.current.length === 2");
  const selected=await js("JSON.stringify(sourceState.selection)");
  await choose("#sourceFiles","chapter_1.txt","제1장\n\n수정된 자료.\n");
  await js("document.querySelector('#sourceImport button').click()");
  await ready("sourcePreviewRequest !== null");
  assert.equal(await js("el('sourcePreview').textContent.includes('Tạo phiên bản mới')"),true);
  await js("el('sourcePreview').scrollIntoView({block:'center'})");
  await screenshot("source-import");
  await js("el('sourceApply').click()");
  await ready("sourceState.revisions.length === 4");
  assert.equal(await js("JSON.stringify(sourceState.selection)"),selected);
  const latest=await js("sourceState.revisions.find(r=>r.chapter===1).id");
  await js("el('sourceRevision').value="+latest+";el('sourceRevision').dispatchEvent(new Event('change'))");
  await ready("sourceRevision === "+latest);
  assert.equal(await js("el('sourceLinks').textContent.includes('Khác phiên bản đang đọc')"),true);
  await js("el('sourceRevision').value="+originalRevision+";el('sourceRevision').dispatchEvent(new Event('change'))");
  await ready("sourceRevision === "+originalRevision);
  await js("document.querySelector('.sourceReading').scrollIntoView({block:'start'})");
  await screenshot("source-reader");
  await js("el('sourceQuery').value='돌아왔다';document.querySelector('#sourceSearchForm button').click()");
  await ready("el('sourceSearchResults').textContent.includes('1 đoạn khớp')");
  // Reader failure restores committed revision while preserving all drafts.
  await js("{const box=document.querySelector('#sections textarea');box.value='Lời dẫn nguồn chưa lưu';box.dispatchEvent(new Event('input',{bubbles:true}));el('sourceLinkNotes').value='Ghi chú nguồn chưa lưu';el('sourceLinkNotes').dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>true;const original=window.fetch;window.fetch=(url,init)=>{if(url==='/api/source_read'){window.fetch=original;return Promise.resolve(Response.json({error:'Không tải được bản nguồn'},{status:503}));}return original(url,init);};el('sourceRevision').value="+latest+";el('sourceRevision').dispatchEvent(new Event('change'));}");
  await ready("el('message').textContent==='Không tải được bản nguồn'");
  assert.deepEqual(await js("[sourceRevision,Number(el('sourceRevision').value),el('sourceLinkNotes').value,document.querySelector('#sections textarea').value]"),
    [originalRevision,originalRevision,"Ghi chú nguồn chưa lưu","Lời dẫn nguồn chưa lưu"]);
  await js("window.confirm=()=>false;el('stories').value='suoi';el('stories').dispatchEvent(new Event('change'))");
  await ready("el('stories').value==='ben-song'");
  assert.equal(await js("library.dirty"),true);
  await js("{window.confirm=()=>true;const original=window.fetch;window.fetch=(url,init)=>{if(url==='/api/source_state'){window.fetch=original;return Promise.resolve(Response.json({error:'Không tải thư viện nguồn'},{status:503}));}return original(url,init);};el('stories').value='suoi';el('stories').dispatchEvent(new Event('change'));}");
  await ready("el('message').textContent==='Không tải thư viện nguồn'");
  assert.deepEqual(await js("[library.story,sourceCollection,document.querySelector('#sections textarea').value]"),["ben-song",collection,"Lời dẫn nguồn chưa lưu"]);
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:tmp});
  await js("el('sourceOriginal').click()");
  let original;
  for(let n=0;n<100;n++) {try {original=await readFile(path.join(tmp,'original-'+originalRevision+'.txt'));break;}catch {await new Promise(r=>setTimeout(r,100));}}
  assert.equal(original.toString('utf8'),originals[0]);
  await js("el('sourceIncludeGlossary').checked=true;el('sourceExport').click()");
  await ready("el('message').textContent.includes('Đã xuất đúng bộ nguồn đã ghim')");
  const episode=await js("library.episode"),filename=path.join(tmp,'context-episode-'+episode+'.zip');
  let archive;
  for(let n=0;n<100;n++) {try {archive=await readFile(filename);break;}catch {await new Promise(r=>setTimeout(r,100));}}
  assert.ok(archive?.length>0);
  const checked=spawnSync(python,["-c",[
    "import sys,zipfile,json,hashlib",
    "z=zipfile.ZipFile(sys.argv[1])", "m=json.loads(z.read('manifest.json'))",
    "assert all(hashlib.sha256(z.read(n)).hexdigest()==v['sha256'] and len(z.read(n))==v['bytes'] for n,v in m['files'].items())",
    "assert [d['revision'] for d in m['documents']]==json.loads(sys.argv[2])",
    "assert '미래의 비밀' not in z.read('current.txt').decode()",
    "assert '수정된 자료' not in z.read('current.txt').decode()",
    "assert '안은 집으로 돌아왔다.' in z.read('current.txt').decode()",
    "assert 'history.txt' not in z.namelist()",
    "assert json.loads(z.read('glossary.json'))['through_chapter']==2"
  ].join("\n"),filename,JSON.stringify(currentIds)],{windowsHide:true,encoding:"utf8"});
  assert.equal(checked.status,0,checked.stderr);
  assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),pin);
  await js("el('sourceContextForm').scrollIntoView({block:'start'})");
  await screenshot("source-context");
  await sourceReviewWorkflow({js,ready,choose,send,tmp,python,collection,latest});
  console.log("Source browser workflow passed");
}

async function sourceReviewWorkflow({js,ready,choose,send,tmp,python,collection,latest}) {
  const draft=await js("document.querySelector('#sections textarea').value");
  const checkReset=async()=>{
    assert.deepEqual(await js("[sourceChapter,sourceRevision,sourceRead,sourceScript,sourcePreviewRequest,sourceChoices.size]"),[null,null,null,null,null,0]);
    assert.deepEqual(await js("['sourceReader','sourceScript','sourcePreview','sourceSearchResults','sourceUploadRows','sourceLinks','sourcePassage','sourceSection'].map(id=>el(id).childElementCount)"),Array(8).fill(0));
    assert.deepEqual(await js("['sourceFiles','sourceFolder','sourceManifest'].map(id=>el(id).files.length)"),[0,0,0]);
    assert.deepEqual(await js("[el('sourceQuery').value,el('sourceLinkNotes').value,el('sourceLayout').value,el('sourceApply').disabled,el('sourceLinkSave').disabled,el('sourceScriptVersion').value]"),["","","keep",true,true,""]);
    assert.equal(await js("document.querySelector('#sections textarea').value"),draft);
    assert.equal(await js("library.scriptDirty"),true);
  };
  // New collection cancellation keeps the old reader, drafts and valid preview.
  await choose("#sourceFiles","chapter_9.txt","Unapplied source A");
  const manifest={contract_version:"LIGHT_NOVEL_INGESTION/v0",story_id:await js("library.story"),
    stream_id:await js("sourceState.collections.find(c=>c.id===sourceCollection).stream"),source_language:"ko",
    documents:[{document_id:"review-doc-9",order:9,path:"chapter_9.txt",expected_sha256:createHash("sha256").update("Unapplied source A").digest("hex")}]};
  await choose("#sourceManifest","review-manifest.json",JSON.stringify(manifest));
  await js("el('sourceLayout').value='lines';document.querySelector('#sourceImport button').click()");
  await ready("sourcePreviewRequest !== null");
  const tokenA=await js("sourcePreviewRequest.token");
  await js("window.confirm=()=>false;el('newSourceCollection').click()");
  await ready("sourceCollection==='"+collection+"'");
  assert.equal(await js("sourcePreviewRequest.token"),tokenA);
  await js("window.confirm=()=>true;el('newSourceCollection').click()");
  await ready("sourceCollection===null");
  await checkReset();
  await js("el('sourceTitle').value='Bộ nguồn B';el('sourceLanguage').value='ko';document.querySelector('#sourceCollectionForm button').click()");
  await ready("sourceCollection!==null && sourceCollection!=='"+collection+"'");
  const other=await js("sourceCollection");
  await checkReset();
  await choose("#sourceFiles","chapter_1.txt","Collection B only");
  await js("document.querySelector('#sourceImport button').click()");
  await ready("sourcePreviewRequest?.collection==='"+other+"'");
  await js("el('sourceApply').click()");
  await ready("collectionRevisions().length===1 && sourcePreviewRequest===null");
  await js("el('sourceChapter').value=1;el('sourceChapter').dispatchEvent(new Event('change'))");
  await ready("sourceRead?.chapter===1");
  assert.equal(await js("el('sourceReader').textContent.includes('Collection B only')"),true);
  const otherRevision=await js("sourceRevision");
  await js("el('sourceQuery').value='Collection';document.querySelector('#sourceSearchForm button').click()");
  await ready("el('sourceSearchResults').querySelector('button') !== null");
  await choose("#sourceFiles","chapter_2.txt","Unapplied source B");
  await js("document.querySelector('#sourceImport button').click()");
  await ready("sourcePreviewRequest !== null");
  const tokenB=await js("sourcePreviewRequest.token");
  await js("el('sourceLinkNotes').value='B chưa lưu';el('sourceLinkNotes').dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>false;el('sourceCollection').value='"+collection+"';el('sourceCollection').dispatchEvent(new Event('change'))");
  await ready("el('sourceCollection').value==='"+other+"'");
  assert.equal(await js("sourcePreviewRequest.token"),tokenB);
  await js("{window.confirm=()=>true;const fetchBefore=window.fetch;window.fetch=(url,init)=>{if(url==='/api/source_state'){window.fetch=fetchBefore;return Promise.resolve(Response.json({error:'Lỗi đổi bộ nguồn'},{status:503}));}return fetchBefore(url,init);};el('sourceCollection').value='"+collection+"';el('sourceCollection').dispatchEvent(new Event('change'));}");
  await ready("el('message').textContent==='Lỗi đổi bộ nguồn'");
  assert.deepEqual(await js("[sourceCollection,sourceRevision,sourcePreviewRequest.token,el('sourceLinkNotes').value]"),[other,otherRevision,tokenB,"B chưa lưu"]);
  await js("el('sourceCollection').value='"+collection+"';el('sourceCollection').dispatchEvent(new Event('change'))");
  await ready("sourceCollection==='"+collection+"'");
  await checkReset();
  assert.equal(await js("sourceState.revisions.some(r=>r.chapter===9)"),false);
  // A second client updates the pin. A metadata refresh must not advance the
  // expected export revision while the displayed saved pin stays unchanged.
  const staleDir=path.join(tmp,"stale-export");await mkdir(staleDir);
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:staleDir});
  const oldPin=await js("el('sourceContextStatus').textContent"),expected=await js("sourceDisplayedSelectionRevision");
  await js("el('sourceContextRows').querySelector('select[data-chapter=\"1\"]').value="+latest+";el('sourceContextForm').dispatchEvent(new Event('input',{bubbles:true}))");
  await js("api('source_select',sourceData({expected:"+expected+",selection:{collection:sourceCollection,current:["+latest+",sourceState.selection.current[1]],history:[]}}))");
  await js("el('sourceTitle').value='Nguồn A sửa tên';document.querySelector('#sourceCollectionForm button').click()");
  await ready("sourceState.selection_revision === "+(expected+1));
  assert.equal(await js("sourceDisplayedSelectionRevision"),expected);
  assert.equal(await js("el('sourceContextStatus').textContent"),oldPin);
  await js("el('sourceExport').click()");
  await ready("el('message').textContent.includes('Tải lại thư viện nguồn trước khi xuất')");
  assert.deepEqual(await readdir(staleDir),[]);
  assert.equal(await js("document.querySelector('#sections textarea').value"),draft);
  assert.equal(await js("library.formDirty.has('sourceContextForm')"),true);
  for(const id of [other,collection]) {
    await js("el('sourceCollection').value='"+id+"';el('sourceCollection').dispatchEvent(new Event('change'))");
    await ready("sourceCollection==='"+id+"'");
  }
  assert.equal(await js("sourceDisplayedSelectionRevision"),expected+1);
  await js("el('sourceExport').click()");
  await ready("el('message').textContent.includes('Đã xuất đúng bộ nguồn đã ghim')");
  const episode=await js("library.episode"),filename=path.join(staleDir,'context-episode-'+episode+'.zip');
  for(let n=0;n<100;n++) {try {await readFile(filename);break;}catch {await new Promise(r=>setTimeout(r,100));}}
  const downloaded=spawnSync(python,["-c","import sys,zipfile,json; m=json.loads(zipfile.ZipFile(sys.argv[1]).read('manifest.json')); assert m['selection_revision']==int(sys.argv[2]); assert m['documents'][0]['revision']==int(sys.argv[3])",filename,String(expected+1),String(latest)],{windowsHide:true,encoding:"utf8"});
  assert.equal(downloaded.status,0,downloaded.stderr);
  // Known historical/current chapters can be linked. Future/unknown scope is
  // readable but cannot be saved as a new reference through UI or backend.
  await js("(async()=>{await api('catalog',{story_id:library.story,season:library.season,episodes:[{episode:91,chapters:[2,3]},{episode:92}]});for(const row of (await api('library')).filter(r=>r.story===library.story && r.season===library.season && r.number>=91)){await api('import',{episode:row.id,parent:null,kind:'external',filename:'Scope.txt',bytes:btoa('Saved synthetic narration')});}await reloadLibrary(library.story,library.season,(await api('library')).find(r=>r.story===library.story && r.season===library.season && r.number===91).id);})()");
  await ready("library.rows.find(r=>r.id===library.episode).number===91");
  await js("el('sourceScriptVersion').selectedIndex=1;el('sourceScriptVersion').dispatchEvent(new Event('change'))");
  await ready("sourceScript!==null");
  for(const [chapter,label] of [[1,"Lịch sử"],[2,"Hiện tại"]]) {
    await js("el('sourceChapter').value="+chapter+";el('sourceChapter').dispatchEvent(new Event('change'))");
    await ready("sourceRead?.chapter==="+chapter);
    assert.equal(await js("el('sourceLinkScope').textContent.includes('"+label+"')"),true);
    assert.equal(await js("el('sourceLinkSave').disabled"),false);
    await js("el('sourceLinkSave').click()");
    await ready("el('message').textContent.includes('Đã ghi tham chiếu thủ công')");
  }
  await js("api('source_preview',sourceData({layout:'keep',files:[{path:'chapter_4.txt',order:4,bytes:btoa('Future source')}]})).then(p=>api('source_apply',sourceData({layout:'keep',files:[{path:'chapter_4.txt',order:4,bytes:btoa('Future source')}],token:p.token}))).then(async()=>{sourceState=await api('source_state',sourceData());renderSourceNavigation();})");
  await js("el('sourceChapter').value=4;el('sourceChapter').dispatchEvent(new Event('change'))");
  await ready("sourceRead?.chapter===4");
  assert.equal(await js("el('sourceLinkScope').textContent.includes('Tương lai') && el('sourceLinkSave').disabled"),true);
  const rejected=await js("api('source_link',sourceData({revision:sourceRevision,script_version:sourceScript.version,section:'B1',passage:sourceRead.passages[0].id})).then(()=>'',err=>err.message)");
  assert.ok(rejected.includes("tương lai"));
  await js("el('episodes').value=library.rows.find(r=>r.story===library.story && r.season===library.season && r.number===92).id;el('episodes').dispatchEvent(new Event('change'))");
  await ready("library.rows.find(r=>r.id===library.episode).number===92");
  await js("el('sourceScriptVersion').selectedIndex=1;el('sourceScriptVersion').dispatchEvent(new Event('change'))");
  await ready("sourceScript!==null");
  await js("el('sourceChapter').value=1;el('sourceChapter').dispatchEvent(new Event('change'))");
  await ready("sourceRead?.chapter===1");
  assert.equal(await js("el('sourceLinkScope').textContent.includes('Chưa xác minh') && el('sourceLinkSave').disabled"),true);
  assert.ok((await js("api('source_link',sourceData({revision:sourceRevision,script_version:sourceScript.version,section:'B1',passage:sourceRead.passages[0].id})).then(()=>'',err=>err.message)")).includes("chưa xác minh"));
  await js("library.rows.find(r=>r.id===library.episode).chapters='unknown';renderSourceLinkScope()");
  assert.equal(await js("el('sourceLinkScope').textContent.includes('Chưa xác minh') && el('sourceLinkSave').disabled"),true);
  await js("library.rows.find(r=>r.id===library.episode).chapters=''");
  console.log("Source review F1-F3 browser regressions passed");
}
