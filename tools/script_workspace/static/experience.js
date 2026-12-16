/* Product composition over existing forms and exact domain snapshots; no copied drafts. */
const ux={step:"prepare",mode:"selected",selected:null,selectedSignature:null,active:null,sequence:0,scope:null,search:null};
const uxPageNames={library:"Thư viện truyện",sources:"Nguyên tác",characters:"Thế giới truyện",intelligence:"Sự kiện và bằng chứng",workbench:"Viết với AI",script:"Bản thảo",quality:"Duyệt chất lượng",production:"Xuất bản thảo",overview:"Tổng quan",settings:"Cài đặt"};
function uxWrap(id,title,open=false){const element=el(id),target=element.closest("label")||element,d=panel("",title);d.removeAttribute("id");d.className="ux-advanced-fields";d.open=open;target.before(d);d.append(target);return d;}
function uxTechnicalView(id,title="Kiểm tra dữ liệu kỹ thuật"){
  const element=el(id);if(!element||element.dataset.uxInspected)return;
  element.dataset.uxInspected="true";
  const parent=element.parentElement;
  if(parent.tagName==="DETAILS"&&parent.querySelector("summary")&&parent.children.length<=2){parent.open=false;parent.classList.add("technical-inspection");return;}
  const details=uxWrap(id,title);details.className="technical-inspection";
}
function uxSetSummary(id,value){const raw=el(id);if(!raw)return;let summary=el(id+"Readable");if(!summary){summary=node("div",undefined,"ux-summary");summary.id=id+"Readable";raw.closest("details")?.before(summary);}const signature=JSON.stringify(value);if(summary.dataset.signature===signature)return;summary.dataset.signature=signature;summary.replaceChildren();if(value!==null&&value!==undefined)summary.append(uxReadable(value));}
function uxParseSummary(id){const raw=el(id);if(!raw||raw.dataset.uxContent===raw.textContent)return;raw.dataset.uxContent=raw.textContent;let value;try{value=JSON.parse(raw.textContent);}catch{value=raw.textContent||null;}
  if(id==="wbOutputReport"&&value&&typeof value==="object")value=Object.fromEntries(["filename","valid","error","narration_units","sections","length_compliant","contract"].filter(k=>value[k]!==undefined).map(k=>[k,value[k]]));
  if(id==="wbPromotionReport"&&value&&typeof value==="object")value={candidate:wbArtifactLabel(wb.state.items.find(i=>i.id===value.candidate)||{}),scope:uxScopeLabel(value.scope),parent:value.parent?"Tạo bản mới theo bản biên tập đã lưu; pin sản xuất giữ nguyên":"Tạo bản biên tập đầu tiên",contract:value.contract,provenance:value.provenance?.input_provenance?.label};
  if(id==="qcComparison"&&value&&typeof value==="object"){const report=id=>qc.catalog.reports.find(r=>r.id===id);value={previous_report:report(value.previous)?uxReportLabel(report(value.previous)):"Báo cáo trước",current_report:report(value.current)?uxReportLabel(report(value.current)):"Báo cáo đang đối chiếu",matches:value.matches.map((m,i)=>({item:i+1,match:m.match==="exact_unique"?"Khớp duy nhất theo quy tắc":"Mới hoặc còn mơ hồ",current_status:qcStates[m.current_status],previous_status:m.previous_status?qcStates[m.previous_status]:"Chưa có đối chiếu duy nhất"})),notice:"Không tự chuyển trạng thái duyệt; định danh phát hiện giữ nguyên trong chi tiết."};}
  if(typeof value==="string"&&/[a-f0-9]{32}/i.test(value))value="Đã cập nhật kết quả. Danh tính chính xác nằm trong nâng cao.";
  uxSetSummary(id,value);}
function uxStep(step){ux.step=step;for(const name of ["prepare","response","compare"]){el("uxStep-"+name).hidden=name!==step;el("uxStepButton-"+name).setAttribute("aria-pressed",String(name===step));}remember("writing-step",step);}
function uxCompose(){
  const status=node("span");status.id="activityStatus";status.setAttribute("role","status");status.setAttribute("aria-live","polite");document.querySelector("body>header").append(status);
  const skip=node("a","Đến bản thảo");skip.href="#scriptHome";skip.className="skip-link";document.body.prepend(skip);
  const nav=el("workspaceNav"),utility=node("nav");utility.id="utilityNav";utility.setAttribute("aria-label","Tiện ích Studio");el("sidebar").append(utility);
  for(const key of ["library","sources","characters","workbench","script","quality","production"]){const button=document.querySelector('[data-workspace="'+key+'"]');button.querySelector(".nav-label").textContent=uxPageNames[key];button.title=uxPageNames[key];button.setAttribute("aria-label",uxPageNames[key]);nav.append(button);studioPages[key]=uxPageNames[key];}
  for(const key of ["overview","settings"]){const button=document.querySelector('[data-workspace="'+key+'"]');utility.append(button);}
  const world=node("nav");world.id="worldTabs";world.hidden=true;world.setAttribute("aria-label","Thế giới truyện");
  world.append(action("Nhân vật và cách đọc",()=>showWorkspace("characters")),document.querySelector('[data-workspace="intelligence"]'));el("globalMessage").after(world);
  const errors=node("div");errors.id="errorDetails";el("globalMessage").append(errors);
  const inspector=node("aside");inspector.id="uxInspector";inspector.hidden=true;inspector.setAttribute("aria-label","Kiểm tra nguồn và ngữ cảnh");
  inspector.innerHTML=`<div class="inspector-heading"><h2 tabindex="-1" id="uxInspectorTitle">Nguồn và ngữ cảnh</h2><button id="uxInspectorClose" aria-label="Đóng bảng ngữ cảnh">Đóng</button></div><p class="ux-subtitle">Xem điều gì đã chọn hoặc chuẩn bị. Không suy ra provider đã sử dụng.</p><label>Đang kiểm tra<select id="uxContextMode"></select></label><button id="uxContextRefresh">Đọc lại đúng dữ liệu đã lưu</button><p id="uxContextStatus" class="ux-state" role="status"></p><div id="uxContextBody"></div><div id="uxEvidenceBody"></div>`;
  el("selectionBar").after(inspector);
  const inspect=action("Nguồn & ngữ cảnh",()=>uxOpenInspector());inspect.id="uxInspectButton";inspect.setAttribute("aria-controls","uxInspector");inspect.setAttribute("aria-expanded","false");el("selectionBar").append(inspect);
  const writing=action("Viết với AI →",()=>showWorkspace("workbench"));writing.id="uxGoWriting";el("focusMode").before(writing);
  const exports=panel("uxDraftExports","Xuất đúng bản nháp đã lưu");exports.append(el("txt"),document.createTextNode(" · "),el("json"));el("save").after(exports);
  el("save").textContent="Lưu bản mới";el("write").textContent="Lời dẫn";el("versions").textContent="So sánh & lịch sử";
  const emptyActions=node("div",undefined,"ux-empty-actions");emptyActions.id="uxEmptyActions";emptyActions.append(action("Tạo / chọn truyện",()=>showWorkspace("library")),action("Nhập kịch bản sẵn có",()=>{el("scriptImportBox").open=true;el("file").focus();}),action("Chuẩn bị viết với AI",()=>showWorkspace("workbench")));el("scriptEmpty").append(emptyActions);
  const create=action("Tạo truyện có hướng dẫn",()=>{el("batchPanel").open=true;el("bootstrapSteps").open=true;el("bootTitle").focus();});create.id="uxCreateStory";el("libraryActions").prepend(create);
  const seasonLabel=el("seasons").closest("label");seasonLabel.firstChild.textContent="Mùa / nhóm tập";
  uxWrap("storyId","Danh tính nguồn cố định");
  uxWrap("wbRunForm","Ghi chú phiên và thông tin thực hiện tự khai");uxWrap("wbRatings","Các tiêu chí biên tập bổ sung");
  uxWrap("wbProvenance","Xuất xứ của phản hồi · giữ điều chưa biết");
  const wbParts=[el("wbConfig").closest("details"),el("wbScopeReport").closest("details"),el("wbPrompt").closest("details"),el("wbRuns").closest("details"),el("wbCandidates").closest("details"),el("wbCompare").closest("details")];
  const steps=node("nav",undefined,"ux-steps");steps.setAttribute("aria-label","Các bước viết với AI");
  for(const [key,label] of [["prepare","1 · Chuẩn bị"],["response","2 · Nhận phản hồi"],["compare","3 · Đọc & so sánh"]]){const b=action(label,()=>uxStep(key),true);b.id="uxStepButton-"+key;steps.append(b);const p=node("section",undefined,"ux-step");p.id="uxStep-"+key;el("wbBody").append(p);}
  el("wbBody").prepend(steps);
  el("uxStep-prepare").append(wbParts[0],wbParts[1],wbParts[2]);el("uxStep-response").append(wbParts[3]);el("uxStep-compare").append(wbParts[4],wbParts[5]);
  for(const d of wbParts)d.open=true;
  wbParts[0].querySelector("summary").textContent="Bạn muốn viết gì?";wbParts[1].querySelector("summary").textContent="Nguồn của tác vụ";wbParts[2].querySelector("summary").textContent="Gửi thủ công ra ứng dụng AI";wbParts[3].querySelector("summary").textContent="Phiên viết và phản hồi";wbParts[4].querySelector("summary").textContent="Các bản viết độc lập";
  const outputActions=node("div",undefined,"ux-inline-actions");outputActions.append(el("wbCopy"),el("wbPromptDownload"),el("wbPackage"),action("Kiểm tra ngữ cảnh",()=>uxOpenInspector("task")));steps.after(outputActions);
  const historical=action("Nhập bản cũ — chưa rõ input gốc",()=>{el("wbOrigin").value="historical_unknown";el("wbOrigin").dispatchEvent(new Event("input",{bubbles:true}));uxStep("prepare");el("wbOrigin").focus();});historical.id="uxHistoricalImport";outputActions.append(historical);
  const wbSettings=el("wbLanguage").closest(".settings-grid"),advanced=panel("uxWritingOptions","Giọng kể, giới hạn và định dạng nâng cao");advanced.className="ux-advanced-fields";wbSettings.before(advanced);advanced.append(wbSettings);
  // Keep the existing target input visible; moving it does not change defaults.
  el("wbTemplateLabel").after(el("wbTarget").closest("label"));
  for(const id of ["wbHistoricalInputs","wbOriginalAttested","wbHistoricalNotes"])el(id).closest("label").dataset.uxHistorical="true";
  uxStep(["prepare","response","compare"].includes(preference("writing-step","prepare"))?preference("writing-step","prepare"):"prepare");
  const qcSettings=el("qcMinimum").closest(".settings-grid"),qcAdvanced=panel("uxQualityOptions","Tùy chỉnh các quy tắc kiểm tra");qcAdvanced.className="ux-advanced-fields";qcSettings.before(qcAdvanced);qcAdvanced.append(qcSettings,el("qcTerminology").closest("label"));
  el("qcTarget").closest("label").firstChild.textContent="Bản cần đọc duyệt";
  el("qcCriticPreview").closest("details").open=false;
  const retrievalOptions=el("miStrategy").closest(".settings-grid"),retrievalAdvanced=panel("uxRetrievalOptions","Engine và giới hạn truy xuất");retrievalAdvanced.className="ux-advanced-fields";retrievalOptions.before(retrievalAdvanced);retrievalAdvanced.append(retrievalOptions);
  const miLoad=el("miLoad");miLoad.textContent="Mở sự kiện và bằng chứng";
  const researchNote=el("page-intelligence").querySelector(".intro");researchNote.before(node("p","Thông tin, sự kiện và quan hệ từ các tệp bạn đã nhập. Chỉ đọc đến chương đã chọn; diễn giải vẫn cần đối chiếu nguyên tác.","intro"));researchNote.id="uxResearchStatus";uxWrap("uxResearchStatus","Giới hạn của dữ liệu và trạng thái nghiên cứu");
  const inspectRetrieved=action("Kiểm tra ngữ cảnh truy xuất",()=>uxOpenInspector("retrieved"));inspectRetrieved.id="uxInspectRetrieved";el("miSearch").after(inspectRetrieved);
  const inspectEvidence=action("Đọc gói đang xem trước",()=>uxOpenInspector("evidence-preview"));inspectEvidence.id="uxInspectEvidence";el("miContextCreate").after(inspectEvidence);
  const inspectQuality=action("Nguồn đúng báo cáo đang mở",()=>uxOpenInspector("quality"));inspectQuality.id="uxInspectQuality";el("qcOpen").after(inspectQuality);
  for(const pre of document.querySelectorAll(".workspace pre"))uxTechnicalView(pre.id);
  uxWrap("wbPrompt","Prompt đầy đủ · giữ nguyên UTF-8");
  el("wbArtifactRead").closest("details").querySelector("summary").textContent="Bản ghi và cấu trúc gốc";
  // Existing actions and exact comparison/pin exports are kept in place.
  uxWrap("applicationInfo","Phiên bản ứng dụng và đường dẫn thư viện");
}
function uxSignature(){return JSON.stringify([library.story,library.episode,sourceState.selection_revision,sourceState.selection,sourceState.collections]);}
function uxModes(){
  const selected=el("uxContextMode").value||ux.mode,choices=[["selected","Nguồn đã lưu cho tập hiện tại"]];
  if(wb.displaySnapshot)choices.push(["task",wb.displayRun?"Tác vụ đã lưu đang hiển thị":"Bản xem trước tác vụ đang hiển thị"]);
  if(mi.searchResult)choices.push(["retrieved","Kết quả truy xuất · chưa ghim vào tác vụ"]);
  if(mi.contextPreview)choices.push(["evidence-preview","Bản xem trước gói bằng chứng"]);
  if(mi.package)choices.push(["evidence","Gói bằng chứng đã lưu đang mở"]);
  if(qc.report)choices.push(["quality","Nguồn đúng báo cáo chất lượng đang mở"]);
  if(ux.active&&selected===ux.active.mode&&!choices.some(c=>c[0]===selected))choices.push([selected,"Bản đang xem đã cũ — chọn lại dữ liệu để tiếp tục"]);
  el("uxContextMode").replaceChildren(...choices.map(([value,label])=>option(label,value)));el("uxContextMode").value=choices.some(c=>c[0]===selected)?selected:"selected";
}
function uxCurrentValue(mode){return mode==="task"?wb.displaySnapshot:mode==="retrieved"?mi.searchResult:mode==="evidence"?mi.package?.payload:mode==="evidence-preview"?mi.contextPreview?.payload:mode==="quality"?qc.report?.payload:null;}
function uxMemoryScope(){return mi.scope?[mi.scope.story,mi.scope.episode,mi.scope.collection,mi.scope.cutoff].join("|"):null;}
function uxSyncActive(){
  const active=ux.active;if(!active||el("uxInspector").hidden||active.mode==="selected")return;
  if(active.memoryScope&&active.memoryScope!==uxMemoryScope()){++ux.sequence;ux.active=null;el("uxContextBody").replaceChildren();el("uxEvidenceBody").replaceChildren();uxInspectorState("Đã đổi phạm vi Thế giới truyện. Đọc lại đúng dữ liệu; nội dung ngoài cutoff mới đã được ẩn.","stale");return;}
  const value=uxCurrentValue(active.mode);
  if(!value){uxInspectorState("Đầu vào đã thay đổi. Bảng đang giữ kết quả cũ để tham khảo; chọn lại dữ liệu trước khi tiếp tục.","stale");return;}
  if(active.mode==="task"&&!wb.displayRun&&!wb.preview){uxInspectorState("Cấu hình đã đổi. Bản xem trước đang giữ chỉ để tham khảo; xem trước lại trước khi sao chép hoặc xác nhận.","stale");return;}
  if(active.mode==="quality"&&active.value.target===value.target||active.value===value)return;
  try{const stage=active.mode==="task"?(wb.displayRun?"prepared":"preview"):active.stage;ux.mode=active.mode;uxCommitInspector(active.mode==="quality"?{...value,scope:value.target.scope}:value,stage);uxInspectorState("Đã cập nhật bảng theo đúng dữ liệu đang hiển thị. Chưa xác minh provider đã dùng hoặc diễn giải đúng nguồn.");}
  catch{uxInspectorState("Bảng chưa cập nhật được theo dữ liệu mới. Kết quả cũ được giữ; chọn Đọc lại trước khi tiếp tục.","stale");}
}
function uxInspectorState(message,state="success"){el("uxContextStatus").textContent=message;el("uxContextStatus").dataset.state=state;}
async function uxOpenInspector(mode){
  uxModes();if(mode&&![...el("uxContextMode").options].some(o=>o.value===mode))throw Error("Chưa có dữ liệu này để kiểm tra. Xem trước tác vụ, chạy truy xuất hoặc mở đúng báo cáo trước.");
  if(mode)el("uxContextMode").value=mode;
  else if(!mode&&studioPage==="workbench"&&wb.displaySnapshot)el("uxContextMode").value="task";
  el("uxInspector").hidden=false;document.body.classList.add("inspector-open");el("uxInspectButton").setAttribute("aria-expanded","true");remember("context-panel","open");
  await uxLoadInspector();uxFocus(el("uxInspectorTitle"));
}
function uxFocus(target){ux.pendingFocus=target;if(!document.querySelector("main").inert){target.focus({preventScroll:true});ux.pendingFocus=null;}}
function uxCloseInspector(){el("uxInspector").hidden=true;document.body.classList.remove("inspector-open");el("uxInspectButton").setAttribute("aria-expanded","false");remember("context-panel","closed");uxFocus(el("uxInspectButton"));sizeEditors();}
async function uxLoadInspector(){
  const sequence=++ux.sequence,story=library.story,episode=library.episode,mode=el("uxContextMode").value;
  ux.mode=mode;uxInspectorState("Đang đọc đúng dữ liệu đã chọn…","loading");
  try{
    let value,stage;
    if(mode==="selected"){
      if(!episode)throw Error("Chọn hoặc tạo một tập trước khi kiểm tra nguồn.");
      value=await api("studio_context",{story,episode,expected:sourceDisplayedSelectionRevision});stage="selected";
    }else if(mode==="task"){value=wb.displaySnapshot;if(!value)throw Error("Xem trước hoặc mở một tác vụ trước.");stage=wb.displayRun?"prepared":"preview";}
    else if(mode==="retrieved"){value=mi.searchResult;if(!value)throw Error("Chạy truy xuất trong Thế giới truyện trước.");stage="retrieved";}
    else if(mode==="quality"){value={...qc.report.payload,scope:qc.report.payload.target.scope};stage="quality";}
    else {value=mode==="evidence"?mi.package?.payload:mi.contextPreview?.payload;if(!value)throw Error("Mở hoặc xem trước gói bằng chứng trước.");stage=mode==="evidence"?"evidence":"evidence-preview";}
    if(sequence!==ux.sequence||story!==library.story||episode!==library.episode)return;
    uxCommitInspector(value,stage);if(mode==="selected"){ux.selected=value;ux.selectedSignature=uxSignature();}uxInspectorState(({selected:"Nguồn đã chọn — chưa phải tác vụ đã chuẩn bị.",preview:"Bản xem trước — chưa lưu thành tác vụ.",prepared:"Tác vụ đã lưu — nội dung bất biến, chưa có bằng chứng provider đã dùng.",retrieved:"Đã truy xuất — chưa đồng nghĩa đã chọn vào gói hoặc gửi cho provider.",evidence:"Gói bằng chứng đã lưu — chưa đồng nghĩa đã dùng trong tác vụ.","evidence-preview":"Gói bằng chứng đang xem trước — chưa lưu.",quality:"Nguồn của báo cáo đã lưu — không phải bằng chứng đã dùng để sinh bản lịch sử."})[stage]+(stage==="quality"?" "+qcFreshness(qc.report):""));
  }catch(error){if(sequence===ux.sequence){el("uxContextMode").value=ux.active?.mode||mode;uxInspectorState("Không đọc được ngữ cảnh mới. "+uxMessage(error.message)+" Bản đã hiển thị và mọi nháp vẫn được giữ.","error");}throw error;}
}
function uxReadonly(title,text,open=false){const d=panel("",title);d.removeAttribute("id");d.open=open;const box=node("textarea");box.readOnly=true;box.rows=8;box.value=text;box.setAttribute("aria-label",title);d.append(box);return d;}
function uxPaged(parent,items,render,size=20){let offset=0;const more=action("Xem thêm",append,true);function append(){more.remove();for(const item of items.slice(offset,offset+size))parent.append(render(item));offset+=size;if(offset<items.length){more.textContent="Xem thêm (còn "+(items.length-offset)+")";more.className="ux-pagination";parent.append(more);}}append();}
function uxCommitInspector(value,stage){
  const task=stage==="prepared"||stage==="preview",pack=stage.startsWith("evidence"),ctx=pack?value.current_episode_source:value.context,
    retrieval=pack?value.retrieval:stage==="retrieved"?value:value.memory_evidence_binding?.retrieval,
    recap=pack?value.historical_recap:value.memory_evidence_binding?.historical_recap,files=ctx?.files||{},scope=value.scope,
    cutoff=pack?value.cutoff:stage==="retrieved"?value.configuration.cutoff:Number(scope?.chapters?.split(/[–-]/).at(-1))||null;
  const binding=task?{run:wb.displayRun,input_sha256:wb.displayRun===wb.run?.id?wb.run.sha256:null,prompt_sha256:value.prompt_sha256}:stage==="evidence"?{package:mi.package.id,sha256:mi.package.sha256}:stage==="quality"?{report:qc.report.id,sha256:qc.report.sha256}:null;
  const active={value,stage,mode:ux.mode,story:library.story,episode:library.episode,cutoff,context:ctx,binding,memoryScope:pack||stage==="retrieved"?uxMemoryScope():null};
  const body=node("div");
  function commit(){ux.active=active;el("uxContextBody").replaceChildren(...body.childNodes);el("uxEvidenceBody").replaceChildren();}
  body.append(node("h3",stage==="retrieved"||pack&&!scope?"Phạm vi kiểm tra độc lập":uxScopeLabel(scope)),node("p",cutoff?"Chỉ được biết đến hết chương "+cutoff:"Chưa có cutoff được xác minh."));
  if(stage==="retrieved"){uxRenderRetrieval(retrieval,body);body.append(uxDetails("Snapshot truy xuất chính xác",value));commit();return;}
  if(stage==="quality"&&value.context_error)body.append(node("p",uxMessage(value.context_error),"ux-warning"),uxDetails("Lỗi nguồn nguyên gốc",value.context_error));
  if(task&&value.origin?.startsWith("historical")){
    body.append(node("p",uxText(value.origin),"ux-warning"),node("p",value.historical_notes||"Không suy đoán ngữ cảnh sinh phản hồi."));
    if(value.original_input_artifacts?.length)body.append(uxReadable(value.original_input_artifacts.map(f=>({filename:f.filename,note:"Input do người dùng cung cấp, chưa xác minh provider đã dùng",utf8_bytes:f.size??f.bytes_length??"Chưa biết"}))));
    body.append(uxDetails("Xuất xứ lịch sử chính xác",{binding,snapshot:value}));commit();return;
  }
  const parts=[];
  for(const [filename,title] of [["current.txt","Nguồn đầy đủ của tập"],["history.txt","Nguyên tác chương trước — không phải recap"],["glossary.json",stage==="selected"?"Nhân vật khả dụng trong cutoff — chưa chọn vào tác vụ":"Nhân vật và quy tắc tên trong cutoff"]])if(files[filename]!==undefined)parts.push({filename,title,text:files[filename],...uxSize(files[filename])});
  const composition=node("div",undefined,"context-composition");composition.setAttribute("aria-hidden","true");for(const p of parts){const bar=node("span");bar.style.flexGrow=String(Math.max(p.bytes,1));bar.title=p.title+": "+p.bytes+" byte";composition.append(bar);}body.append(composition);
  const table=node("table",undefined,"context-sizes");const caption=node("caption","Các tệp nguồn UTF-8 — không phải toàn bộ prompt, token hay điểm chất lượng");table.append(caption);const head=node("tr");head.append(node("th","Thành phần"),node("th","Ký tự"),node("th","Byte"));table.append(head);
  for(const p of parts){const row=node("tr");row.append(node("td",p.title),node("td",p.characters),node("td",p.bytes));table.append(row);}body.append(table);
  if(task&&typeof value.prompt==="string"){const size=uxSize(value.prompt),est=value.token_estimate?.prompt;body.append(node("p","Prompt đầy đủ: "+size.characters+" ký tự · "+size.bytes+" byte."+(est?" Ước tính thô: ~"+est.estimated_tokens+" token (khoảng "+est.range_low+"–"+est.range_high+", không phải bộ đếm nhà cung cấp).":" Có thể chứa phần lặp/serialization; không cộng các khối riêng để suy ra token.")));}
  for(const p of parts){
    if(p.filename==="glossary.json"){
      const d=panel("","Nhân vật liên quan");d.removeAttribute("id");try{const glossary=JSON.parse(p.text);d.append(uxReadable(glossary.characters||[]));if(!glossary.characters?.length)d.append(node("p","Chưa có nhân vật đủ điều kiện trong cutoff."));}catch{d.append(node("p","Không diễn giải được glossary; xem nguyên nội dung trong nâng cao."));}d.append(uxDetails("Glossary nguyên nội dung",p.text));body.append(d);
    }else body.append(uxReadonly(p.title,p.text));
  }
  if(!files["current.txt"])body.append(node("p","Chưa kèm nguồn đầy đủ của tập trong dữ liệu này.","ux-warning"));
  if(recap?.length){const d=panel("","Recap lịch sử nhập từ Brief — diễn giải chưa xác minh");d.removeAttribute("id");const size=uxSize(JSON.stringify(recap,null,2));d.append(node("p",size.characters+" ký tự · "+size.bytes+" byte ở biểu diễn JSON của bảng này; chưa phải kích thước phần prompt."),uxReadable(recap.map(r=>({chapter:r.chapter,summary:r.summary,ending_state:r.ending_state,unknowns:r.unknowns}))));body.append(d);}else body.append(node("p","Không có recap được sinh trong dữ liệu đang xem. Không thay bằng nguồn hoặc trí nhớ hiện tại."));
  const notes=pack?value.owner_notes:value.notes??value.memory_evidence_binding?.owner_notes;if(notes){const size=uxSize(notes);body.append(node("p","Ghi chú: "+size.characters+" ký tự · "+size.bytes+" byte UTF-8."),uxReadonly("Ghi chú tự cung cấp — chưa xác minh",notes));}
  if(retrieval)uxRenderRetrieval(retrieval,body);else body.append(node("p","Chưa kèm kết quả truy xuất trong dữ liệu này. Có thể truy xuất trong Thế giới truyện; kết quả không tự đi vào tác vụ."));
  if(ctx?.manifest){body.append(uxDetails("Danh tính nguồn, byte, revision và locator",ctx.manifest));const form=node("form");form.id="uxInspectorQuery";form.append(Object.assign(node("input"),{type:"search",placeholder:"Tìm trong nguồn đã ghim",ariaLabel:"Tìm trong nguồn đã ghim",value:ux.search||""}),Object.assign(node("button","Tìm nguồn"),{type:"submit"}));form.addEventListener("submit",e=>{e.preventDefault();perform(()=>uxSearchSource(form.querySelector("input").value));});body.insertBefore(form,body.children[2]||null);}
  if(task&&value.prompt)body.append(uxReadonly("Nâng cao · prompt chuẩn bị đầy đủ",value.prompt));
  body.append(uxDetails("Danh tính và toàn bộ snapshot đang kiểm tra",{binding,snapshot:value}));
  commit();
}
function uxEvidenceCard(p){const card=node("section",undefined,"evidence-card");card.append(node("h3","Chương "+(p.binding?.chapter??p.chapter??"?")+" · đoạn "+(p.label||p.passage?.label||"đã ghim")),node("p",p.text),action("Đọc nguyên chương gốc",()=>uxOriginalChapter(p)),uxDetails("Định vị và loại byte chính xác",p));return card;}
function uxRenderRetrieval(r,parent){
  const size=uxSize(JSON.stringify(r,null,2));parent.append(node("p","Snapshot truy xuất ở biểu diễn JSON: "+size.characters+" ký tự · "+size.bytes+" byte. Bao gồm mục bị bỏ và metadata; không phải phần đã gửi cho provider."));
  parent.append(node("h3","Truy xuất bằng chứng"),node("p","Câu hỏi: "+r.configuration.query),node("p","Engine thực: "+(r.configuration.strategy==="brief_bm25_v1"?"BM25 lexical trên Brief":"Dossier theo tên — không có rank/score")));
  parent.append(node("p",r.results.length+" mục khớp · "+r.evidence.length+" passage được chọn · "+r.omitted.length+" passage bị bỏ do giới hạn."));
  parent.append(node("p",r.limitation,"ux-warning"),uxReadable({advisory:r.advisory.status,flags:r.advisory.flags}));
  const hits=node("div");const byId=new Map(r.evidence.map(p=>[p.id,p]));
  uxPaged(hits,r.results,item=>{const card=node("section",undefined,"evidence-card");card.append(node("h3",uxText(item.kind)+" · chương "+item.chapter),node("p",item.text),node("p",miEpistemic[item.epistemic]||item.epistemic),node("p",item.complete_evidence_selected?"Đã chọn đủ passage viện dẫn — chưa chứng minh diễn giải đúng":"Thiếu passage viện dẫn — cần kiểm tra giới hạn"));for(const id of item.evidence){const p=byId.get(id);if(p)card.append(action("Đọc đoạn nguồn "+(p.label||""),()=>uxShowEvidence(p)));}card.append(uxDetails("Rank / score thực và binding",item));return card;});parent.append(hits);
  const selected=panel("","Các passage đã chọn");selected.removeAttribute("id");uxPaged(selected,r.evidence,uxEvidenceCard);parent.append(selected);
  for(const [name,title] of [["omitted","Passage bị bỏ và lý do"],["excluded","Artifact không đủ điều kiện"]]){const d=panel("",title+" ("+r[name].length+")");d.removeAttribute("id");d.append(uxReadable(r[name]));parent.append(d);}
  parent.append(uxDetails("Query, engine, ngân sách và corpus đã dùng",{configuration:r.configuration,corpus_snapshot:r.corpus_snapshot,advisory:r.advisory}));
}
function uxShowEvidence(p){
  if(!ux.active||p.binding&&p.binding.chapter>ux.active.cutoff)throw Error("Đoạn nguồn ngoài cutoff đang kiểm tra; đọc lại đúng ngữ cảnh.");
  el("uxEvidenceBody").replaceChildren(uxEvidenceCard(p));el("uxEvidenceBody").scrollIntoView({block:"nearest"});
}
async function uxOriginalChapter(p){
  const active=ux.active, binding=p.binding||p.locator;if(!active||!binding||binding.story!==library.story||binding.chapter>active.cutoff)throw Error("Thiếu danh tính nguồn trong cutoff; mở đúng ngữ cảnh trước.");
  const sequence=ux.sequence,result=await api("source_original",{story:binding.story,collection:binding.collection,revision:binding.revision});
  if(sequence!==ux.sequence||active!==ux.active||active.episode!==library.episode)return;
  const text=new TextDecoder("utf-8",{fatal:true}).decode(Uint8Array.from(atob(result.bytes),c=>c.charCodeAt(0)));
  el("uxEvidenceBody").replaceChildren(node("h3","Nguyên chương "+binding.chapter+" — byte gốc"),node("p","Nguồn gốc và nguồn đã chuẩn bị có thể khác bố cục. Nhãn vị trí giống nhau không chứng minh cùng passage."),uxReadonly("Đọc byte nguồn gốc",text,true),uxDetails("Binding của evidence và hash nguồn gốc",{binding,sha256:result.sha256}));
}
async function uxSearchSource(query){
  if(!query.trim())throw Error("Nhập từ hoặc câu cần tìm trong nguồn.");
  const active=ux.active,manifest=active?.context?.manifest;if(!manifest)throw Error("Mở dữ liệu có nguồn đã ghim trước.");
  if(active.mode!=="selected"&&active.mode!=="quality"&&uxCurrentValue(active.mode)!==active.value)throw Error("Bảng ngữ cảnh đã cũ. Đọc lại đúng dữ liệu đang hiển thị trước khi tìm.");
  if(active.stage==="selected"&&ux.selectedSignature!==uxSignature())throw Error("Nguồn đã đổi. Đọc lại ngữ cảnh trước khi tìm.");
  const sequence=ux.sequence,results=await api("source_search",{story:active.story,collection:manifest.collection.id,revisions:manifest.documents.map(d=>d.revision),query});
  if(sequence!==ux.sequence||active!==ux.active)return;ux.search=query;
  const box=el("uxEvidenceBody");box.replaceChildren(node("h3",results.length+" đoạn khớp trong nguồn đã ghim"));
  uxPaged(box,results,hit=>uxEvidenceCard({...hit.passage,chapter:hit.chapter,binding:{story:active.story,collection:manifest.collection.id,chapter:hit.chapter,revision:hit.revision,representation:"prepared"}}));
  box.scrollIntoView({block:"nearest"});
}
function uxSync(){
  if(typeof wb==="undefined"||typeof qc==="undefined"||typeof mi==="undefined")return;
  uxRefreshTechnical();
  if(ux.pendingFocus&&!document.querySelector("main").inert)uxFocus(ux.pendingFocus);
  if(!el("uxInspector"))return;
  if(!ux.panelRestored&&library.episode){ux.panelRestored=true;if(preference("context-panel","closed")==="open"){el("uxInspector").hidden=false;document.body.classList.add("inspector-open");el("uxInspectButton").setAttribute("aria-expanded","true");uxInspectorState("Bảng đã mở lại theo tùy chọn. Đọc lại ngữ cảnh của đúng tập để tiếp tục.","stale");}}
  for(const label of el("seasons").options)label.textContent=label.textContent.replace(/ \(#\d+\)$/u,"");
  el("context").textContent=uxScopeLabel({story:library.story,season:library.season,episode:library.episode,chapters:library.rows.find(r=>r.id===library.episode)?.chapters});
  if(library.current)uxSetTechnical("meta",{version:library.history[0]?.id,episode:library.episode,sections:library.current.script.sections.map((s,i)=>({section:i+1,beat_id:s.beat_id}))});
  el("worldTabs").hidden=!["characters","intelligence"].includes(studioPage);
  for(const field of document.querySelectorAll("[data-ux-historical]"))field.hidden=el("wbOrigin").value==="studio_prepared";
  const historicalHint=el("wbHistoricalNotes").closest("label").nextElementSibling;if(historicalHint?.tagName==="P")historicalHint.hidden=el("wbOrigin").value==="studio_prepared";
  const strategy=wb.state?.templates.find(t=>t.id===el("wbTemplate").value)?.payload.strategy;el("wbDependency").closest("label").hidden=!strategy||["direct","planner"].includes(strategy);
  el("uxInspectRetrieved").disabled=!mi.searchResult;el("uxInspectEvidence").disabled=!mi.contextPreview;el("uxInspectQuality").disabled=!qc.report;
  el("uxEmptyActions").hidden=Boolean(library.current);
  el("uxEmptyActions").querySelectorAll("button").forEach((button,i)=>button.disabled=i>0&&!library.episode);
  uxModes();
  uxSyncActive();
  if(!el("uxInspector").hidden&&ux.active?.stage==="selected"&&ux.selectedSignature!==uxSignature())uxInspectorState("Nguồn hoặc metadata đã đổi. Nội dung đang hiển thị thuộc lần đọc trước; bấm Đọc lại. Mọi nháp vẫn được giữ.","stale");
  for(const id of ["wbOutputReport","wbPromotionReport","qcPreview","qcComparison","qcCritiqueResults","miImportReport","batchSourcePlanReport"])uxParseSummary(id);
  if(mi.searchResult)uxSetSummary("miSearchStatus",{query:mi.searchResult.configuration.query,engine:mi.searchResult.configuration.strategy,cutoff:mi.searchResult.configuration.cutoff,selected:mi.searchResult.evidence.length,omitted:mi.searchResult.omitted.length,advisory:mi.searchResult.advisory.status,limitation:mi.searchResult.limitation});
  else uxSetSummary("miSearchStatus",null);
  if(mi.contextPreview)uxSetSummary("miContextReport",{cutoff:mi.contextPreview.payload.cutoff,current:Boolean(mi.contextPreview.payload.current_episode_source),selected:mi.contextPreview.payload.retrieval.evidence.length,omitted:mi.contextPreview.payload.retrieval.omitted.length,confirmed:mi.contextPreview.payload.owner_reviewed});
  else uxSetSummary("miContextReport",null);
  if(qc.report){el("qcIdentity").textContent=uxReportLabel(qc.report);const section=qc.report.payload.script?.sections?.[Number(el("qcSection").value)],links=qc.report.payload.references.links.filter(r=>r.section===section?.beat_id);uxSetSummary("qcEvidence",links.length?links.map(r=>({chapter:r.chapter,text:r.text,notes:r.notes,status:r.status,scope:r.scope})):"Chưa có liên kết của đúng bản và đoạn này. Nội dung nguồn đã ghim có thể kiểm tra trong bảng ngữ cảnh; không suy ra đúng sự thật.");}
}
if(typeof wb==="undefined"||typeof qc==="undefined"||typeof mi==="undefined"){
  el("message").textContent="Studio chưa tải đủ các màn hình. Kiểm tra cửa sổ máy chủ rồi tải lại trang trước khi làm việc. Không có dữ liệu nào được tự gửi lại.";
  el("message").setAttribute("role","alert");
}else{
uxCompose();
const uxBaseSnapshot=wbShowSnapshot;
wbShowSnapshot=function(snapshot,runId=null){uxBaseSnapshot(snapshot,runId);wb.displaySnapshot=snapshot;const est=snapshot.token_estimate?.prompt;uxSetSummary("wbScopeReport",{scope:uxScopeLabel(snapshot.scope),origin:uxText(snapshot.origin||"studio_prepared"),source_characters:snapshot.source_characters??"Không biết input gốc",token_estimate:est?"~"+est.estimated_tokens+" token (khoảng "+est.range_low+"–"+est.range_high+"; ước tính thô theo UTF-8, không phải token nhà cung cấp)":(snapshot.prompt?"Chưa có ước tính (phiên cũ)":"Không có prompt để ước tính"),target:snapshot.parameters?.target??"Chưa biết"});};
const uxBaseRun=wbCommitRun;
wbCommitRun=function(run){uxBaseRun(run);uxStep("response");uxSetSummary("wbRunIdentity",{scope:uxScopeLabel(run.payload.scope),status:wbStatuses[run.review.status],origin:run.input_provenance?.label,provider_usage:"Chưa có bằng chứng provider đã sử dụng input"});};
const uxBasePackage=miCommitPackage;
miCommitPackage=function(value){uxBasePackage(value);uxStatus("miPackageStatus","Đang mở "+uxPackageLabel(value,mi.catalog.packages)+". Chưa chọn tác vụ cho gói này.",{package:value.id,sha256:value.sha256,collection:value.collection});};
const uxBasePage=showWorkspace;
showWorkspace=async function(page,focus=true){
  const result=uxBasePage(page,focus);el("worldTabs").hidden=!["characters","intelligence"].includes(studioPage);uxSync();
  if(page==="workbench"&&!wb.state&&library.episode){try{await wbRefresh();wbSelectTemplate();}catch(error){el("wbContext").textContent="Chưa mở được tác vụ. Bấm tải lại; bản nháp vẫn giữ.";throw error;}}
  if(page==="quality"&&!qc.catalog&&library.episode){try{await qcLoadCatalog();}catch(error){el("qcStatus").textContent="Chưa tải được danh mục chất lượng. Bấm tải lại; bản nháp vẫn giữ.";throw error;}}
  if(page==="sources"&&!sourceRead&&sourceState.selection&&(!sourceCollection||sourceCollection===sourceState.selection.collection)&&!sourceDrafts.some(id=>library.formDirty?.has(id))){const saved=sourceState.selection,rev=sourceState.revisions.find(r=>r.id===saved.current[0]);if(rev){commitSourceCollection(sourceState,saved.collection);await openSource(rev.chapter,rev.id);}}
  uxSync();return result;
};
const uxBaseOpen=openEpisode;
openEpisode=async function(...args){const before=[library.story,library.episode];await uxBaseOpen(...args);if(before[0]!==library.story||before[1]!==library.episode){++ux.sequence;ux.selected=ux.active=null;ux.selectedSignature=null;wb.displaySnapshot=null;mi.searchResult=null;el("wbArtifactRead").textContent="";el("wbArtifactReadable")?.replaceChildren();el("uxContextBody").replaceChildren();el("uxEvidenceBody").replaceChildren();uxInspectorState("Đã đổi tập. Đọc lại đúng ngữ cảnh để tiếp tục.","stale");
    const story=library.story,episode=library.episode,page=studioPage;
    if(["workbench","quality","sources"].includes(page))setTimeout(()=>{if(story===library.story&&episode===library.episode&&page===studioPage)perform(()=>showWorkspace(page,false));},0);
  }uxSync();};
bind("uxInspectorClose","click",uxCloseInspector);bind("uxContextRefresh","click",uxLoadInspector);bind("uxContextMode","change",uxLoadInspector);
wbPage.addEventListener("input",uxSync);miPage.addEventListener("input",uxSync);
window.addEventListener("keydown",e=>{if(e.key==="Escape"&&!document.body.classList.contains("focus-mode")&&!el("uxInspector").hidden)uxCloseInspector();},true);
showWorkspace(studioPages[requestedStudioPage]?requestedStudioPage:"script",false).catch(error=>{el("message").textContent=uxMessage(error.message);el("errorDetails").replaceChildren(uxDetails("Chi tiết lỗi",error.message));});
}
