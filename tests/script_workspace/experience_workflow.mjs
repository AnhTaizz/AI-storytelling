import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import path from 'node:path';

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
