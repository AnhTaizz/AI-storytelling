/* Batch targets are independent of the open editor. Never reconstruct its forms. */
const batchPanel=panel("batchPanel","Khởi tạo truyện và thao tác hàng loạt");
el("page-library").prepend(batchPanel);
batchPanel.innerHTML+=`<p>Đích của lô được chọn riêng bên dưới. Không lưu hoặc bỏ bản nháp trong các không gian khác. Sau khi lưu lô, dùng thanh chọn truyện/tập để mở dữ liệu mới.</p>
<details id="bootstrapSteps"><summary>1 · Khởi tạo truyện có hướng dẫn</summary><form id="bootstrapForm">
<p>Bước 1: mã nguồn cố định và tên hiển thị. Nếu đã có truyện, dùng đích lô bên dưới.</p>
<label>Mã nguồn<input id="bootId" required></label><label>Tên truyện<input id="bootTitle" required></label>
<label>Ngôn ngữ nguồn<select id="bootLanguage"><option value="ja">Tiếng Nhật</option><option value="vi">Tiếng Việt</option><option value="en">Tiếng Anh</option><option value="ko">Tiếng Hàn</option><option value="zh">Tiếng Trung</option></select></label>
<label>Tham chiếu nguồn<input id="bootReference"></label><p>Bước 2: đặt tên mùa và bộ nguồn đầu tiên. Chưa tạo tập hoặc nhập dữ liệu.</p>
<label>Mùa / nhóm tập<input id="bootSeason" value="Mùa 1" required></label><label>Bộ nguồn<input id="bootCollection" value="Nguyên tác" required></label>
<button id="bootPreviewButton">Xem lại trước khi tạo</button></form><p id="bootPreview" role="status"></p><button id="bootApply" disabled>3 · Xác nhận tạo truyện, mùa và bộ nguồn</button></details>
<h3>Đích lô đã chọn rõ</h3><button id="batchRefresh">Tải danh sách đích / dữ liệu mới</button>
<button id="batchOpen">Mở đích trong Studio (có bảo vệ bản nháp)</button>
<label>Truyện đích<select id="batchStory"></select></label><label>Mùa đích<select id="batchSeason"></select></label><label>Bộ nguồn đích<select id="batchCollection"></select></label>
<details id="batchChapterPanel"><summary>Nhập nhiều chương · có thể tiếp tục</summary>
<p>Tối đa 2.000 tệp / 64 MiB được chọn, 2 MiB/tệp. Xem trước toàn bộ, lưu từng lô ≤25 chương / 3 MiB. Đóng trang rồi chọn lại cùng tệp và số chương để tiếp tục; bản giống hệt đã lưu được bỏ qua. Không ghi đè revision hoặc thay bộ nguồn đã ghim.</p>
<label>Chọn TXT<input id="batchChapterFiles" type="file" multiple accept=".txt"></label>
<label>Hoặc chọn thư mục nguồn (lấy toàn bộ TXT)<input id="batchChapterFolder" type="file" webkitdirectory multiple></label>
<label>Manifest LIGHT_NOVEL_INGESTION/v0 (JSON/YAML, tùy chọn)<input id="batchChapterManifest" type="file" accept=".json,.yaml,.yml"></label>
<label>Tiền tố thư mục cần bỏ (để trống nếu đường dẫn đã khớp manifest)<input id="batchPathPrefix" placeholder="Ví dụ: wn_jp/"></label>
<p>Manifest phải khớp chính xác mọi đường dẫn tương đối và hash. Phải xác minh đủ tất cả lô trước khi ghi lô đầu. Máy chủ khởi động lại / preview hết hạn: chọn lại tệp và xem trước; lô đã lưu được phục hồi an toàn.</p>
<label>Chuẩn bị đoạn<select id="batchLayout"><option value="keep">Giữ nguyên đoạn</option><option value="auto">Tự kiểm tra bố cục</option><option value="lines">Tách từng dòng</option></select></label>
<div class="batch-scroll"><table><thead><tr><th>Tệp</th><th>Số chương · sửa trước preview</th><th>Kết quả</th></tr></thead><tbody id="batchChapterRows"></tbody></table></div>
<button id="batchChapterPreview">Xem trước tất cả chương</button><button id="batchChapterApply" disabled>Xác nhận lưu lô tiếp theo</button><p id="batchChapterStatus" role="status"></p><pre id="batchSourcePlanReport"></pre></details>
<details id="batchPlanPanel"><summary>Lập danh mục nhiều tập · không gọi AI</summary><p>Đề xuất nhóm chương rồi sửa trực tiếp từng dòng: số tập | chương | tên. Chỉ thêm tập mới; tập đã có cùng phạm vi được giữ nguyên.</p>
<div class="toolbar"><label>Từ chương<input id="planFirst" type="number" min="1" value="1"></label><label>Đến chương<input id="planLast" type="number" min="1" value="10"></label><label>Chương mỗi tập<input id="planSize" type="number" min="1" value="3"></label><label>Tập bắt đầu<input id="planNumber" type="number" min="1" value="1"></label></div>
<button id="batchSuggest">Đề xuất phạm vi</button><label>Danh mục có thể sửa<textarea id="batchPlanText" rows="6"></textarea></label><label><input id="batchAllowOverlap" type="checkbox"> Chồng lặp chương có chủ đích (xem cảnh báo rồi xem trước lại để xác nhận)</label><button id="batchPlanPreview">Xem trước danh mục</button><button id="batchPlanApply" disabled>Xác nhận thêm tập</button><pre id="batchPlanReport"></pre></details>
<details id="batchScriptPanel"><summary>Nhập nhiều kịch bản JSON/TXT</summary><p>≤25 tệp / 6 MiB mỗi lô. Chọn rõ tập và nguồn cho từng tệp; không suy ra ánh xạ từ tên tệp. Bản nhập giống hệt được dùng lại, các bản khác tạo version con mới. Bản ghim sản xuất không đổi.</p>
<p>Candidate thử nghiệm độc lập cần tập hoặc nhóm/mùa riêng. Chỉ coi là version con khi thực sự biên tập nối tiếp cùng tập và cùng phạm vi đã xem.</p><label><input id="batchSequential" type="checkbox"> Tôi đang nhập bản biên tập nối tiếp; không gộp candidate thử nghiệm độc lập</label>
<label>Tệp kịch bản<input id="batchScriptFiles" type="file" multiple accept=".json,.txt"></label><div class="batch-scroll"><table><thead><tr><th>Tệp</th><th>Tập đích</th><th>Xuất xứ</th></tr></thead><tbody id="batchScriptRows"></tbody></table></div>
<button id="batchScriptPreview">Kiểm tra và xem trước</button><button id="batchScriptApply" disabled>Xác nhận nhập lô</button><pre id="batchScriptReport"></pre></details>
<details id="batchExportPanel"><summary>Xuất nhiều bản chính xác và ngữ cảnh</summary><p>Tải danh sách version, chọn từng bản đã lưu hoặc pin sản xuất. Ngữ cảnh dùng đúng revision lựa chọn nguồn đã hiển thị; nếu đổi ở cửa sổ khác phải xem trước lại. ≤25 tập / 12 MiB nội dung gói.</p>
<button id="batchExportList">Tải danh sách phiên bản đã lưu</button><div class="batch-scroll"><table><thead><tr><th>Chọn</th><th>Tập / bản chính xác</th><th>Ngữ cảnh đã lưu</th></tr></thead><tbody id="batchExportRows"></tbody></table></div>
<button id="batchExportPreview">Xem trước gói xuất</button><button id="batchExportApply" disabled>Tải ZIP đúng bản đã xem</button><pre id="batchExportReport"></pre></details>
<p id="batchStatus" role="status"></p>`;
el("page-overview").querySelector(".intro").append(action("Khởi tạo / thao tác hàng loạt →",()=>{showWorkspace("library");batchPanel.open=true;}));
const batchState={stories:[],seasons:[],rows:[],collections:[],chapters:[],scripts:[],chunks:[],next:0,previews:{}};
for(const id of ["batchChapterPanel","batchPlanPanel","batchScriptPanel","batchExportPanel"]){const p=node("p","Chưa chọn đích lô.","batch-target");el(id).querySelector("summary").after(p);}
function batchTargetLabels(){const label="Đích lô (riêng với editor): "+["batchStory","batchSeason","batchCollection"].map(id=>el(id).selectedOptions[0]?.text || "Chưa chọn").join(" / ");batchPanel.querySelectorAll(".batch-target").forEach(p=>p.textContent=label);uxSetTechnical("batchStory",{story:el("batchStory").value,season:Number(el("batchSeason").value),collection:el("batchCollection").value});}
const batchTarget=()=>({story:el("batchStory").value,season:Number(el("batchSeason").value)});
function batchInvalidate(kind) {
  const keys=kind ? [kind] : ["boot","plan","script","export","chapter"];
  for(const key of keys){delete batchState.previews[key];el(({boot:"bootApply",plan:"batchPlanApply",script:"batchScriptApply",export:"batchExportApply",chapter:"batchChapterApply"})[key]).disabled=true;}
  if(!kind || kind==="chapter"){batchState.chunks=[];batchState.next=0;el("batchChapterStatus").textContent="Chọn đích và xem trước để tiếp tục từ dữ liệu đã lưu.";el("batchSourcePlanReport").textContent="Chưa có kế hoạch đã xác minh.";}
}
batchPanel.addEventListener("input",e=>{
  const id=e.target.id;
  if(id.startsWith("boot"))batchInvalidate("boot");
  else if(id.startsWith("plan") || id==="batchPlanText" || id==="batchAllowOverlap")batchInvalidate("plan");
  else if(e.target.closest("#batchScriptPanel"))batchInvalidate("script");
  else if(e.target.closest("#batchExportPanel"))batchInvalidate("export");
  else if(e.target.closest("#batchChapterPanel"))batchInvalidate("chapter");
});
function batchReport(id,report){el(id).textContent=JSON.stringify(report,null,2);}
function batchCheck(ok,message){if(!ok)throw Error(message);}
async function batchBytes(file){
  batchCheck(file.size>0 && file.size<=2097152,"Mỗi tệp phải từ 1 byte đến 2 MiB.");
  const raw=new Uint8Array(await batchFileBuffer(file));let binary="";
  for(let n=0;n<raw.length;n+=8192)binary+=String.fromCharCode(...raw.subarray(n,n+8192));
  return btoa(binary);
}
async function batchFileBuffer(file){try{return await file.arrayBuffer();}catch{throw Error("Không đọc được tệp "+file.name+". Tệp có thể đã đổi hoặc quyền đọc đã hết; chọn lại tệp/thư mục rồi xem trước.");}}
function batchTargets(){
  const t=batchTarget();batchCheck(t.story && t.season,"Tải danh sách và chọn rõ truyện/mùa đích.");return t;
}
function batchSeasonOptions(preferred){
  const story=el("batchStory").value;
  el("batchSeason").replaceChildren(...batchState.seasons.filter(r=>r.story===story).map(r=>option(uxNamed(r,batchState.seasons.filter(s=>s.story===story),"Mùa"),r.id)));
  el("batchCollection").replaceChildren(...batchState.collections.filter(r=>r.story===story).map(r=>option(r.title+" · "+r.language,r.id)));
  if(preferred)el("batchSeason").value=preferred;
}
async function loadBatchTargets(preferred){
  const [stories,seasons,rows]=await Promise.all([api("stories"),api("seasons"),api("library")]);
  const story=preferred?.story || el("batchStory").value || library.story;
  const collections=(await Promise.all(stories.map(s=>api("source_state",{story:s.id})))).flatMap(s=>s.collections);
  Object.assign(batchState,{stories,seasons,rows,collections});
  el("batchStory").replaceChildren(...stories.filter(s=>!s.archived).map(s=>option(uxNamed(s,stories,"Truyện"),s.id)));
  if(stories.some(s=>s.id===story && !s.archived))el("batchStory").value=story;
  batchSeasonOptions(preferred?.season);if(preferred?.collection)el("batchCollection").value=preferred.collection;
  batchResetMappings();el("batchStatus").textContent="Đã tải đích lô; editor và bản nháp đang mở giữ nguyên. Để mở dữ liệu mới ở thanh chọn chính, lưu bản nháp trước rồi tải lại Studio.";
}
function batchResetMappings(){batchInvalidate();batchTargetLabels();renderBatchScriptRows([...el("batchScriptFiles").files],batchState.rows,batchTarget());batchState.exports=[];el("batchExportRows").replaceChildren();}
bind("batchRefresh","click",()=>loadBatchTargets());
bind("batchOpen","click",async()=>{const t=batchTargets();if(leaveDraft()){await reloadLibrary(t.story,t.season,null,{search:"",archived:false,filter:""});showWorkspace("library");}});
bind("batchStory","change",()=>{batchSeasonOptions();batchResetMappings();});
bind("batchSeason","change",batchResetMappings);
bind("batchCollection","change",()=>{batchInvalidate("chapter");batchTargetLabels();});
bind("bootstrapForm","submit",async()=>{
  const request={id:el("bootId").value,title:el("bootTitle").value,season_title:el("bootSeason").value,
    collection_title:el("bootCollection").value,language:el("bootLanguage").value,reference:el("bootReference").value};
  const preview=await api("batch_bootstrap_preview",request);batchState.previews.boot={request,...preview};
  el("bootPreview").textContent="Sẽ tạo mới: "+preview.report.title+" / "+preview.report.season+" / "+preview.report.collection+" · "+preview.report.language;
  uxSetTechnical("bootPreview",preview.report);
  el("bootApply").disabled=false;
});
bind("bootApply","click",async()=>{
  const p=batchState.previews.boot;batchCheck(p,"Xem trước khởi tạo trước.");
  const created=await api("batch_bootstrap_apply",{...p.request,token:p.token,confirm:true});
  batchInvalidate("boot");el("bootPreview").textContent="Đã tạo truyện. Bước tiếp: nhập chương → lập tập → ánh xạ kịch bản → xuất.";
  await loadBatchTargets(created);await refreshStudioOverview();
});
for(const inputId of ["batchChapterFiles","batchChapterFolder"])bind(inputId,"change",()=>{
  batchInvalidate("chapter");
  batchState.chapters=[];el("batchChapterRows").replaceChildren();
  el(inputId==="batchChapterFiles" ? "batchChapterFolder" : "batchChapterFiles").value="";
  const selected=[...el(inputId).files];batchCheck(inputId==="batchChapterFolder" || selected.every(f=>f.name.toLowerCase().endsWith(".txt")),"Chỉ chọn tệp TXT nguồn; manifest chọn ở ô riêng.");
  const files=selected.filter(f=>f.name.toLowerCase().endsWith(".txt"));batchCheck(files.length<=2000 && files.reduce((s,f)=>s+f.size,0)<=67108864,"Chọn tối đa 2.000 tệp / 64 MiB.");
  batchState.chapters=files.map(file=>{
    const row=node("tr"),name=node("td",file.webkitRelativePath || file.name),cell=node("td"),order=node("input"),status=node("td","Chưa xem trước");
    order.type="number";order.min=0;order.disabled=Boolean(el("batchChapterManifest").files.length);order.value=file.name.match(/(\d+)(?=\D*$)/)?.[1] || "";order.setAttribute("aria-label","Chương của "+file.name);cell.append(order);row.append(name,cell,status);
    return {file,row,order,status};
  });el("batchChapterRows").replaceChildren(...batchState.chapters.map(r=>r.row));
});
el("batchChapterManifest").addEventListener("change",()=>{batchInvalidate("chapter");batchState.chapters.forEach(row=>row.order.disabled=Boolean(el("batchChapterManifest").files.length));});
function batchUploadPath(file){const path=file.webkitRelativePath || file.name,prefix=el("batchPathPrefix").value;batchCheck(!prefix || path.startsWith(prefix),"Tiền tố không khớp đường dẫn tệp.");return prefix ? path.slice(prefix.length) : path;}
bind("batchChapterPreview","click",async()=>{
  batchInvalidate("chapter");const story=el("batchStory").value,collection=el("batchCollection").value,layout=el("batchLayout").value;
  batchCheck(story && collection && batchState.chapters.length,"Chọn truyện, bộ nguồn và các tệp TXT.");
  const manifestFile=el("batchChapterManifest").files[0];
  const files=[];
  for(const row of batchState.chapters){const raw=await batchFileBuffer(row.file);files.push({path:batchUploadPath(row.file),order:Number(row.order.value),size:row.file.size,sha256:[...new Uint8Array(await crypto.subtle.digest("SHA-256",raw))].map(n=>n.toString(16).padStart(2,"0")).join("")});}
  const plan=await api("batch_sources_begin",{story,collection,layout,files,...(manifestFile ? {manifest:{bytes:await batchBytes(manifestFile)}} : {})});
  const byPath=new Map(batchState.chapters.map(row=>[batchUploadPath(row.file),row]));
  const prepared=[];
  for(const [index,paths] of plan.batches.entries()){
    const rows=paths.map(path=>byPath.get(path));
    const request={plan:plan.id,index,files:await Promise.all(rows.map(async row=>({path:batchUploadPath(row.file),bytes:await batchBytes(row.file)})))};
    const report=await api("batch_sources_verify",request);
    rows.forEach(row=>{const d=report.documents.find(d=>d.path===batchUploadPath(row.file));row.order.value=d.chapter;row.status.textContent=({identical:"Đã có · bỏ qua",new:"Chương mới",revision:"Revision mới"})[d.status]+" · byte gốc đã kiểm tra"+(d.warning ? " · Bố cục: "+d.warning : "");});
    prepared.push({request,report,rows});el("batchChapterStatus").textContent="Đã xác minh "+prepared.length+"/"+plan.batches.length+" lô. Chưa ghi dữ liệu.";
  }
  const matching=new Map();
  for(const chunk of prepared)for(const d of chunk.report.documents){const orders=matching.get(d.original_sha256)||new Set();orders.add(d.chapter);d.duplicate_chapters.forEach(n=>orders.add(n));matching.set(d.original_sha256,orders);}
  for(const chunk of prepared)for(const row of chunk.rows){const d=chunk.report.documents.find(d=>d.chapter===Number(row.order.value)),others=[...matching.get(d.original_sha256)].filter(n=>n!==d.chapter);if(others.length)row.status.textContent+=" · Cảnh báo: cùng byte với chương "+others.join(", ")+". Kiểm tra ánh xạ; không tự gộp danh tính.";}
  batchState.chunks=prepared;batchState.next=0;el("batchChapterApply").disabled=false;
  batchState.sourcePlan=plan;
  batchReport("batchSourcePlanReport",{collection_reviewed:plan.collection,approved_stream:plan.stream,manifest_sha256:plan.manifest_sha256,files:plan.documents.length,missing:plan.missing,observed:{verified_batches:prepared.map(c=>({index:c.request.index,documents:c.report.documents}))}});
  el("batchChapterStatus").textContent="Đã xác minh đủ "+batchState.chapters.length+" chương / "+prepared.length+" lô · "+plan.collection.title+" · "+plan.collection.language+" · "+(/[a-f\d]{32}/i.test(plan.stream)?"Luồng nhập đã ghim · danh tính trong chi tiết":"stream "+plan.stream)+" · Thiếu chương: "+(plan.missing.join(", ")||"không")+". "+(plan.manifest_sha256 ? "Manifest và byte gốc đã kiểm tra." : "Nhập TXT không có manifest.")+" Xác nhận lưu từng lô; dữ liệu đã lưu được giữ.";
});
bind("batchChapterApply","click",async()=>{
  const chunk=batchState.chunks[batchState.next];batchCheck(chunk,"Xem trước chương trước khi lưu.");
  await api("batch_sources_apply",{...chunk.request,confirm:true});
  chunk.rows.forEach(row=>row.status.textContent="Đã lưu / giống hệt · giữ nguyên byte nguồn");batchState.next++;
  el("batchChapterStatus").textContent="Hoàn tất "+batchState.next+"/"+batchState.chunks.length+" lô. Có thể dừng và tiếp tục bằng cách chọn lại cùng tệp.";
  el("batchChapterApply").disabled=batchState.next===batchState.chunks.length;
});
bind("batchSuggest","click",()=>{
  const first=Number(el("planFirst").value),last=Number(el("planLast").value),size=Number(el("planSize").value),number=Number(el("planNumber").value);
  batchCheck([first,last,size,number].every(n=>Number.isInteger(n)&&n>0)&&last>=first&&Math.ceil((last-first+1)/size)<=100,"Chọn phạm vi hợp lệ, tối đa 100 tập mỗi lô.");
  const lines=[];for(let n=first,i=number;n<=last;n+=size,i++)lines.push(i+" | "+n+"–"+Math.min(last,n+size-1)+" | Tập "+i);
  el("batchPlanText").value=lines.join("\n");batchInvalidate("plan");
});
bind("batchPlanPreview","click",async()=>{
  batchInvalidate("plan");const request={...batchTargets(),allow_overlap:el("batchAllowOverlap").checked,episodes:el("batchPlanText").value.split(/\n/).filter(s=>s.trim()).map(line=>{const [number,chapters,...title]=line.split("|");return {number:Number(number),chapters:chapters?.trim(),title:title.join("|").trim()};})};
  const p=await api("batch_plan_preview",request);batchState.previews.plan={request,...p};el("batchPlanReport").textContent="Chương thiếu: "+(p.ranges.missing.join(", ")||"không")+"\nChồng lặp: "+JSON.stringify(p.ranges.overlaps)+"\n"+JSON.stringify(p.report,null,2);el("batchPlanApply").disabled=false;
});
bind("batchPlanApply","click",async()=>{
  const p=batchState.previews.plan;batchCheck(p,"Xem trước danh mục.");const result=await api("batch_plan_apply",{...p.request,token:p.token,confirm:true});
  batchInvalidate("plan");batchReport("batchPlanReport",result);await refreshStudioOverview();
});
bind("batchScriptFiles","change",async()=>{
  batchInvalidate("script");batchState.scripts=[];el("batchScriptRows").replaceChildren();const target=batchTargets();const files=[...el("batchScriptFiles").files];
  batchCheck(files.length>0 && files.length<=25 && files.reduce((s,f)=>s+f.size,0)<=6291456,"Chọn 1–25 tệp / 6 MiB.");
  const rows=await api("library");batchState.rows=rows;renderBatchScriptRows(files,rows,target);
});
function renderBatchScriptRows(files,rows,target){
  batchState.scripts=files.map(file=>{
    const row=node("tr"),choice=node("select"),kind=node("select");choice.append(option("Chọn rõ tập…",""),...rows.filter(r=>r.story===target.story&&r.season===target.season).map(r=>option("Tập "+r.number+" · "+(r.chapters || "Chưa khai báo · nguồn chưa xác minh"),r.id)));
    kind.append(option("Nhập ngoài","external"),option("Pipeline tạo","generated"));choice.setAttribute("aria-label","Tập cho "+file.name);kind.setAttribute("aria-label","Xuất xứ "+file.name);
    const mapping=node("td"),origin=node("td");mapping.append(choice);origin.append(kind);row.append(node("td",file.name),mapping,origin);return {file,row,choice,kind};
  });el("batchScriptRows").replaceChildren(...batchState.scripts.map(r=>r.row));
}
bind("batchScriptPreview","click",async()=>{
  batchInvalidate("script");const request={...batchTargets(),files:await Promise.all(batchState.scripts.map(async r=>({episode:Number(r.choice.value),filename:r.file.name,kind:r.kind.value,sequential:el("batchSequential").checked,bytes:await batchBytes(r.file)})))};
  const p=await api("batch_script_preview",request);batchState.previews.script={request,...p};
  for(const report of p.report){const row=batchState.scripts.find(r=>Number(r.choice.value)===report.episode);row.choice.selectedOptions[0].textContent="Tập "+report.number+" · "+report.scope_label;}
  batchReport("batchScriptReport",p.report);el("batchScriptApply").disabled=false;
});
bind("batchScriptApply","click",async()=>{
  const p=batchState.previews.script;batchCheck(p,"Xem trước kịch bản.");const result=await api("batch_script_apply",{...p.request,token:p.token,confirm:true});
  batchInvalidate("script");batchReport("batchScriptReport",result);await refreshStudioOverview();
});
bind("batchExportList","click",async()=>{
  batchInvalidate("export");const target=batchTargets(),rows=(await api("library")).filter(r=>r.story===target.story&&r.season===target.season);
  const result=[];
  for(const row of rows){
    const history=await api("history",{episode:row.id});if(!history.length)continue;
    const state=await api("source_state",{story:target.story,episode:row.id}),tr=node("tr"),check=node("input"),version=node("select"),context=node("input");check.type=context.type="checkbox";
    version.append(...history.map(h=>option(uxVersionLabel(h.id,history)+" · "+(sources[h.kind] || h.kind),"saved:"+h.id)));
    const pin=JSON.parse(row.production).version;if(pin)version.append(option("Sản xuất: "+uxVersionLabel(pin,history),"production:"+pin));
    check.setAttribute("aria-label","Xuất tập "+row.number);version.setAttribute("aria-label","Version tập "+row.number);context.disabled=!state.selection;
    const a=node("td"),b=node("td"),c=node("td"),label=node("label",state.selection?"Kèm bộ nguồn đã ghim":"Chưa ghim nguồn");a.append(check);b.append(node("span","Tập "+row.number+" · "),version);label.prepend(context);c.append(label,uxDetails("Lựa chọn nguồn chính xác",{episode:row.id,selection_revision:state.selection_revision,selection:state.selection}));tr.append(a,b,c);
    result.push({row,tr,check,version,context,expected:state.selection_revision});
  }
  batchState.exports=result;el("batchExportRows").replaceChildren(...result.map(r=>r.tr));
  if(!result.length)el("batchExportReport").textContent="Mùa chưa có version đã lưu.";
});
bind("batchExportPreview","click",async()=>{
  batchInvalidate("export");const request={...batchTargets(),items:(batchState.exports||[]).filter(r=>r.check.checked).map(r=>{const [mode,id]=r.version.value.split(":");return {episode:r.row.id,version:Number(id),mode,context:r.context.checked,expected:r.expected,glossary:false};})};
  const p=await api("batch_export_preview",request);batchState.previews.export={request,...p};batchReport("batchExportReport",p.report);el("batchExportApply").disabled=false;
});
bind("batchExportApply","click",async()=>{
  const p=batchState.previews.export;batchCheck(p,"Xem trước gói xuất.");const result=await api("batch_export",{...p.request,token:p.token,confirm:true});
  downloadSource(result,"application/zip");el("batchExportReport").textContent="Đã tải đúng gói · SHA256 "+result.sha256+"\n"+JSON.stringify(result.manifest,null,2);
});
