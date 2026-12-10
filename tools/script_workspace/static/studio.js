/* Shell navigation moves existing nodes; it never reloads or clones editorial drafts. */
const studioPages={overview:"Tổng quan",library:"Tác phẩm",script:"Kịch bản",sources:"Nguyên tác",characters:"Nhân vật",production:"Sản xuất",settings:"Cài đặt"};
const requestedStudioPage=location.hash.slice(1);
let studioPage="overview",studioSummary=null,studioInfo=null;
const workspaceScroll=new Map();
let studioOverviewStale=false,studioSourceStale=false;
function preference(key,fallback) {try{return localStorage.getItem("studio."+key) ?? fallback;}catch{return fallback;}}
function remember(key,value) {try{localStorage.setItem("studio."+key,value);}catch{el("preferenceStatus").textContent="Trình duyệt chỉ giữ cài đặt trong phiên này.";}}
function move(id,parent) {parent.append(el(id));}
function panel(id,title) {const d=document.createElement("details"),s=document.createElement("summary");d.id=id;s.textContent=title;d.append(s);return d;}
function node(tag,text,className) {const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(className)n.className=className;return n;}
function action(text,task,local=false) {const b=node("button",text);b.type="button";b.addEventListener("click",()=>local ? task() : perform(task));return b;}
function assembleStudio() {
  const main=document.querySelector("main"),oldAside=main.querySelector("aside"),oldArticle=main.querySelector("article");
  const shell=document.createElement("template");
  shell.innerHTML=`<aside id="sidebar"><div class="studio-brand"><span class="brand-mark">S</span><span class="nav-label">AI Storytelling<br><small>STUDIO · LOCAL</small></span></div><nav id="workspaceNav" aria-label="Không gian làm việc"></nav><p class="sidebar-note nav-label">Thư viện riêng trên máy bạn.<br>Biên tập, rồi chủ động bàn giao.</p><button id="collapseSidebar" aria-label="Thu gọn thanh điều hướng">◧ <span class="nav-label">Thu gọn</span></button></aside>
  <div id="studioBody"><div id="selectionBar" aria-label="Tác phẩm và tập đang chọn"></div>
  <div class="page-heading"><div><p id="context"></p><h1 id="workspaceTitle" tabindex="-1">Tổng quan</h1></div><span id="studioVersions" class="badge"></span></div><div id="globalMessage"></div>
  <section id="page-overview" class="workspace"><div class="intro"><div><h2>Tiếp tục câu chuyện của bạn</h2><p>Tiến độ từ thư viện đang mở. Duyệt biên tập thủ công không phải phê duyệt M1/M9.</p></div><button id="overviewLibrary">Mở thư viện tác phẩm →</button></div><div id="overviewMetrics" class="metrics"></div><h2>Công việc gần đây</h2><div id="recentWork" class="recent-list">Đang mở thư viện…</div></section>
  <section id="page-library" class="workspace" hidden><div id="libraryFilters" class="toolbar"></div><div class="toolbar"><button id="gridView" aria-pressed="true">▦ Lưới bìa</button><button id="listView" aria-pressed="false">☷ Danh sách</button><div id="libraryActions" class="toolbar"></div></div><div id="storyCards" class="story-grid"></div><div class="library-detail"><div id="storyMetadata"></div><div><h2>Mùa và tập</h2><div id="seasonActions" class="toolbar"></div><div id="episodeList" class="episode-list"></div><div id="episodeMetadata"></div></div></div></section>
  <section id="page-script" class="workspace" hidden><div id="scriptImport"></div><div class="script-heading"><div id="scriptTitle"></div><div class="toolbar"><span id="draftState" role="status">Chưa có kịch bản</span><button id="compareSource" aria-pressed="false">Đọc cùng nguyên tác</button><button id="focusMode" aria-pressed="false">Chế độ tập trung</button></div></div><div id="scriptHome"></div><div id="scriptEmpty"></div></section>
  <section id="page-sources" class="workspace" hidden><p class="workspace-empty" data-story-empty>Chọn hoặc tạo tác phẩm trong thư viện để nhập nguồn.</p><div id="sourceHome"></div></section>
  <section id="page-characters" class="workspace" hidden><p class="workspace-empty" data-story-empty>Chọn hoặc tạo tác phẩm để mở thư viện nhân vật riêng.</p><div id="characterHome"></div></section>
  <section id="page-production" class="workspace" hidden><p class="workspace-empty" id="productionEmpty">Chọn một tập trong thư viện để theo dõi sản xuất.</p><div id="productionContent"><div id="productionSummary" class="production-summary"></div><div class="production-grid"><div id="productionTracking"></div><div id="productionHandoff"></div></div></div></section>
  <section id="page-settings" class="workspace" hidden><div class="settings-grid"><section class="card"><h2>Diện mạo và đọc lời dẫn</h2><label>Giao diện<select id="theme"><option value="light">Sáng</option><option value="dark">Tối</option></select></label><label><input id="compactSidebar" type="checkbox"> Thu gọn thanh điều hướng</label><div id="readingPreference"></div><p id="preferenceStatus">Cài đặt được ghi nhớ trong trình duyệt cho địa chỉ Studio này.</p></section><section class="card"><h2>Ứng dụng và thư viện</h2><dl id="applicationInfo"></dl><p>Dừng mọi cửa sổ máy chủ bằng Ctrl+C trước khi sao lưu. Sao chép tệp SQLite sang nơi an toàn; giữ bản gốc. Để phục hồi, dừng máy chủ và mở bản sao bằng đúng phiên bản Studio tương thích.</p><p>Đường dẫn mới không chuyển dữ liệu. Launcher mặc định chỉ mở thư viện đã tồn tại; tạo mới cần -Create. Nâng cấp schema cần sự đồng ý riêng, không tự thực hiện.</p></section></div></section></div>`;
  // Keep the original context node: code and tests share the same identity.
  shell.content.querySelector("#context").replaceWith(el("context"));
  main.append(shell.content);
  document.querySelector("body>header").replaceChildren(node("strong","AI Storytelling Studio"),node("span","Không gian biên tập · Tiếng Việt"));
  for(const [key,title] of Object.entries(studioPages)) {
    const b=action(title,()=>showWorkspace(key));b.dataset.workspace=key;b.title=title;b.setAttribute("aria-label",title);
    const symbol=node("span",({overview:"◈",library:"▦",script:"✎",sources:"▤",characters:"♙",production:"↗",settings:"⚙"})[key],"nav-icon");
    b.replaceChildren(symbol,node("span",title,"nav-label"));el("workspaceNav").append(b);
  }
  for(const id of ["stories","seasons","episodes"]) el("selectionBar").append(el(id).closest("label"));
  move("studioVersions",el("selectionBar"));
  for(const id of ["search","archived","filter"]) el("libraryFilters").append(el(id).closest("label"));
  el("libraryActions").append(el("createStory").closest("details"));
  el("seasonActions").append(el("newSeason").closest("details"),el("renameSeason"),el("catalog"));
  el("catalog").querySelector("summary").textContent="Thêm tập / nhập danh mục";
  move("storyDetails",el("storyMetadata"));move("episodeDetails",el("episodeMetadata"));
  const production=el("productionForm").parentElement;production.open=true;el("productionTracking").append(production);
  move("progress",el("productionSummary"));
  move("handoffPanel",el("productionHandoff"));move("sourcePanel",el("sourceHome"));move("characterPanel",el("characterHome"));
  for(const id of ["handoffPanel","sourcePanel","characterPanel"]) {
    const original=el(id),workspace=node("section");workspace.id=id;workspace.hidden=original.hidden;workspace.className="workspace-root";
    workspace.append(...original.childNodes);original.replaceWith(workspace);
  }
  move("message",el("globalMessage"));move("title",el("scriptTitle"));move("empty",el("scriptEmpty"));move("desk",el("scriptHome"));
  const summaryStatus=node("p");summaryStatus.id="overviewSummaryStatus";summaryStatus.setAttribute("role","status");summaryStatus.hidden=true;
  el("overviewMetrics").before(summaryStatus);
  el("readingPreference").append(el("speed").closest("label"));
  const importBox=panel("scriptImportBox","Nhập kịch bản JSON hoặc TXT");el("scriptImport").append(importBox);move("importPanel",importBox);
  const toolbar=node("div",undefined,"editor-toolbar");toolbar.id="editorToolbar";
  toolbar.append(el("meta"),el("write").parentElement,el("save").parentElement);
  el("desk").prepend(toolbar);
  const grid=node("div",undefined,"editor-grid");grid.id="editorGrid";
  const outline=node("nav");outline.id="sectionOutline";outline.setAttribute("aria-label","Mục lục đoạn lời dẫn");
  const scroll=node("div"),historyPanel=el("history");scroll.id="scriptScroller";scroll.append(el("editor"),historyPanel);
  const selectedExports=node("div",undefined,"actions");
  for(const format of ["txt","json"]) {const a=node("a","Xuất "+format.toUpperCase()+" bản đang đối chiếu");a.id="selected"+format;selectedExports.append(a);}
  historyPanel.prepend(selectedExports);
  const compare=node("aside");compare.id="comparisonPane";compare.hidden=true;
  compare.append(node("h2","Nguyên tác đang đọc"),action("Chọn bộ nguồn / nhập chương →",()=>showWorkspace("sources")));
  grid.append(outline,scroll,compare);el("desk").append(grid);
  const sourceReading=node("div");sourceReading.id="sourceReadingArea";
  const sourceImport=el("sourceImport").closest("details");sourceImport.open=false;
  let part=sourceImport.nextElementSibling;
  while(part && part.id!=="sourceLinkForm") {const next=part.nextElementSibling;sourceReading.append(part);part=next;}
  const home=node("div");home.id="sourceReaderHome";home.append(sourceReading);sourceImport.after(home);
  el("sourceReader").before(action("Văn bản liền mạch / từng đoạn",()=>{sourceContinuous=!sourceContinuous;showSourceRead(sourceRead);}));
  const sourceMeta=panel("sourceMetadata","Thông tin bộ nguồn");el("sourceCollectionForm").before(sourceMeta);move("sourceCollectionForm",sourceMeta);
  const readMeta=panel("sourceReadMetadata","Thông tin phiên bản nguồn và checksum");el("sourceStats").before(readMeta);move("sourceStats",readMeta);
  const links=panel("sourceReferences","Tham chiếu thủ công theo đúng phiên bản");el("sourceLinkForm").before(links);links.append(el("sourceLinkForm"),el("sourceLinks"));
  const context=panel("sourceSelection","Bộ nguồn của tập và xuất ngữ cảnh");el("sourceContextForm").before(context);
  context.append(el("sourceContextForm"),el("sourceIncludeGlossary").closest("label"),el("sourceExport"));
  const charGrid=node("div",undefined,"character-grid"),charList=node("div"),charDetail=node("div");charList.className="character-list";charDetail.className="character-detail";
  el("characterPanel").append(charGrid);charGrid.append(charList,charDetail);
  for(const id of ["characterFilters","characterCount"]) move(id,charList);
  charList.append(el("characterSelect").closest("label"),el("newCharacter"));el("characterSelect").size=12;
  const provenance=panel("characterProvenance","Danh tính, phạm vi và nguồn thông tin");
  for(const id of ["characterIdentity","characterScope","characterSources"]) move(id,provenance);
  charDetail.append(provenance,el("portraitPreview"),el("characterForm"),el("archiveCharacter"));
  const charTools=panel("characterTools","Nhập dữ liệu, kiểm tra và xuất theo chương");charDetail.append(charTools);
  charTools.append(el("characterImport").closest("details"),el("exportGlossary").parentElement,
    el("characterVersion").closest("label"),el("characterScan").parentElement,el("characterResults"));
  // Technical IDs and provenance remain available without occupying the default view.
  oldAside.remove();oldArticle.remove();
}
let sourceContinuous=false;
const originalShowSourceRead=showSourceRead;
showSourceRead=function(read) {
  originalShowSourceRead(read);
  if(sourceContinuous && read) {const p=sourceParagraph(read.passages.map(p=>p.text).join("\n\n"));p.className="continuous-source";el("sourceReader").replaceChildren(p);}
  else el("sourceReader").querySelectorAll("strong").forEach((n,i)=>{n.textContent="Đoạn ["+read.passages[i].label+"]";});
};
function showWorkspace(page,focus=true) {
  if(!studioPages[page]) page="script";
  const changed=studioPage!==page;
  if(changed)workspaceScroll.set(studioPage,window.scrollY);
  studioPage=page;
  for(const key of Object.keys(studioPages)) el("page-"+key).hidden=key!==page;
  document.querySelectorAll("[data-workspace]").forEach(b=>{if(b.dataset.workspace===page)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");});
  el("workspaceTitle").textContent=studioPages[page];document.title=studioPages[page]+" · AI Storytelling Studio";
  if(page!=="script") setFocusMode(false);
  const compare=page==="script" && el("compareSource").getAttribute("aria-pressed")==="true";
  el(compare ? "comparisonPane" : "sourceReaderHome").append(el("sourceReadingArea"));
  el("comparisonPane").hidden=!compare;el("editorGrid").classList.toggle("with-source",compare);
  history.replaceState(null,"","#"+page);
  if(changed)window.scrollTo(0,workspaceScroll.get(page)||0);
  if(page==="script")sizeEditors();
  if(focus)el("workspaceTitle").focus({preventScroll:true});
  if(page==="overview" && studioOverviewStale)return refreshStudioOverview();
  if(page==="production" && studioSourceStale)return refreshStudioSourceSummary();
}
function setFocusMode(active) {document.body.classList.toggle("focus-mode",active);el("focusMode").setAttribute("aria-pressed",String(active));el("focusMode").textContent=active ? "Thoát tập trung (Esc)" : "Chế độ tập trung";}
function setSidebar(compact) {document.body.classList.toggle("compact-sidebar",compact);el("compactSidebar").checked=compact;el("collapseSidebar").setAttribute("aria-expanded",String(!compact));remember("sidebar",compact ? "compact" : "wide");}
function updateStudioIndicators() {
  el("draftState").textContent=library.scriptDirty ? "● Lời dẫn chưa lưu" : library.current ? "✓ Lời dẫn đã lưu" : "Chưa có kịch bản";
  el("draftState").classList.toggle("unsaved",Boolean(library.scriptDirty));
  const count=library.formDirty?.size || 0,badge=el("studioVersions");
  badge.textContent=(badge.dataset.savedLabel || "Chưa chọn tập")+(count ? " · "+count+" biểu mẫu chưa lưu" : "");
  badge.classList.toggle("unsaved",Boolean(library.dirty));
}
function updateStudioDraft() {
  updateStudioIndicators();
  if(library.scriptDirty)measureDraft();
}
let measureSequence=0,measureTimer;
function measureDraft() {
  const sequence=++measureSequence,episode=library.episode;
  clearTimeout(measureTimer);
  measureTimer=setTimeout(async()=>{
    try {
      const result=await api("studio_measure",{texts:[...el("sections").querySelectorAll("textarea")].map(n=>n.value),wpm:Number(el("speed").value)||220});
      if(sequence!==measureSequence || episode!==library.episode || !library.scriptDirty)return;
      el("meta").textContent="Đang sửa · "+result.words+" đơn vị lời dẫn · Ước tính "+Math.floor(result.seconds/60)+" phút "+result.seconds%60+" giây";
    } catch {if(sequence===measureSequence && library.scriptDirty)el("meta").textContent="Chưa cập nhật được ước tính. Bản nháp vẫn được giữ.";}
  },250);
}
function renderOutline() {
  if(!library.current){el("sectionOutline").replaceChildren();return;}
  el("sectionOutline").replaceChildren(node("h2","Mục lục"),...Array.from(el("sections").children).map((label,i)=>{
    label.id="narration-"+i;const box=label.querySelector("textarea");
    box.setAttribute("aria-label",label.querySelector("span").textContent);
    const button=action("Đoạn "+(i+1),()=>{
      tab(false);const scroller=el("scriptScroller");scroller.scrollTop+=label.getBoundingClientRect().top-scroller.getBoundingClientRect().top-12;box.focus({preventScroll:true});
    },true);button.dataset.section=i;return button;
  }));
  sizeEditors();
}
function sizeEditors() {if(studioPage!=="script")return;el("sections").querySelectorAll("textarea").forEach(box=>{box.style.height="auto";box.style.height=Math.max(84,box.scrollHeight+2)+"px";});}
async function goStudioEpisode(story,season,episode,page="script") {
  if(story===library.story && (episode===library.episode || (episode===null && page==="library"))) {
    await showWorkspace(page);if(page==="library")el("storyDetails").open=true;return;
  }
  if(!leaveDraft())return;
  await reloadLibrary(story,season,episode,{search:"",archived:false,filter:""});await showWorkspace(page);
  if(page==="library")el("storyDetails").open=true;
}
function renderStudio(summary,info) {
  studioInfo=info;
  if(!library.current)showEstimate();
  const row=library.rows.find(r=>r.id===library.episode),production=JSON.parse(row?.production || "{}");
  el("studioVersions").dataset.savedLabel="Nháp: "+(row?.latest ? uxVersionLabel(row.latest) : "chưa có")+" · Sản xuất: "+(production.version ? uxVersionLabel(production.version) : "chưa ghim");
  el("productionEmpty").hidden=Boolean(row);el("productionContent").hidden=!row;
  document.querySelectorAll("[data-story-empty]").forEach(n=>n.hidden=Boolean(library.story));
  renderStudioOverview(summary);
  el("applicationInfo").replaceChildren(...Object.entries({"Ứng dụng":info.application,"Phiên bản":info.version,"SQLite schema":info.schema,"Tệp thư viện":info.database}).flatMap(([k,v])=>[node("dt",k),node("dd",v)]));
  renderStoryCards();renderOutline();updateStudioDraft();renderStudioSourceSummary(sourceState);
}
function renderStudioOverview(summary) {
  studioSummary=summary;studioOverviewStale=false;
  el("overviewSummaryStatus").textContent="";el("overviewSummaryStatus").hidden=true;
  el("overviewMetrics").replaceChildren(...[["Tác phẩm đang hoạt động",summary.stories],["Tập của tác phẩm đang hoạt động",summary.episodes],
    ["Đã có kịch bản",summary.scripted],["Đã duyệt bản sản xuất thủ công",summary.approved],["Tập có gói bàn giao",summary.handed_off],
    ["Chuẩn bị kịch bản hoàn tất",summary.preparation.done]].map(([label,count])=>{const c=node("div",undefined,"metric");c.append(node("span",label),node("strong",count));return c;}));
  el("recentWork").replaceChildren(...(summary.recent.length ? summary.recent.map(r=>{
    const card=node("div",undefined,"recent-row");card.append(node("div",r.story_title+" / "+r.season_title+" · Tập "+r.number),
      node("span","Bản mới nhất · "+r.created+" UTC", "muted"),action("Tiếp tục biên tập →",()=>goStudioEpisode(r.story,r.season,r.episode)));return card;
  }) : [node("p","Chưa có bản kịch bản. Tạo tác phẩm, mùa và tập rồi nhập lời dẫn để bắt đầu.","workspace-empty")]));
}
async function refreshStudioOverview() {
  try {renderStudioOverview(await api("studio_summary"));}
  catch {
    studioOverviewStale=true;el("overviewSummaryStatus").hidden=false;
    el("overviewSummaryStatus").textContent="Tổng quan chưa cập nhật: không tải được số liệu. Các số đang hiển thị đã cũ; mở lại Tổng quan để thử lại. Dữ liệu đã lưu và bản nháp được giữ.";
  }
}
function renderStudioSourceSummary(state,unavailable=false) {
  studioSourceStale=unavailable;
  const row=library.rows.find(r=>r.id===library.episode),production=JSON.parse(row?.production || "{}");
  el("productionSummary").querySelectorAll(".input-summary").forEach(n=>n.remove());
  const inputs=node("p",unavailable ? "Nguồn chưa cập nhật: không tải được lựa chọn đã lưu. Thông tin trước có thể đã cũ; mở lại Sản xuất để thử lại. Bản nháp được giữ." :
    "Phạm vi: "+(row?.chapters || "chưa khai báo")+
    " · "+(state.selection ? "Đã ghim bộ nguồn; xem trước để kiểm tra lại" : "Thiếu bộ nguồn đã ghim")+
    " · "+(production.version ? "Dùng đúng bản sản xuất đã lưu" : "Thiếu bản sản xuất"),"input-summary");inputs.id="productionSourceStatus";el("productionSummary").append(inputs);uxSetTechnical("productionSourceStatus",{unavailable,selection_revision:state?.selection_revision,selection:state?.selection});
}
async function refreshStudioSourceSummary() {
  const story=library.story,episode=library.episode;
  try {const state=await api("source_state",{story,episode});if(story===library.story && episode===library.episode)renderStudioSourceSummary(state);}
  catch {if(story===library.story && episode===library.episode)renderStudioSourceSummary(null,true);}
}
function renderStoryCards() {
  el("storyCards").replaceChildren(...visibleStories(library.stories).map(story=>{
    const card=node("div",undefined,"story-card"),metadata=JSON.parse(story.metadata),rows=library.rows.filter(r=>r.story===story.id);
    if(story.has_cover){const img=node("img");img.src="/cover?story="+encodeURIComponent(story.id);img.alt="Bìa "+story.title;card.append(img);}else card.append(node("div",story.title.slice(0,1),"cover-placeholder"));
    const detail=node("div");detail.append(node("h2",story.title),node("p",[metadata.language,story.archived ? "Lưu trữ" : "Đang hoạt động",rows.length+" tập"].filter(Boolean).join(" · "),"muted"),
      node("p",metadata.alternatives || metadata.description || "Chưa có mô tả"),action("Mở tác phẩm →",()=>goStudioEpisode(story.id,null,null,"library")));card.append(detail);return card;
  }));
  if(!el("storyCards").children.length)el("storyCards").append(node("p","Không có tác phẩm phù hợp. Thử đổi tìm kiếm hoặc tạo tác phẩm đầu tiên.","workspace-empty"));
  el("episodeList").replaceChildren(...episodeRows(library.rows,library.story,library.season).map(row=>{
    const p=JSON.parse(row.production),item=node("div",undefined,"episode-row");item.append(node("div","Tập "+row.number+(row.title ? " · "+row.title : "")),
      node("span",(row.chapters || "Chưa khai báo chương")+" · "+(states[p.script] || states.todo)+" · Nháp "+(row.latest ? "đã có bản lưu" : "chưa có"),"muted"),
      action("Mở kịch bản →",()=>goStudioEpisode(row.story,row.season,row.id)));return item;
  }));
  setLibraryView(preference("library-view","grid"));
}
function setLibraryView(view) {el("storyCards").classList.toggle("compact-list",view==="list");el("gridView").setAttribute("aria-pressed",String(view!=="list"));el("listView").setAttribute("aria-pressed",String(view==="list"));}
assembleStudio();
el("theme").value=preference("theme","light")==="dark" ? "dark" : "light";document.documentElement.dataset.theme=el("theme").value;
setSidebar(preference("sidebar","wide")==="compact");
bind("theme","change",()=>{document.documentElement.dataset.theme=el("theme").value;remember("theme",el("theme").value);});
bind("compactSidebar","change",()=>setSidebar(el("compactSidebar").checked));
bind("collapseSidebar","click",()=>setSidebar(!document.body.classList.contains("compact-sidebar")));
bind("overviewLibrary","click",()=>showWorkspace("library"));
el("newSourceCollection").addEventListener("click",()=>{el("sourceMetadata").open=true;});
bind("focusMode","click",()=>setFocusMode(!document.body.classList.contains("focus-mode")));
bind("compareSource","click",()=>{el("compareSource").setAttribute("aria-pressed",String(el("compareSource").getAttribute("aria-pressed")!=="true"));showWorkspace("script",false);});
for(const [id,view] of [["gridView","grid"],["listView","list"]])bind(id,"click",()=>{remember("library-view",view);setLibraryView(view);});
el("sections").addEventListener("input",updateStudioDraft);
document.querySelector("main").addEventListener("input",updateStudioIndicators);
el("sections").addEventListener("input",sizeEditors);
el("sections").addEventListener("focusin",e=>{const label=e.target.closest(".section");document.querySelectorAll("[data-section]").forEach(b=>{if(label?.id==="narration-"+b.dataset.section)b.setAttribute("aria-current","true");else b.removeAttribute("aria-current");});});
window.addEventListener("resize",sizeEditors);
window.addEventListener("keydown",e=>{if(e.key==="Escape")setFocusMode(false);if((e.ctrlKey || e.metaKey) && e.key.toLowerCase()==="s"){e.preventDefault();if(studioPage==="script" && library.current && library.scriptDirty && !el("save").disabled)el("save").click();}});
showWorkspace(location.hash.slice(1),false);
