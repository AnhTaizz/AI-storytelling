"use strict";
const el = id => document.getElementById(id);
const library = {rows: [], episode: null, history: [], current: null, dirty: false,
  filters:{search:"",archived:false,filter:""}};
const sources = {external: "Nhập ngoài", generated: "Pipeline tạo", manual: "Chỉnh sửa tay", restore: "Khôi phục"};
const option = (label, value) => new Option(label, value);
const titleOf = row => uxVersionLabel(row.id)+" · "+sources[row.kind];
let comparison=null;

function bytesToBase64(bytes) {
  let binary = "";
  for (let i=0; i<bytes.length; i+=8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(binary);
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob), a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function downloadSource(result, type) {
  const raw = Uint8Array.from(atob(result.bytes), c => c.charCodeAt(0));
  downloadBlob(new Blob([raw], {type}), result.filename);
}

async function api(action, data = {}) {
  const response = await fetch("/api/" + action, {method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify(data)});
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  return result;
}
async function perform(task) {
  const main = document.querySelector("main");
  if (main.inert) return;
  main.inert = true;
  main.setAttribute("aria-busy","true");
  if(el("activityStatus"))el("activityStatus").textContent="Đang xử lý…";
  el("message").textContent = "";
  el("message").setAttribute("role","status");
  if(el("errorDetails"))el("errorDetails").replaceChildren();
  try { await task(); }
  catch (err) {
    el("message").textContent = /Failed to fetch|NetworkError|Load failed/i.test(err.message) ?
      "Mất kết nối Studio. Kiểm tra cửa sổ máy chủ rồi kiểm tra lịch sử đã lưu trước khi làm lại; bản nháp vẫn được giữ." :
      err instanceof SyntaxError ? "Không đọc được JSON. Kiểm tra cú pháp và tệp UTF-8 trong biểu mẫu đang mở; bản nháp vẫn được giữ." :
      err instanceof TypeError ? "Giao diện chưa hoàn tất thao tác. Mở Chi tiết lỗi để kiểm tra; giữ bản nháp trước khi tải lại." : uxMessage(err.message);
    el("message").setAttribute("role","alert");
    if(el("errorDetails"))el("errorDetails").replaceChildren(uxDetails("Chi tiết lỗi",err.message));
  }
  finally { main.inert = false;main.setAttribute("aria-busy","false");if(el("activityStatus"))el("activityStatus").textContent=""; if(typeof updateStudioIndicators==="function")updateStudioIndicators();if(typeof uxSync==="function")uxSync(); }
}
function bind(id, event, task) {
  el(id).addEventListener(event, e => { e.preventDefault(); perform(task); });
}
function leaveDraft() {
  return !library.dirty || confirm("Bỏ thay đổi chưa lưu?");
}
window.addEventListener("beforeunload", e => {
  if (library.dirty) { e.preventDefault(); e.returnValue = ""; }
});
function tab(history) {
  el("history").hidden = !history;
  el("editor").hidden = history;
  el("write").setAttribute("aria-pressed", String(!history));
  el("versions").setAttribute("aria-pressed", String(history));
}
async function refresh(story, number, season=library.season) {
  const rows=await api("library");
  await reloadLibrary(story,season,rows.find(r=>r.story===story && r.season===season && r.number===number)?.id);
}
async function openEpisode(row, rows=library.rows, context=library) {
  const id=row?.id ?? null;
  const history=row ? await api("history",{episode:id}) : [];
  const current=history.length ? await api("read",{episode:id,version:history[0].id}) : null;
  const story=context.story, season=context.season;
  const characterState = story ? await api("characters",{story}) : null;
  const sourceState = story ? await api("source_state",{story,episode:id}) : null;
  const handoffHistory = row ? await api("handoff_history",{story,episode:id}) : [];
  const [summary,info] = await Promise.all([api("studio_summary"),api("studio_info")]);
  Object.assign(library,{rows,episode:id,history,current,dirty:false,scriptDirty:false,formDirty:null,
    story,season,stories:context.stories,seasons:context.seasons,filters:context.filters});
  restoreFilters(library.filters);
  el("stories").replaceChildren(...visibleStories(library.stories).map(s=>option(s.title,s.id)));
  el("stories").value=story ?? "";
  el("seasons").replaceChildren(...library.seasons.filter(s=>s.story===story).map(s=>option(uxNamed(s,library.seasons,"Mùa"),s.id)));
  el("seasons").value=season ?? "";
  el("episodes").replaceChildren(...episodeRows(rows,story,season).map(r=>option("Tập "+r.number+(r.title ? " · "+r.title : ""),r.id)));
  el("episodes").value=id ?? "";
  renderManagement(row);
  renderCharacters(characterState,story,row);
  renderSources(sourceState);
  renderHandoff(handoffHistory);
  el("context").textContent=story ? (library.stories.find(s=>s.id===story)?.title || story)+" / "+(el("seasons").selectedOptions[0]?.text || "Chưa có mùa") : "Thư viện cá nhân";
  el("title").textContent=current?.script.title_idea || (row ? "Tập chưa có kịch bản" : "Chọn hoặc tạo tập");
  el("empty").textContent="Tạo mùa, thêm tập rồi nhập kịch bản JSON hoặc TXT để bắt đầu.";
  el("importPanel").hidden = !row;
  el("desk").hidden = !current;
  el("empty").hidden = Boolean(current);
  if (row) {
    el("context").textContent += " / " + el("episodes").selectedOptions[0].text;
    el("title").textContent = current?.script.title_idea || "Tập chưa có kịch bản";
    el("empty").textContent = "Chọn tệp JSON hoặc TXT rồi nhấn Nhập vào tập.";
  }
  if (!current) {el("sections").replaceChildren();el("save").disabled=true;resetComparison();renderStudio(summary,info);return;}
  const top = history[0];
  showEstimate();
  el("sections").replaceChildren(...current.script.sections.map((s,i) => {
    const label = document.createElement("label"), name = document.createElement("span"), box = document.createElement("textarea");
    label.className = "section";
    name.textContent = "Đoạn " + (i+1);
    name.dataset.beat = s.beat_id;
    box.value = s.text;
    box.addEventListener("input", () => {
      library.dirty = true;
      library.scriptDirty = true;
      el("save").disabled = false;
      el("message").textContent = "Đang chỉnh sửa. Lưu bản mới để cập nhật thống kê và tệp xuất.";
    });
    label.append(name,box);
    return label;
  }));
  for (const format of ["txt","json"]) el(format).href = "/export." + format + "?episode=" + id + "&version=" + top.id;
  el("save").disabled = true;
  el("prior").replaceChildren(...history.map(h => option(titleOf(h) + " · " + h.created + " UTC", h.id)));
  el("prior").value = history[1]?.id || top.id;
  el("against").replaceChildren(...history.map(h => option(titleOf(h), h.id)));
  resetComparison();
  tab(false);
  renderStudio(summary,info);
}
function restoreComparisonSelection() {
  const saved=comparison?.episode===library.episode ? comparison : null;
  el("prior").value=saved?.version ?? library.history[1]?.id ?? library.history[0]?.id ?? "";
  el("against").value=saved?.target ?? library.history[0]?.id ?? "";
}
function resetComparison() {
  comparison=null;restoreComparisonSelection();
  el("diff").replaceChildren();el("lineage").textContent="Chưa tải bản đối chiếu. Xuất và khôi phục chỉ dùng bản đã hiển thị thành công.";
  el("restore").disabled=true;
  for(const format of ["txt","json"]) {
    const link=el("selected"+format);link.removeAttribute("href");link.setAttribute("aria-disabled","true");link.tabIndex=-1;link.classList.add("muted");
  }
}
async function compare() {
  const episode=library.episode,version=Number(el("prior").value),target=Number(el("against").value);
  restoreComparisonSelection();
  try {
    const prior=library.history.find(h=>h.id===version);
    if(!prior || !library.history.some(h=>h.id===target))throw Error("Chọn hai phiên bản đã lưu của tập.");
    const old=await api("read",{episode,version});
    const other=await api("read",{episode,version:target});
    const texts=script=>new Map(script.sections.map(s=>[s.beat_id,s.text]));
    const left=texts(old.script),right=texts(other.script),pairs=[];
    for(const beat of new Set([...left.keys(),...right.keys()])) {
      const pair=document.createElement("div");pair.className="pair";
      for(const [id,value] of [[version,left.get(beat)],[target,right.get(beat)]]) {
        const cell=document.createElement("div"),heading=document.createElement("strong"),p=document.createElement("p");
        heading.textContent="Đoạn "+(pairs.length+1)+" · "+uxVersionLabel(id);p.textContent=value ?? "Không có đoạn này";
        if(left.get(beat)!==right.get(beat))p.className="changed";
        cell.append(heading,p);pair.append(cell);
      }
      pairs.push(pair);
    }
    if(library.episode!==episode)return;
    const lineage=[prior.filename,prior.parent ? "Theo "+uxVersionLabel(prior.parent) : "Bản đầu tiên",
      prior.restored && "Khôi phục từ "+uxVersionLabel(prior.restored)].filter(Boolean).join(" · ");
    // Commit one complete view. Actions always read this identity, never pending controls.
    comparison={episode,version,target};restoreComparisonSelection();
    el("diff").replaceChildren(...pairs);uxStatus("lineage",lineage,{episode,version,target,parent:prior.parent,restored:prior.restored,filename:prior.filename,sections:[...new Set([...left.keys(),...right.keys()])]});
    for(const format of ["txt","json"]) {
      const link=el("selected"+format);link.href="/export."+format+"?episode="+episode+"&version="+version;
      link.setAttribute("aria-disabled","false");link.tabIndex=0;link.classList.remove("muted");
    }
    el("restore").disabled=version===library.history[0].id;
  } catch(error) {
    if(library.episode===episode)restoreComparisonSelection();
    throw error;
  }
}
async function save(action, extra) {
  if (library.formDirty && !leaveDraft()) return;
  const result = await api(action, {episode:library.episode, parent:library.history[0]?.id ?? null, ...extra});
  await reloadLibrary();
  uxStatus("message","Đã lưu bản mới của tập.",{episode:library.episode,version:result.version});
}
bind("stories","change",async()=>{
  const story=el("stories").value;
  el("stories").value=library.story ?? "";
  if(leaveDraft()) await reloadLibrary(story,null,null);
});
bind("episodes","change", async () => {
  const next = library.rows.find(r => r.id === Number(el("episodes").value));
  el("episodes").value = library.episode;
  if (leaveDraft()) await openEpisode(next);
});
bind("newEpisode","submit",async () => {
  if (!leaveDraft()) return;
  const story_id = library.story, episode = Number(el("number").value);
  await api("catalog", {story_id,season:library.season,episodes:[{episode}]}); await refresh(story_id,episode);
});
bind("season","change",async () => {
  const file = el("season").files[0];
  if (!file || !leaveDraft()) return;
  if (file.size > 2097152) throw Error("Tệp vượt quá 2 MiB.");
  let data;
  try { data = JSON.parse(await file.text()); } catch { throw Error("Không đọc được danh mục JSON."); }
  if (!library.season || data.story_id !== library.story) throw Error("Chọn đúng truyện và mùa đích trước khi nhập season.json.");
  await api("catalog",{...data,season:library.season}); await refresh(data.story_id,data.episodes[0].episode);
  el("season").value = "";
});
bind("upload","submit",async () => {
  if (!leaveDraft()) return;
  const file = el("file").files[0];
  if (file.size > 2097152) throw Error("Tệp vượt quá 2 MiB.");
  const bytes = new Uint8Array(await file.arrayBuffer());
  await save("import",{filename:file.name,kind:el("kind").value,bytes:bytesToBase64(bytes)});
  el("file").value = "";
  el("scriptImportBox").open=false;
});
bind("save","click",() => save("edit",{texts:[...el("sections").querySelectorAll("textarea")].map(e=>e.value)}));
bind("versions","click",async () => { await compare(); tab(true); });
bind("prior","change",compare);
bind("against","change",compare);
bind("write","click",() => tab(false));
bind("restore","click",async () => {
  if(!comparison || comparison.episode!==library.episode)throw Error("Tải bản đối chiếu trước khi khôi phục.");
  if(leaveDraft())await save("restore",{version:comparison.version});
});
const speedKey = "script-workspace.narration-speed";
let speed;
try { speed = Number(localStorage.getItem(speedKey)); } catch { /* Storage may be disabled. */ }
function showEstimate() {
  const {words, wpm} = library.current || {words:0,wpm:220};
  const rate = Number.isSafeInteger(speed) && speed > 0 ? speed : wpm;
  el("speed").value = rate;
  const seconds = Math.round(words * 60 / rate);
  el("meta").textContent = (library.history[0] ? titleOf(library.history[0]) : "Chưa có kịch bản") + " · " + words + " đơn vị lời dẫn · Ước tính " +
    Math.floor(seconds / 60) + " phút " + (seconds % 60) + " giây";
}
bind("speed","change", () => {
  const rate = el("speed").valueAsNumber;
  if (!Number.isSafeInteger(rate) || rate <= 0) {
    showEstimate();
    throw Error("Tốc độ đọc cần là số nguyên dương.");
  }
  speed = rate;
  showEstimate();
  try { localStorage.setItem(speedKey, String(speed)); }
  catch { el("message").textContent = "Tốc độ đọc chỉ được lưu cho lần mở này."; }
  if(library.scriptDirty) measureDraft();
});
