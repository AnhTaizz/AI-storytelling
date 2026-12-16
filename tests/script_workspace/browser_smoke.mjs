/* Optional Windows browser acceptance run. Uses Node 22+ and installed Edge. */
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtemp, mkdir, readFile, writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import path from "node:path";
import {once} from "node:events";
import {setTimeout as pause} from "node:timers/promises";
import {characterWorkflow} from "./character_workflow.mjs";
import {sourceWorkflow} from "./source_workflow.mjs";
import {handoffWorkflow} from "./handoff_workflow.mjs";
import {studioWorkflow} from "./studio_workflow.mjs";
import {batchReviewWorkflow} from "./batch_review_workflow.mjs";
import {batchWorkflow} from "./batch_workflow.mjs";
import {studioConsistencyWorkflow} from "./studio_consistency_workflow.mjs";
import {workbenchWorkflow} from "./workbench_workflow.mjs";
import {workbenchReviewWorkflow} from "./workbench_review_workflow.mjs";
import {intelligenceWorkflow} from "./intelligence_workflow.mjs";
import {qualityWorkflow,qualityReviewWorkflow} from "./quality_workflow.mjs";
import {releaseWorkflow} from "./release_workflow.mjs";
import {experienceWorkflow,identityWorkflow} from "./experience_workflow.mjs";

const tmp = await mkdtemp(path.join(tmpdir(), "script-desk-"));
const python = process.env.WORKSPACE_PYTHON || "python";
const releaseRoot=process.env.WORKSPACE_RELEASE_ROOT;
if(releaseRoot && process.env.WORKSPACE_MIGRATION)throw Error('Choose RC journey or legacy migration mode, not both.');
if(releaseRoot){await mkdir(releaseRoot,{recursive:false});}
const database=path.join(releaseRoot||tmp,"shared library.sqlite3");
const migration = process.env.WORKSPACE_MIGRATION;
const migrating = ["1","2","3","4","5","6","7"].includes(migration);
if (migrating) {
  const seed = spawnSync(python, ["-c", [
    "import sqlite3,sys,json",
    "from tools.script_workspace.schema import VERSIONS",
    "db=sqlite3.connect(sys.argv[1])",
    "db.execute('CREATE TABLE episodes(id INTEGER PRIMARY KEY, story TEXT NOT NULL, number INTEGER NOT NULL, chapters TEXT NOT NULL, UNIQUE(story,number))')",
    "db.execute(VERSIONS)",
    "db.execute(\"INSERT INTO episodes VALUES(77,'legacy',1,'1-3')\")",
    "script=json.dumps(dict(title_idea='Legacy',sections=[dict(beat_id='B1',text='Legacy narration')]))",
    "db.execute(\"INSERT INTO versions(id,episode,kind,original,script) VALUES(88,77,'external',?,?)\",(b'original',script))",
    "db.commit()", "db.close()"
  ].join("\n"),path.join(tmp,"shared library.sqlite3")], {windowsHide:true});
  assert.equal(seed.status,0,seed.stderr.toString());
  if (["2","3","4","5","6","7"].includes(migration)) {
    const upgrade = spawnSync(python,["-c",[
      "import sqlite3,sys,json",
      "from pathlib import Path",
      "from tools.script_workspace.workspace import Workspace",
      "w=Workspace(Path(sys.argv[1]),migrate=True)",
      "w.execute('production',dict(episode=77,version=88,review='done',notes='Retained production'))",
      "w.execute('character_save',dict(story='legacy',revision=0,character=dict(display='Retained character',first_chapter=1,known_through=1,pronunciation=dict(hint='Retained hint',confirmed=True))))",
      "if sys.argv[2] in ('4','5','6','7'):",
      "    col=w.execute('source_collection',dict(story='legacy',title='Retained source',language='en'))['collection']",
      "    req=dict(story='legacy',collection=col,files=[dict(path='chapter_1.txt',order=1,bytes='TGVnYWN5IHNvdXJjZQ==')],layout='keep')",
      "    preview=w.execute('source_preview',req)",
      "    w.execute('source_apply',dict(**req,token=preview['token']))",
      "if sys.argv[2] in ('6','7'):",
      "    req=dict(story='legacy',episode=77,origin='historical_unknown')",
      "    p=w.execute('workbench_prepare_preview',req);run=w.execute('workbench_prepare',dict(**req,token=p['token'],confirm=True))",
      "    req=dict(story='legacy',episode=77,run=run['id'],committed_run=run['id'],file=dict(filename='original.txt',bytes='TGVnYWN5IGNhbmRpZGF0ZQ=='))",
      "    p=w.execute('workbench_output',req);w.execute('workbench_output',dict(**req,token=p['token'],confirm=True))",
      "if sys.argv[2]=='7':",
      "    req=dict(story='legacy',episode=77,target=dict(kind='editorial',id=88),expected=0,use_saved_context=False,config={})",
      "    p=w.execute('quality_preview',req);w.execute('quality_create',dict(**req,token=p['token'],confirm=True))",
      "db=sqlite3.connect(sys.argv[1])",
      "[db.execute('DROP TABLE '+name) for name in ('memory_reviews','memory_contexts','memory_artifacts')]",
      "[db.execute('DROP TABLE '+name) for name in (() if sys.argv[2]=='7' else ('quality_reviews','quality_reports') if sys.argv[2]=='6' else ('quality_reviews','quality_reports','workbench_reviews','workbench_artifacts') if sys.argv[2]=='5' else ('quality_reviews','quality_reports','workbench_reviews','workbench_artifacts','handoffs',) if sys.argv[2]=='4' else ('quality_reviews','quality_reports','workbench_reviews','workbench_artifacts','handoffs','source_selections','source_links','source_revisions','source_documents','source_collections'))]",
      "db.execute('PRAGMA user_version='+sys.argv[2])", "db.commit()", "db.close()"
    ].join("\n"),path.join(tmp,"shared library.sqlite3"),migration],{windowsHide:true});
    assert.equal(upgrade.status,0,upgrade.stderr.toString());
  }
  const refused=spawnSync(python,["-m","tools.script_workspace.server","--port","0",
    "--database",path.join(tmp,"shared library.sqlite3")],{windowsHide:true});
  assert.notEqual(refused.status,0);
  assert.match(refused.stderr.toString(),/--migrate/);
}
const host = spawn(python, ["-u","-m","tools.script_workspace.server","--port","0",
  "--database",database,...(migrating ? ["--migrate"] : ["--create"])], {windowsHide:true,stdio:["ignore","pipe","inherit"],
    env:{...process.env,PYTHONIOENCODING:"utf-8"}});
let edge, socket;
async function until(task) {
  // Full 327-chapter previews verify fourteen bounded batches before enabling
  // confirmation; allow a minute on a busy Windows runner without weakening assertions.
  for (let n=0;n<600;n++) { try { const value=await task(); if (value) return value; } catch(error) {if(error.message.startsWith("CDP timeout:"))throw error;} await pause(100); }
  throw Error("Browser wait timed out");
}
try {
  const port = await Promise.race([once(host.stdout,"data").then(([s])=>new URL(String(s).match(/http:\/\/\S+/)[0]).port),
    once(host,"exit").then(()=>{throw Error("Workspace exited")})]);
  edge = spawn(process.env.EDGE_EXE || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    ["--headless","--disable-gpu","--no-first-run","--disable-background-networking","--remote-debugging-port=0",
     "--user-data-dir="+tmp,"about:blank"], {windowsHide:true,stdio:"ignore"});
  const debug = await until(async()=>Number((await readFile(path.join(tmp,"DevToolsActivePort"),"utf8")).split("\n")[0]));
  const pages = await (await fetch("http://127.0.0.1:"+debug+"/json/list")).json();
  socket = new WebSocket(pages.find(p=>p.type==="page").webSocketDebuggerUrl);
  await once(socket,"open");
  let seq=0;
  const pending=new Map();
  socket.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==="Runtime.exceptionThrown")console.error('Browser exception',m.params.exceptionDetails);if(m.method==="Page.javascriptDialogOpening")console.error('Browser dialog',m.params); if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
  async function send(method,params={}) {
    // Reload acknowledgement precedes navigation. All callers must observe the new
    // document, not satisfy their ready predicates with state from the old page.
    if(method==="Page.reload")await js("window.browserReloadMarker=true");
    const id=++seq, done=new Promise(resolve=>pending.set(id,resolve));
    socket.send(JSON.stringify({id,method,params}));
    let timeout;
    const msg=await Promise.race([done,new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error("CDP timeout: "+method+" · "+JSON.stringify(params).slice(0,400))),20000);})]).finally(()=>clearTimeout(timeout));
    if(msg.error) throw Error(msg.error.message);
    if(method==="Page.reload")await until(()=>js("window.browserReloadMarker===undefined && document.readyState==='complete'"));
    return msg.result;
  }
  async function js(expression) {
    const res=await send("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(res.exceptionDetails) throw Error(res.exceptionDetails.exception?.description || res.exceptionDetails.text);
    return res.result.value;
  }
  await send('Runtime.enable');
  const ready=expr=>until(()=>js("!document.querySelector('main').inert && ("+expr+")")).catch(async error=>{
    throw Error(error.message+" · "+expr+" · "+await js("el('message')?.textContent"));
  });
  async function choose(selector,filename,content) {
    const file=path.join(tmp,filename);
    await writeFile(file,content);
    const {root}=await send("DOM.getDocument");
    const {nodeId}=await send("DOM.querySelector",{nodeId:root.nodeId,selector});
    await send("DOM.setFileInputFiles",{nodeId,files:[file]});
  }
  async function screenshot(name) {
    if (!process.argv[2]) return;
    await js(`if(typeof showWorkspace==='function')showWorkspace(${
      JSON.stringify(name.startsWith('source-') ? 'sources' : name.startsWith('character') ? 'characters' :
      name.startsWith('handoff') || name==='production' ? 'production' : name==='library' || name.startsWith('phase7-') ? 'library' : 'script')},false)`);
    const target=({'editor':'title','history':'history','library':'storyCards','production':'productionTracking',
      'characters':'characterForm','character-import':'importProposals','character-check':'characterResults',
      'character-pronunciation':'characterResults','source-import':'sourcePreview','source-reader':'sourceReadingArea',
      'source-context':'sourceContextForm','handoff-preview':'handoffPreview','handoff-history':'handoffHistoryTitle'})[name];
    if(target)await js(`{const n=el(${JSON.stringify(target)});for(let p=n?.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;n?.scrollIntoView({block:'start'});}`);
    await mkdir(process.argv[2],{recursive:true});
    const {data}=await send("Page.captureScreenshot",{format:"png"});
    await writeFile(path.join(process.argv[2],name+".png"),Buffer.from(data,"base64"));
  }
  await send("Emulation.setDeviceMetricsOverride",{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await send("Page.navigate",{url:"http://127.0.0.1:"+port+"/"});
  await ready("Array.isArray(library.stories)");
  if(!releaseRoot&&!migrating){
    for (const size of [0, 8191, 8192, 8193, 2 * 1024 * 1024]) {
      const expected = Buffer.alloc(size);
      for (let i=0; i<size; i++) expected[i] = i & 255;
      const actual = await js(`sourceFileBytes(new File([Uint8Array.from({length:${size}}, (_,i)=>i & 255)], "bytes.bin"))`);
      assert.ok(actual === expected.toString("base64"), "Source Base64 mismatch at " + size + " bytes");
    }
    // A failed cold-load asset must be actionable, never a half-ready UX shell.
    await send('Network.enable');
    await send('Network.setBlockedURLs',{urls:['*/quality.js']});
    await send('Page.reload');
    await ready("el('message').textContent.includes('Studio chưa tải đủ các màn hình')");
    assert.equal(await js("el('message').getAttribute('role')"),'alert');
    assert.equal(await js("!!el('uxInspectButton')"),false);
    await send('Network.setBlockedURLs',{urls:[]});
    await send('Page.reload');
    await ready("!!el('uxInspectButton')&&typeof qc==='object'&&Array.isArray(library.stories)");
  }
  if (releaseRoot) {
    await releaseWorkflow({js,ready,send,choose,tmp,python,output:process.argv[2],root:releaseRoot,database,host});
  } else if (migrating) {
    await ready("library.episode === 77 && library.history[0].id === 88");
    assert.equal(await js("el('seasons').selectedOptions[0].text.startsWith('Di sản Phase 1')"),true);
    assert.equal(await js("document.querySelector('#sections textarea').value"),"Legacy narration");
    assert.equal(await js("fetch(el('txt').href).then(r=>r.text())"),"Legacy narration\n");
    if (["2","3","4","5","6","7"].includes(migration)) {
      assert.deepEqual(await js("[characterState.characters[0].display,characterState.characters[0].pronunciation.hint]"),["Retained character","Retained hint"]);
      assert.equal(await js("JSON.parse(library.rows[0].production).version"),88);
      assert.equal(await js("JSON.parse(library.rows[0].production).review"),"done");
      await js("el('characterCutoff').value=1;el('exportPronunciation').click()");
      await ready("!el('message').textContent.includes('schema')");
      if(["4","5","6","7"].includes(migration)) {
        assert.equal(await js("sourceState.revisions.length"),1);
        await js("el('handoffPanel').open=true;document.querySelector('#handoffForm button').click()");
        await ready("handoffPreviewRequest?.script_version === 88");
        assert.equal(await js("el('handoffPreview').textContent.includes('NGUỒN CHƯA XÁC MINH')"),true);
      }
    }
    console.log("Browser migration acceptance passed (source phase "+migration+")");
    if(migration==="7"){
      await js("showWorkspace('quality');el('qcLoad').click()");await ready("studioInfo?.schema===8 && qc.catalog?.reports.length===1");
      await js("showWorkspace('intelligence');el('miLoad').click()");await ready("mi.meta?.collections.length===1");
      await js("el('miCollection').value=mi.meta.collections[0].id;el('miCutoff').value=1;el('miApplyScope').click()");await ready("mi.catalog?.total===0");
      console.log("Story Intelligence opened after explicit v7 migration; quality report, Workbench candidate, source, characters and production pin retained.");
    }
    if(migration==="6"){
      await js("showWorkspace('quality');el('qcLoad').click()");await ready("studioInfo?.schema===8 && qc.catalog?.candidates.length===1");
      assert.equal(await js("qc.catalog.versions[0].id"),88);
      console.log("Quality Center opened after explicit v6 migration; original Workbench run/candidate and legacy history retained.");
    }
    if(migration==="5"){
      await js("showWorkspace('workbench');el('wbLoad').click()");
      await ready("studioInfo?.schema===8 && wb.state?.scope.episode===77");
      assert.equal(await js("wb.state.templates.length"),6);
      assert.equal(await js("wb.state.items.length"),0);
      console.log("Workbench opened after explicit synthetic v5 migration; legacy pins/source/characters retained.");
    }
  } else {
  await js("el('newStoryId').value='ben-song'; el('newStoryTitle').value='Bến sông'; document.querySelector('#createStory button').click()");
  await ready("el('stories').value === 'ben-song'");
  await js("el('seasonTitle').value='Mùa đầu'; document.querySelector('#newSeason button').click()");
  await ready("el('seasons').options.length === 1");
  await choose("#season","season.json",JSON.stringify({story_id:"ben-song",episodes:[{episode:1,chapters:[1,2]},{episode:2,chapters:[3,4]}]}));
  await ready("document.querySelector('#episodes').options.length === 2");
  await choose("#file","lỗi.json","{}");
  await js("document.querySelector('#upload button').click()");
  await ready("document.querySelector('#message').textContent.includes('Script JSON')");
  assert.equal(await js("document.querySelector('#desk').hidden"),true);
  const script={title_idea:"Chuyến đò cuối chiều",sections:[
    {beat_id:"B1",text:"Khi sương vừa tan trên bến, An nhìn thấy chiếc đò của bà ngoại. Mái chèo vẫn nằm ngang mạn thuyền, đúng nơi bà thường để."},
    {beat_id:"B2",text:"Bên kia sông, một ngọn đèn vàng vừa sáng. An đặt giỏ ổi xuống rồi gọi khẽ. Từ phía rặng tre, có tiếng bà đáp lại."}]};
  await choose("#file","script_v1.json",JSON.stringify(script));
  await js("document.querySelector('#kind').value='generated'; document.querySelector('#upload button').click()");
  await ready("document.querySelectorAll('#sections textarea').length === 2");
  await js("const b=document.querySelector('#sections textarea'); b.value='Chiều hôm ấy, An trở lại bến sông. Chiếc đò của bà ngoại vẫn neo dưới gốc bàng.'; b.dispatchEvent(new Event('input')); document.querySelector('#save').click()");
  await ready("JSON.parse(el('metaTechnical').querySelector('pre').textContent).version===2&&el('meta').textContent.includes('Bản lưu 2')");
  await screenshot("editor");
  await js("document.querySelector('#versions').click()");
  await ready("!document.querySelector('#history').hidden");
  assert.equal(await js("document.querySelectorAll('.changed').length"),2);
  await screenshot("history");
  await js("document.querySelector('#restore').click()");
  await ready("JSON.parse(el('metaTechnical').querySelector('pre').textContent).version===3&&el('meta').textContent.includes('Bản lưu 3')");
  assert.equal(await js("document.querySelector('#sections textarea').value"),script.sections[0].text);
  assert.deepEqual(await js("fetch(document.querySelector('#json').href).then(r=>r.json())"),script);
  assert.equal(await js("fetch(document.querySelector('#txt').href).then(r=>r.text())"),script.sections.map(s=>s.text).join("\n\n")+"\n");
  await js("document.querySelector('#versions').click()");
  await ready("!document.querySelector('#history').hidden");
  await js("const rhs=document.querySelector('#against'); rhs.value=1; rhs.dispatchEvent(new Event('change'))");
  await ready("comparison?.version===2&&comparison.target===1&&document.querySelector('.pair strong')?.textContent.includes('Bản lưu 2')&&document.querySelectorAll('#diff strong')[1]?.textContent.includes('Bản lưu 1')");
  await js("const select=document.querySelector('#episodes'); select.selectedIndex=1; select.dispatchEvent(new Event('change'))");
  await ready("document.querySelector('#desk').hidden");
  assert.deepEqual(await js("[el('sections').children.length,el('save').disabled]"),[0,true]);
  await js("select.selectedIndex=0; select.dispatchEvent(new Event('change'))");
  await ready("document.querySelector('#speed').value === '220'");
  const units = script.sections.map(s => s.text).join(" ").split(/\s+/).length;
  await js("const speedBox=document.querySelector('#speed'); speedBox.value=60; speedBox.dispatchEvent(new Event('change'))");
  await ready("document.querySelector('#meta').textContent.includes('Ước tính 0 phút " + units + " giây')");
  // Give the other episode and story saved versions so both reads are observable.
  await js(`(async()=>{await api("catalog",{story_id:"suoi",episodes:[{episode:1}]});
    for (const ep of (await api("library")).filter(r => r.id!==1))
      await api("import",{episode:ep.id,parent:null,filename:"test.txt",kind:"external",bytes:btoa("Other")});})()`);
  await send("Page.reload");
  await ready("document.querySelector('#speed').value === '60' && document.querySelector('#stories').options.length === 2");
  await js(`window.confirm=()=>true;
    const box=document.querySelector('#sections textarea');
    box.value='Bản nháp chưa lưu'; box.dispatchEvent(new Event('input'));`);
  for (const [selector, action] of [["stories","history"],["episodes","read"]]) {
    await js(`{const originalFetch=window.fetch;
      window.fetch=(url, init)=>{
        if (url==="/api/${action}") {
          window.fetch=originalFetch;
          return Promise.resolve(Response.json({error:"Lỗi mô phỏng"},{status:503}));
        }
        return originalFetch(url,init);
      };
      const target=document.querySelector('#${selector}');
      target.selectedIndex=1; target.dispatchEvent(new Event('change'));}`);
    await ready("document.querySelector('#message').textContent === 'Lỗi mô phỏng'");
    assert.deepEqual(await js(`[el("stories").value,el("episodes").value,el("title").textContent,
      document.querySelector("#sections textarea").value,el("save").disabled]`),
      ["ben-song","1",script.title_idea,"Bản nháp chưa lưu",false]);
  }
  await js("document.querySelector('#save').click()");
  await ready("document.querySelector('#meta').textContent.includes('Chỉnh sửa tay')");
  assert.equal(await js("fetch(el('json').href).then(r=>r.json()).then(s=>s.sections[0].text)"),"Bản nháp chưa lưu");
  assert.deepEqual(await js("Promise.all([1,2,3].map(async episode=>(await api('history',{episode})).length))"),[4,1,1]);

  // Pin a version for production through the actual form.
  await js("el('productionVersion').value=library.history[0].id; for(const key of Object.keys(stages)) el(key+'State').value='done'; el('publicationUrl').value='https://example.org/published'; el('productionNotes').value='Đã duyệt bản đầu'; document.querySelector('#productionForm button').click()");
  await ready("el('progress').textContent.includes('5/5')");
  await js("el('filter').value='done'; el('filter').dispatchEvent(new Event('change'))");
  await ready("el('episodes').options.length === 1");
  await js("el('filter').value=''; el('filter').dispatchEvent(new Event('change'))");
  await ready("el('episodes').options.length === 2");
  await js("document.querySelector('#productionForm').parentElement.open=true");
  await screenshot("production");
  const pinned = await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version");
  await js("document.querySelector('#sections textarea').value='Bản nháp tiếp theo'; document.querySelector('#sections textarea').dispatchEvent(new Event('input')); el('save').click()");
  await ready("el('productionVersion').value === '"+pinned+"' && !el('save').disabled === false");
  assert.equal(await js("fetch(el('productiontxt').href).then(r=>r.text()).then(s=>s.startsWith('Bản nháp chưa lưu'))"),true);
  assert.equal(await js("fetch(el('productionjson').href).then(r=>r.json()).then(s=>s.sections[0].text)"),"Bản nháp chưa lưu");
  assert.equal(await js("fetch(el('txt').href).then(r=>r.text()).then(s=>s.startsWith('Bản nháp tiếp theo'))"),true);
  await js("el('versions').click()");
  await ready("!el('history').hidden");
  await js("el('prior').value="+pinned+"; el('prior').dispatchEvent(new Event('change'))");
  await ready("!el('restore').disabled");
  await js("el('restore').click()");
  await ready("!el('editor').hidden && el('save').disabled");
  assert.equal(await js("Number(el('productionVersion').value)"),pinned);
  const replacement = await js("library.history[0].id");
  await js("el('productionVersion').value="+replacement+"; window.confirm=()=>false; document.querySelector('#productionForm button').click()");
  await ready("!document.querySelector('main').inert");
  assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),pinned);
  assert.equal(await js("Number(el('productionVersion').value)"),pinned);
  await js("el('productionVersion').value="+replacement+"; window.confirm=()=>true; document.querySelector('#productionForm button').click()");
  await ready("Number(el('productionVersion').value) === "+replacement+" && el('reviewState').value === 'todo'");
  assert.deepEqual(await js("['review','audio','video','publication'].map(k=>el(k+'State').value)"),["todo","todo","todo","todo"]);
  assert.deepEqual(await js("[el('publicationUrl').value,el('productionNotes').value]"),["",""]);
  assert.equal(await js("el('productionHistory').textContent.includes('Đã duyệt bản đầu')"),true);
  await js("el('chapters').value='9-11'; document.querySelector('#episodeForm button').click()");
  await ready("el('message').textContent.includes('tập mới')");
  assert.equal(await js("library.rows.find(r=>r.id===library.episode).chapters"),"1–2");
  await js("el('chapters').value='1 - 2'; document.querySelector('#episodeForm button').click()");
  await ready("el('chapters').value === '1–2'");
  await js("el('productionHistory').parentElement.open=true; el('productionPin').scrollIntoView({block:'center'})");
  await screenshot("production");
  await js("window.scrollTo(0,0)");
  // Cancelled and failed filters preserve both narration and metadata drafts.
  const guardedEpisode = await js("library.episode");
  await js(`{
    const narration=document.querySelector('#sections textarea');
    narration.value='Lời dẫn đang sửa'; narration.dispatchEvent(new Event('input'));
    el('description').value='Mô tả đang sửa'; el('description').dispatchEvent(new Event('input'));
  }`);
  for (const control of ["search","archived","filter"]) {
    const change = control === "search" ? "el('search').value='ben'" :
      control === "archived" ? "el('archived').checked=true" : "el('filter').value='todo'";
    const event = control === "search" ? "input" : "change";
    await js("window.confirm=()=>false; "+change+"; el('"+control+"').dispatchEvent(new Event('"+event+"'))");
    await ready("!document.querySelector('main').inert");
    assert.deepEqual(await js("readFilters()"),{search:"",archived:false,filter:""});
    for (const action of ["library","read"]) {
      await js(`{const original=window.fetch;
        window.confirm=()=>true;
        window.fetch=(url,init)=>{
          if(url==="/api/${action}") {
            window.fetch=original;
            return Promise.resolve(Response.json({error:"Lỗi bộ lọc"},{status:503}));
          }
          return original(url,init);
        };
        ${change}; el('${control}').dispatchEvent(new Event('${event}'));
      }`);
      await ready("el('message').textContent === 'Lỗi bộ lọc'");
      assert.deepEqual(await js("readFilters()"),{search:"",archived:false,filter:""});
      assert.deepEqual(await js("[library.episode,Number(el('episodes').value),el('stories').value,Number(el('seasons').value),document.querySelector('#sections textarea').value,el('description').value]"),
        [guardedEpisode,guardedEpisode,"ben-song",1,"Lời dẫn đang sửa","Mô tả đang sửa"]);
    }
  }
  await js("el('save').click()");
  await ready("el('save').disabled");
  assert.equal(await js("fetch(el('json').href).then(r=>r.json()).then(s=>s.sections[0].text)"),"Lời dẫn đang sửa");
  await js("el('stories').value='suoi'; el('stories').dispatchEvent(new Event('change'))");
  await ready("library.story === 'suoi'");
  await js("el('chapters').value='1–3'; document.querySelector('#episodeForm button').click()");
  await ready("el('message').textContent.includes('chưa được xác minh')");
  assert.equal(await js("library.rows.find(r=>r.id===library.episode).chapters"),"");
  await js("el('chapters').value=''; document.querySelector('#episodeForm button').click()");
  await ready("el('chapters').value === ''");
  await js("el('stories').value='ben-song'; el('stories').dispatchEvent(new Event('change'))");
  await ready("library.episode === "+guardedEpisode);
  // A second season can restart at episode one.
  await js("el('seasonTitle').value='Nhóm tập thay thế'; document.querySelector('#newSeason button').click()");
  await ready("el('seasons').options.length === 2 && el('desk').hidden");
  await js("el('number').value=1; document.querySelector('#newEpisode button').click()");
  await ready("el('episodes').options.length === 1");
  assert.equal(await js("library.history.length"),0);
  await js("el('episodeTitle').value='Tập mở màn'; el('chapters').value='5–7'; el('ordering').value=2; document.querySelector('#episodeForm button').click()");
  await ready("el('episodes').selectedOptions[0].text.includes('Tập mở màn')");
  await choose("#file","khac.txt","Kịch bản mùa khác.");
  await js("document.querySelector('#upload button').click()");
  await ready("!el('desk').hidden");
  const selectedEpisode = await js("library.episode");
  const selectedSeason = await js("library.season");
  await js(`{window.fetchOriginal=window.fetch;
    window.fetch=(url,init)=>{
      if(url==="/api/read") {
        window.fetch=window.fetchOriginal;
        return Promise.resolve(Response.json({error:"Không tải được mùa"},{status:503}));
      }
      return window.fetchOriginal(url,init);
    };
    const box=document.querySelector('#sections textarea');
    box.value='Bản chưa lưu của mùa hai';box.dispatchEvent(new Event('input'));
    el('seasons').selectedIndex=0;el('seasons').dispatchEvent(new Event('change'));}`);
  await ready("el('message').textContent === 'Không tải được mùa'");
  assert.deepEqual(await js("[library.episode,Number(el('episodes').value),Number(el('seasons').value),document.querySelector('#sections textarea').value]"),
    [selectedEpisode,selectedEpisode,selectedSeason,"Bản chưa lưu của mùa hai"]);
  await js("el('save').click()");
  await ready("el('save').disabled");
  // Reimport twice into the explicitly selected season.
  for(let i=0;i<2;i++) {
    await choose("#season","season2.json",JSON.stringify({story_id:"ben-song",episodes:[{episode:1,chapters:[5,7]}]}));
    await ready("el('episodes').options.length === 1");
  }
  assert.equal(await js("library.rows.filter(r=>r.story==='ben-song').length"),3);
  await js("el('storyTitle').value='Bến sông mới'; el('alternatives').value='Chuyến đò'; el('description').value='Truyện minh họa'; document.querySelector('#storyForm button').click()");
  await ready("el('stories').selectedOptions[0].text === 'Bến sông mới'");
  await screenshot("library");
  await js("window.confirm=()=>false; el('archive').click()");
  await ready("!document.querySelector('main').inert");
  assert.equal(await js("library.stories.find(s=>s.id==='ben-song').archived"),0);
  await js("window.confirm=()=>true");
  await js("el('archive').click()");
  await ready("el('stories').value !== 'ben-song'");
  await js("el('archived').checked=true; el('archived').dispatchEvent(new Event('change'))");
  await ready("[...el('stories').options].some(o=>o.value==='ben-song')");
  await js("el('search').value='Chuyến đò'; el('search').dispatchEvent(new Event('input'))");
  await ready("el('stories').options.length === 1 && el('stories').value==='ben-song'");
  await js("el('archive').click()");
  await ready("el('archive').textContent.includes('Lưu trữ')");
  console.log("Browser workflow passed");
  await characterWorkflow({js,ready,choose,screenshot,send,tmp});
  await sourceWorkflow({js,ready,choose,screenshot,send,tmp,python});
  await handoffWorkflow({js,ready,screenshot,send,tmp,python});
  try {
    await studioWorkflow({js,ready,send,choose,tmp,python,output:process.argv[2]});
    await studioConsistencyWorkflow({js,ready,choose,waitFor:until});
    await batchWorkflow({js,ready,send,tmp,python,screenshot,waitFor:until});
    await batchReviewWorkflow({js,ready,send,tmp,screenshot});
    await workbenchWorkflow({js,ready,send,choose,tmp,waitFor:until,output:process.argv[2]});
    await workbenchReviewWorkflow({js,ready,send,choose,tmp,output:process.argv[2]});
    await qualityWorkflow({js,ready,send,choose,tmp,output:process.argv[2]});
    await qualityReviewWorkflow({js,ready,send,tmp,python});
    await intelligenceWorkflow({js,ready,send,choose,tmp,python,output:process.argv[2]});
    await experienceWorkflow({js,ready,send,choose,output:process.argv[2]});
    await identityWorkflow({js,ready,send,python,output:process.argv[2]});
  }
  catch(error) {
    console.error('Studio workflow failure',error);
    console.error('Workbench target state',await js("({scope:wb.scope,run:wb.run?.id,reviewItem:wb.reviewItem?.id,reviewRevision:wb.reviewItem?.review.revision,reviewStatus:wb.reviewItem?.review.status,selectedReview:el('wbReviewItem').value,formStatus:el('wbReviewStatus').value,saveDisabled:el('wbSaveReview').disabled,inert:document.querySelector('main').inert,step:ux.step})"));
    console.error('Studio state',await js("({page:studioPage,message:el('message').textContent,sourceHidden:el('sourceContent').hidden,sourcePreview:sourcePreviewRequest,batchStatus:el('batchChapterStatus').textContent,batchPrefix:el('batchPathPrefix').value,batchManifest:[...el('batchChapterManifest').files].map(f=>f.name),invalid:[...document.querySelectorAll(':invalid')].map(n=>n.id)})"));
    if(process.argv[2]) {const {data}=await send('Page.captureScreenshot',{format:'png'});await writeFile(path.join(process.argv[2],'studio-failure.png'),Buffer.from(data,'base64'));}
    throw error;
  }
  }
} finally {
  // Finish the CDP close handshake before stopping Edge; otherwise Node's native
  // WebSocket waits for its long close timeout after the peer is terminated.
  if(socket && socket.readyState===WebSocket.OPEN) {
    const closed=once(socket,'close');
    socket.send(JSON.stringify({id:1000000000,method:'Browser.close'}));
    await Promise.race([closed,pause(2000)]);socket.close();
  }
  // Windows Python/Edge launchers may own children which keep pipes alive after
  // killing only the launcher. Terminate only the two trees spawned by this test.
  for(const child of [edge,host]) if(child?.pid && child.exitCode===null && !child.killed) {
    if(process.platform==='win32')spawnSync('taskkill',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});
    else child.kill();
  }
  host.stdout.destroy();
}
