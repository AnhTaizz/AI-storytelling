/* Optional Windows browser acceptance run. Uses Node 22+ and installed Edge. */
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp, mkdir, readFile, writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import path from "node:path";
import {once} from "node:events";
import {setTimeout as pause} from "node:timers/promises";

const tmp = await mkdtemp(path.join(tmpdir(), "script-desk-"));
const python = process.env.WORKSPACE_PYTHON || "python";
const host = spawn(python, ["-u","-m","tools.script_workspace.server","--port","0",
  "--database",path.join(tmp,"shared library.sqlite3")], {windowsHide:true,stdio:["ignore","pipe","inherit"],
    env:{...process.env,PYTHONIOENCODING:"utf-8"}});
let edge, socket;
async function until(task) {
  for (let n=0;n<150;n++) { try { const value=await task(); if (value) return value; } catch {} await pause(100); }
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
  socket.onmessage=e=>{const m=JSON.parse(e.data); if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
  async function send(method,params={}) {
    const id=++seq, done=new Promise(resolve=>pending.set(id,resolve));
    socket.send(JSON.stringify({id,method,params}));
    const msg=await done;
    if(msg.error) throw Error(msg.error.message);
    return msg.result;
  }
  async function js(expression) {
    const res=await send("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(res.exceptionDetails) throw Error(res.exceptionDetails.text);
    return res.result.value;
  }
  const ready=expr=>until(()=>js("!document.querySelector('main').inert && ("+expr+")"));
  async function choose(selector,filename,content) {
    const file=path.join(tmp,filename);
    await writeFile(file,content);
    const {root}=await send("DOM.getDocument");
    const {nodeId}=await send("DOM.querySelector",{nodeId:root.nodeId,selector});
    await send("DOM.setFileInputFiles",{nodeId,files:[file]});
  }
  async function screenshot(name) {
    if (!process.argv[2]) return;
    await mkdir(process.argv[2],{recursive:true});
    const {data}=await send("Page.captureScreenshot",{format:"png"});
    await writeFile(path.join(process.argv[2],name+".png"),Buffer.from(data,"base64"));
  }
  await send("Emulation.setDeviceMetricsOverride",{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await send("Page.navigate",{url:"http://127.0.0.1:"+port+"/"});
  await ready("document.querySelector('#catalog').open");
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
  await ready("document.querySelectorAll('textarea').length === 2");
  await js("const b=document.querySelector('textarea'); b.value='Chiều hôm ấy, An trở lại bến sông. Chiếc đò của bà ngoại vẫn neo dưới gốc bàng.'; b.dispatchEvent(new Event('input')); document.querySelector('#save').click()");
  await ready("document.querySelector('#meta').textContent.includes('#2')");
  await screenshot("editor");
  await js("document.querySelector('#versions').click()");
  await ready("!document.querySelector('#history').hidden");
  assert.equal(await js("document.querySelectorAll('.changed').length"),2);
  await screenshot("history");
  await js("document.querySelector('#restore').click()");
  await ready("document.querySelector('#meta').textContent.includes('#3')");
  assert.equal(await js("document.querySelector('textarea').value"),script.sections[0].text);
  assert.deepEqual(await js("fetch(document.querySelector('#json').href).then(r=>r.json())"),script);
  assert.equal(await js("fetch(document.querySelector('#txt').href).then(r=>r.text())"),script.sections.map(s=>s.text).join("\n\n")+"\n");
  await js("document.querySelector('#versions').click()");
  await ready("!document.querySelector('#history').hidden");
  await js("const rhs=document.querySelector('#against'); rhs.value=1; rhs.dispatchEvent(new Event('change'))");
  await ready("document.querySelector('.pair strong')?.textContent.includes('#2') && document.querySelectorAll('#diff strong')[1]?.textContent.includes('#1')");
  await js("const select=document.querySelector('#episodes'); select.selectedIndex=1; select.dispatchEvent(new Event('change'))");
  await ready("document.querySelector('#desk').hidden");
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
    const box=document.querySelector('textarea');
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
      document.querySelector("textarea").value,el("save").disabled]`),
      ["ben-song","1",script.title_idea,"Bản nháp chưa lưu",false]);
  }
  await js("document.querySelector('#save').click()");
  await ready("document.querySelector('#meta').textContent.includes('Chỉnh sửa tay')");
  assert.equal(await js("fetch(el('json').href).then(r=>r.json()).then(s=>s.sections[0].text)"),"Bản nháp chưa lưu");
  assert.deepEqual(await js("Promise.all([1,2,3].map(async episode=>(await api('history',{episode})).length))"),[4,1,1]);
  console.log("Browser workflow passed");
} finally {
  socket?.close(); edge?.kill(); host.kill();
}
