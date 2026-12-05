import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {spawnSync} from "node:child_process";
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
  console.log("Source browser workflow passed");
}
