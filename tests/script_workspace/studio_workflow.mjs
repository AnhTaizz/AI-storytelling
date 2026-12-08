import assert from "node:assert/strict";
import {mkdir,writeFile} from "node:fs/promises";
import path from "node:path";
import {spawnSync} from "node:child_process";

export async function studioWorkflow({js,ready,send,choose,python,output}) {
  async function click(selector) {
    const rect=await js(`(()=>{const n=document.querySelector(${JSON.stringify(selector)});if(!n)return null;n.scrollIntoView({block:'center',inline:'nearest'});const r=n.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height,hit:hit && (hit===n || n.contains(hit)),obscured:hit?.outerHTML.slice(0,180)};})()`);
    assert.ok(rect?.w>0 && rect.h>0,"Visible control: "+selector);
    assert.ok(rect.hit,"Unobscured control: "+selector+" "+JSON.stringify(rect));
    await send("Input.dispatchMouseEvent",{type:"mousePressed",x:rect.x,y:rect.y,button:"left",clickCount:1});
    await send("Input.dispatchMouseEvent",{type:"mouseReleased",x:rect.x,y:rect.y,button:"left",clickCount:1});
  }
  async function page(name) {await click('[data-workspace="'+name+'"]');await ready('studioPage==='+JSON.stringify(name));}
  async function shot(name) {
    if(!output)return;
    await mkdir(output,{recursive:true});const {data}=await send("Page.captureScreenshot",{format:"png"});
    await writeFile(path.join(output,name+".png"),Buffer.from(data,"base64"));
  }
  await js("window.confirm=()=>true;reloadLibrary()");
  await ready("studioInfo?.schema===8");
  await send("Emulation.setDeviceMetricsOverride",{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
  await page("overview");
  assert.equal(await js("document.querySelectorAll('#overviewMetrics .metric').length"),6);
  assert.equal(await js("Number(document.querySelector('#overviewMetrics strong').textContent)===studioSummary.stories"),true);
  await shot("studio-overview-1920");
  await click("#recentWork button");await ready("studioPage==='script'");
  const script={title_idea:"Một buổi chiều bên sông · lời dẫn dài",sections:Array.from({length:48},(_,i)=>({beat_id:"B"+(i+1),text:("Chiều nay An trở về bến sông và kể lại chuyện ngày cũ. ").repeat(18)}))};
  await js("el('scriptImportBox').open=true");
  await choose("#file","Lời dẫn dài.json",JSON.stringify(script));await click("#upload button");
  await ready("document.querySelectorAll('#sections textarea').length===48");
  await js("el('speed').value=220;el('speed').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  assert.equal(await js("library.current.seconds>=1800 && library.current.seconds<=3600"),true);
  const episode=await js("library.episode"),pin=await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version");
  await page("sources");
  await js("el('sourceMetadata').open=true;el('sourceNotes').value='Ghi chú nguồn chưa lưu';el('sourceNotes').dispatchEvent(new Event('input',{bubbles:true}));el('sourceImport').closest('details').open=true");
  await choose("#sourceFiles","chapter_004.txt","Chương bốn tổng hợp.\n\nNguồn để kiểm tra bản xem trước.");
  await click("#sourceImport button");await ready("sourcePreviewRequest!==null");
  await page("characters");
  await js("el('characterTools').open=true;el('characterImport').closest('details').open=true");
  await choose("#characterFile","Nhân vật tổng hợp.json",JSON.stringify({format:"STORY_GLOSSARY/v0",characters:[{display:"Lan",first_chapter:1,known_through:2}]}));
  await js("el('characterReference').value='Nguồn thử nghiệm';el('importThrough').value=2");
  await click("#characterImport button");await ready("importRequest!==null");
  await page("production");await click("#handoffForm button");await ready("handoffPreviewRequest!==null");
  await js("for(const [id,value] of [['description','Mô tả chưa lưu'],['char_notes','Nhân vật chưa lưu'],['episodeNotes','Tập chưa lưu'],['productionNotes','Sản xuất chưa lưu'],['sourceLinkNotes','Liên kết chưa lưu']]){el(id).value=value;el(id).dispatchEvent(new Event('input',{bubbles:true}));}const t=document.querySelector('#sections textarea');t.value='Lời dẫn đang sửa, phải giữ đúng tập.';t.dispatchEvent(new Event('input',{bubbles:true}));");
  const snapshot="[library.story,library.season,library.episode,el('stories').value,el('seasons').value,el('episodes').value,document.querySelector('#sections textarea').value,...['description','char_notes','episodeNotes','productionNotes','sourceLinkNotes','sourceNotes'].map(id=>el(id).value),el('sourceFiles').files[0]?.name,sourcePreviewRequest?.token,importRequest?.token,handoffPreviewRequest?.token]";
  const held=await js(snapshot);
  for(const name of ["overview","library","script","sources","characters","production","settings","script"]) {
    await page(name);assert.deepEqual(await js(snapshot),held,"Drafts across "+name);
    assert.equal(await js("document.querySelectorAll('.workspace:not([hidden])').length"),1);
  }
  const other=await js("library.rows.find(r=>r.story===library.story && r.season===library.season && r.id!==library.episode).id");
  const otherHistory=await js("api('history',{episode:"+other+"}).then(r=>r.length)");
  await js("window.confirm=()=>false;el('episodes').value="+other+";el('episodes').dispatchEvent(new Event('change'))");
  await ready("Number(el('episodes').value)===library.episode");assert.deepEqual(await js(snapshot),held);
  for(const endpoint of ["history","studio_summary"]) {
    await js("window.confirm=()=>true;window.savedStudioFetch=window.fetch;window.fetch=(url,opts)=>String(url)==='/api/"+endpoint+"'?Promise.resolve(new Response(JSON.stringify({error:'Điều hướng thử nghiệm thất bại'}),{status:503})):window.savedStudioFetch(url,opts);el('episodes').value="+other+";el('episodes').dispatchEvent(new Event('change'))");
    await ready("el('message').textContent==='Điều hướng thử nghiệm thất bại'");
    assert.deepEqual(await js(snapshot),held,"Failed request retains all drafts: "+endpoint);
    await js("window.fetch=window.savedStudioFetch");
  }
  await click("#save");await ready("!library.scriptDirty");
  assert.equal(await js("api('history',{episode:"+other+"}).then(r=>r.length)"),otherHistory);
  assert.equal(await js("api('read',{episode:"+episode+",version:library.history[0].id}).then(r=>r.script.sections[0].text)"),"Lời dẫn đang sửa, phải giữ đúng tập.");
  assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),pin);
  await click("#versions");await ready("!el('history').hidden");
  assert.equal(await js("fetch(el('selectedjson').href).then(r=>r.json()).then(s=>s.sections.length)"),48);
  await click("#write");
  // Add a long synthetic source revision; the saved episode selection must not move.
  const selected=await js("JSON.stringify(sourceState.selection)");
  const sourceBytes=Buffer.from(Array.from({length:100},(_,i)=>"Đoạn nguồn "+i+". "+"Dòng sông yên tĩnh. ".repeat(8)).join("\n\n")).toString("base64");
  await js("(async()=>{const req=sourceData({layout:'keep',files:[{path:'chapter_001.txt',order:1,bytes:'"+sourceBytes+"'}]});const p=await api('source_preview',req);await api('source_apply',{...req,token:p.token});await reloadLibrary();})()");
  assert.equal(await js("JSON.stringify(sourceState.selection)"),selected);
  await page("script");await click("#compareSource");
  await js("el('sourceChapter').value=1;el('sourceChapter').dispatchEvent(new Event('change'))");
  await ready("sourceRead?.passages.length===100");
  assert.equal(await js("JSON.stringify(sourceState.selection)"),selected);
  await send("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
  await click("#sectionOutline button:last-child");
  assert.equal(await js("document.activeElement===document.querySelector('#narration-47 textarea') && el('scriptScroller').scrollTop>0"),true);
  const sourceScroll=await js("el('sourceReader').scrollTop");
  await js("el('scriptScroller').scrollTop=300");assert.equal(await js("el('sourceReader').scrollTop"),sourceScroll);
  await js("el('sourceReader').scrollTop=250");assert.equal(await js("el('scriptScroller').scrollTop"),300);
  await js("el('scriptScroller').scrollTop=0;el('sectionOutline').scrollTop=0;window.scrollTo(0,0)");await shot("studio-editor-1366");
  await click("#focusMode");assert.equal(await js("document.body.classList.contains('focus-mode')"),true);
  await send("Input.dispatchKeyEvent",{type:"keyDown",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
  await send("Input.dispatchKeyEvent",{type:"keyUp",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
  assert.equal(await js("document.body.classList.contains('focus-mode')"),false);
  await page("settings");
  await page("library");await click("#listView");
  assert.equal(await js("el('storyCards').classList.contains('compact-list')"),true);
  const cover=spawnSync(python,["-c",[
    "from PIL import Image,ImageDraw,ImageFont;import io,sys",
    "im=Image.new('RGB',(180,260),'#464575');d=ImageDraw.Draw(im)",
    "d.ellipse((112,20,150,58),fill='#ded4ae');d.polygon([(0,140),(180,100),(180,260),(0,260)],fill='#243d4b')",
    "d.polygon([(0,180),(180,145),(180,162),(0,197)],fill='#809999')",
    "font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',19);d.text((18,65),'BẾN SÔNG',font=font,fill='#ffffff')",
    "b=io.BytesIO();im.save(b,format='PNG');sys.stdout.buffer.write(b.getvalue())"
  ].join("\n")],{windowsHide:true});
  assert.equal(cover.status,0,cover.stderr.toString());
  await choose("#coverFile","Bìa tổng hợp.png",cover.stdout);
  await ready("document.querySelector('#storyCards img')?.complete && document.querySelector('#storyCards img')?.naturalWidth===180");
  await click("#gridView");await page("settings");
  await js("el('theme').value='dark';el('theme').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  await js("el('compactSidebar').checked=true;el('compactSidebar').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  await js("el('speed').value=180;el('speed').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  assert.equal(await js("document.documentElement.dataset.theme==='dark' && document.body.classList.contains('compact-sidebar') && speed===180"),true);
  await shot("studio-settings-dark");
  // Page.reload returns before navigation: never satisfy readiness with the old page.
  await js("window.studioReloadMarker=true");await send("Page.reload");
  await ready("window.studioReloadMarker===undefined && document.readyState==='complete' && studioInfo?.schema===8 && library.current");
  assert.equal(await js("document.documentElement.dataset.theme==='dark' && document.body.classList.contains('compact-sidebar') && el('speed').value==='180'"),true);
  assert.equal(await js("studioInfo.database.endsWith('shared library.sqlite3')"),true);
  await js("el('theme').value='light';el('theme').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  await js("el('compactSidebar').checked=false;el('compactSidebar').dispatchEvent(new Event('change'))");await ready("!document.querySelector('main').inert");
  for(const [width,height,mobile] of [[1920,1080,false],[1366,768,false],[390,844,true]]) {
    await send("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile});
    for(const name of ["overview","library","script","sources","characters","production","settings"]) {
      await page(name);
      const dimensions=await js("[document.documentElement.scrollWidth,innerWidth]");
      assert.ok(dimensions[0]<=dimensions[1]+1,"No horizontal overflow: "+name+" at "+width+" ("+dimensions+")");
      if(width===1366 && ["library","characters","production"].includes(name))await shot("studio-"+name+"-1366");
    }
    if(mobile){await page("script");await shot("studio-mobile-390");}
  }
  await send("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
  await js("document.querySelector('[data-workspace=overview]').focus()");
  for(const type of ["keyDown","keyUp"])await send("Input.dispatchKeyEvent",{type,key:"Tab",code:"Tab",windowsVirtualKeyCode:9});
  assert.equal(await js("document.activeElement.dataset.workspace==='library' && getComputedStyle(document.activeElement).outlineStyle!=='none'"),true);
  console.log("Studio acceptance passed: seven workspaces; local cover/grid/list; drafts/previews; cancelled/failed navigation; exact write target; 48-section 30–60-minute script; independent scrolling; persistent preferences; keyboard focus; 1920/1366/390 overflow checks.");
}
