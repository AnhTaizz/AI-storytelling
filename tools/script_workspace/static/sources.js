/* Sources are selected explicitly; reader navigation never changes an episode pin. */
let sourceState={collections:[],revisions:[],selection:null,selection_revision:0};
let sourceCollection=null,sourceChapter=null,sourceRevision=null,sourceRead=null,sourceScript=null,sourcePreviewRequest=null;
let sourceDisplayedSelectionRevision=0;
const sourceChoices=new Map();
const sourceDrafts=["sourceCollectionForm","sourceContextForm","sourceLinkForm","sourceImport"];
function sourceData(extra={}) {return {story:library.story,episode:library.episode,collection:sourceCollection,...extra};}
function sourceDirty(id) {library.formDirty ||= new Set();library.formDirty.add(id);library.dirty=true;}
function clearSourceDraft(id) {library.formDirty?.delete(id);library.dirty=Boolean(library.scriptDirty || library.formDirty?.size);}
function leaveSource(ids) {return !ids.some(id=>library.formDirty?.has(id)) || confirm("Bỏ thay đổi nguồn chưa lưu?");}
function sourceParagraph(value) {const p=document.createElement("p");p.textContent=value;return p;}
function sourceCollectionFields() {
  const c=sourceState.collections.find(c=>c.id===sourceCollection);
  for(const [id,key] of [["sourceTitle","title"],["sourceLanguage","language"],["sourceEdition","edition"],["sourceReference","reference"],["sourceNotes","notes"]]) el(id).value=c?.[key] || (key==="language" ? "ja" : "");
  el("sourceCollection").value=sourceCollection || "";
  el("sourceContent").hidden=!c;
}
function renderSources(state) {
  sourceState=state || {collections:[],revisions:[],selection:null,selection_revision:0};
  el("sourcePanel").hidden=!library.story;
  commitSourceCollection(sourceState,sourceState.selection?.collection || sourceState.collections[0]?.id || null);
}
function commitSourceCollection(state,identity) {
  sourceState=state;sourceCollection=identity;
  sourceChapter=sourceRevision=sourceRead=sourceScript=sourcePreviewRequest=null;sourceChoices.clear();
  el("sourceCollection").replaceChildren(option("Chọn bộ nguồn",""),...sourceState.collections.map(c=>option(c.title+" · "+c.language+" · "+c.edition,c.id)));
  sourceCollectionFields();
  el("sourceScriptVersion").replaceChildren(option("Chọn kịch bản để đọc bên cạnh",""),...library.history.map(h=>option(titleOf(h),h.id)));
  for(const id of ["sourceReader","sourceScript","sourceLinks","sourceSearchResults","sourceUploadRows","sourceSection"]) el(id).replaceChildren();
  el("sourceFiles").value=el("sourceFolder").value=el("sourceManifest").value="";
  el("sourceQuery").value=el("sourceLinkNotes").value="";el("sourceLayout").value="keep";
  el("sourceIncludeGlossary").checked=false;
  invalidateSourcePreview();showSourceRead(null);
  renderSourceNavigation();renderSourceContext();
  el("sourceStats").textContent="Chọn chương và phiên bản để đọc. Chưa có nguồn? Nhập các tệp TXT ở trên.";
  for(const id of sourceDrafts) clearSourceDraft(id);
}
function collectionRevisions() {return sourceState.revisions.filter(r=>r.collection===sourceCollection);}
function renderSourceNavigation() {
  const orders=[...new Set(collectionRevisions().map(r=>r.chapter))].sort((a,b)=>a-b);
  el("sourceChapter").replaceChildren(option("Chọn chương",""),...orders.map(n=>option("Chương "+n,n)));
  el("sourceChapter").value=sourceChapter ?? "";
  const revisions=collectionRevisions().filter(r=>r.chapter===sourceChapter);
  el("sourceRevision").replaceChildren(option("Chọn phiên bản nguồn",""),...revisions
    .map((r,index)=>option("Bản nguồn "+(revisions.length-index)+" · "+r.created,r.id)));
  el("sourceRevision").value=sourceRevision ?? "";
  el("sourceOriginal").disabled=!sourceRevision;
}
function renderSourceContext() {
  const ep=library.rows.find(r=>r.id===library.episode), saved=sourceState.selection;
  sourceDisplayedSelectionRevision=sourceState.selection_revision;
  el("sourceContextStatus").textContent=ep ? "Tập "+ep.number+" · phạm vi "+(ep.chapters || "chưa khai báo")+
    (saved ? " · Bộ đã ghim: "+(sourceState.collections.find(c=>c.id===saved.collection)?.title || "Bộ nguồn đã lưu")+
      " · "+[...saved.current,...saved.history].map(id=>uxSourceLabel(sourceState.revisions.find(r=>r.id===id))).join(", ") : " · Chưa chọn nguồn") : "Chọn tập để chuẩn bị ngữ cảnh.";
  uxSetTechnical("sourceContextStatus",{episode:ep?.id,selection_revision:sourceDisplayedSelectionRevision,selection:saved,catalog:sourceState.revisions});
  const bounds=(ep?.chapters || "").split(/[–-]/).map(Number),start=bounds[0],end=bounds.at(-1);
  const orders=[...new Set(collectionRevisions().map(r=>r.chapter))];
  if(start && end-start<=10000) for(let n=start;n<=end;n++) if(!orders.includes(n)) orders.push(n);
  el("sourceContextRows").replaceChildren(...orders.sort((a,b)=>a-b).map(n=>{
    const label=document.createElement("label"),check=document.createElement("input"),select=document.createElement("select");
    label.className="sourceChoice";check.type="checkbox";check.dataset.chapter=n;
    const current=Boolean(start && n>=start && n<=end),past=Boolean(start && n<start);
    check.checked=current || Boolean(saved?.collection===sourceCollection && saved?.history.some(id=>collectionRevisions().some(r=>r.id===id && r.chapter===n)));
    check.disabled=!past;label.append(check,"Chương "+n+(current ? " · thuộc tập" : past ? " · lịch sử tùy chọn" : " · ngoài phạm vi"));
    select.dataset.chapter=n;select.disabled=!current && !past;
    const revisions=collectionRevisions().filter(r=>r.chapter===n);
    select.replaceChildren(option(revisions.length ? "Chọn chính xác một phiên bản" : "Thiếu chương",""),...revisions.map((r,index)=>option("Bản nguồn "+(revisions.length-index)+" · "+r.created,r.id)));
    const pinned=saved?.collection===sourceCollection ? [...saved.current,...saved.history].find(id=>revisions.some(r=>r.id===id)) : null;
    select.value=pinned ?? "";label.append(select);return label;
  }));
  el("sourceExport").disabled=!saved || !ep;
}
function showSourceRead(read) {
  sourceRead=read;
  el("sourceReader").replaceChildren(...(read?.passages || []).map(p=>{
    const block=document.createElement("section"),label=document.createElement("strong");label.textContent="["+p.label+"] · "+p.id;
    block.append(label,sourceParagraph(p.text));return block;
  }));
  el("sourcePassage").replaceChildren(...(read?.passages || []).map(p=>option("["+p.label+"] "+p.text.slice(0,80),p.id)));
  uxStatus("sourceStats",read ? uxSourceLabel(sourceState.revisions.find(r=>r.id===read.revision))+" · "+read.original_characters+" ký tự gốc / "+read.prepared_characters+" ký tự chuẩn bị · "+read.passages.length+" đoạn" : "Chọn chương và phiên bản để đọc.",read);
  renderSourceLinkScope();
}
const sourceScopeLabels={historical:"Lịch sử · chương trước tập",current:"Hiện tại · chương thuộc tập",future:"Tương lai · vượt phạm vi tập",unverified:"Chưa xác minh phạm vi tập / tham chiếu"};
function sourceReferenceScope() {
  const ep=library.rows.find(r=>r.id===library.episode);
  if(!ep?.chapters || !sourceRead) return "unverified";
  const bounds=ep.chapters.split(/[–-]/).map(Number),n=sourceRead.chapter;
  if(!/^[1-9]\d*(?:[–-][1-9]\d*)?$/.test(ep.chapters) || bounds.at(-1)<bounds[0]) return "unverified";
  return n<bounds[0] ? "historical" : n>bounds.at(-1) ? "future" : "current";
}
function renderSourceLinkScope() {
  const scope=sourceReferenceScope();
  el("sourceLinkScope").textContent=sourceScopeLabels[scope]+". Tham chiếu thủ công chưa xác minh đúng nội dung.";
  el("sourceLinkSave").disabled=!sourceScript || !sourceRead || ["future","unverified"].includes(scope);
}
function showSourceLinks(links) {
  el("sourceLinks").replaceChildren(...links.map(link=>{const row=node("section");row.append(sourceParagraph(uxVersionLabel(link.script_version)+" · "+uxSectionLabel(sourceScript?.version===link.script_version?sourceScript.script:library.history[0]?.id===link.script_version?library.current?.script:null,link.section)+" → "+uxSourceLabel(sourceState.revisions.find(r=>r.id===link.revision))+" · "+sourceScopeLabels[link.scope||"unverified"]+" · "+(link.status==="unresolved"?"Chưa giải quyết; cần kiểm tra":link.revision===sourceRevision?"Đúng phiên bản đang đọc":"Khác phiên bản đang đọc; giữ tham chiếu gốc")+" · "+(link.text||"")+" · "+link.notes),uxDetails("Tham chiếu nguyên gốc",link));return row;}));
}
async function openSource(chapter,revision) {
  renderSourceNavigation(); // Restore committed controls before any request or confirmation.
  if(!leaveSource(["sourceLinkForm"])) return;
  const [read,links]=await Promise.all([api("source_read",sourceData({revision})),library.episode ? api("source_links",sourceData()) : []]);
  sourceChapter=chapter;sourceRevision=revision;sourceChoices.set(chapter,revision);
  renderSourceNavigation();showSourceRead(read);showSourceLinks(links);clearSourceDraft("sourceLinkForm");
}
bind("sourceChapter","change",async()=>{
  const chapter=Number(el("sourceChapter").value), rows=collectionRevisions().filter(r=>r.chapter===chapter);
  if(rows.length) await openSource(chapter,sourceChoices.get(chapter) || rows[0].id);
  else renderSourceNavigation();
});
bind("sourceRevision","change",()=>openSource(sourceChapter,Number(el("sourceRevision").value)));
bind("sourceCollection","change",async()=>{
  const next=el("sourceCollection").value;el("sourceCollection").value=sourceCollection || "";
  if(!leaveSource(sourceDrafts)) return;
  const nextState=await api("source_state",sourceData());
  if(next && !nextState.collections.some(c=>c.id===next)) throw Error("Bộ nguồn không còn trong thư viện. Tải lại danh sách.");
  commitSourceCollection(nextState,next || null);
});
bind("newSourceCollection","click",()=>{
  if(!leaveSource(sourceDrafts)) return;
  commitSourceCollection(sourceState,null);
});
bind("sourceCollectionForm","submit",async()=>{
  const previous=sourceCollection;
  const result=await api("source_collection",sourceData({title:el("sourceTitle").value,language:el("sourceLanguage").value,
    edition:el("sourceEdition").value,reference:el("sourceReference").value,notes:el("sourceNotes").value}));
  const state=await api("source_state",sourceData());
  if(previous!==result.collection) {
    commitSourceCollection(state,result.collection);
    el("message").textContent="Đã tạo bộ nguồn. Chọn tệp mới và xem trước trước khi nhập.";
    return;
  }
  sourceState=state;sourceCollection=result.collection;
  el("sourceCollection").replaceChildren(option("Chọn bộ nguồn",""),...state.collections.map(c=>option(c.title+" · "+c.language,c.id)));
  sourceCollectionFields();renderSourceNavigation();
  if(previous!==sourceCollection || !library.formDirty?.has("sourceContextForm")) renderSourceContext();
  clearSourceDraft("sourceCollectionForm");
  invalidateSourcePreview();
  el("message").textContent="Đã lưu bộ nguồn.";
});
async function sourceFileBytes(file) {
  if(file.size>2097152) throw Error("Mỗi tệp tối đa 2 MiB.");
  let binary="";const bytes=new Uint8Array(await file.arrayBuffer());
  for(let n=0;n<bytes.length;n+=8192) binary+=String.fromCharCode(...bytes.subarray(n,n+8192));
  return btoa(binary);
}
function uploadFiles() {return el("sourceFolder").files.length ?
  [...el("sourceFolder").files].filter(file=>file.name.toLowerCase().endsWith(".txt")) : [...el("sourceFiles").files];}
function uploadPath(file) {return file.webkitRelativePath ? file.webkitRelativePath.split("/").slice(1).join("/") : file.name;}
function invalidateSourcePreview() {sourcePreviewRequest=null;el("sourceApply").disabled=true;el("sourcePreview").replaceChildren();}
for(const id of ["sourceFiles","sourceFolder"]) el(id).addEventListener("change",()=>{
  el(id==="sourceFiles" ? "sourceFolder" : "sourceFiles").value="";
  invalidateSourcePreview();sourceDirty("sourceImport");
  el("sourceUploadRows").replaceChildren(...uploadFiles().map((file,i)=>{
    const label=document.createElement("label"),input=document.createElement("input");
    input.type="number";input.min=0;input.max=999999;input.dataset.upload=i;
    const numbers=file.name.match(/\d+/g);input.value=numbers?.length===1 ? Number(numbers[0]) : "";
    label.append(uploadPath(file)+" · số chương (xác nhận)",input);return label;
  }));
});
el("sourceImport").addEventListener("input",invalidateSourcePreview);
el("sourceCollectionForm").addEventListener("input",invalidateSourcePreview);
bind("sourceImport","submit",async()=>{
  invalidateSourcePreview();
  const files=uploadFiles(),manifest=el("sourceManifest").files[0];
  const request=sourceData({layout:el("sourceLayout").value,files:await Promise.all(files.map(async(file,i)=>{
    const input=document.querySelector('[data-upload="'+i+'"]');
    if(!manifest && input.value==="") throw Error("Xác nhận số chương cho từng tệp.");
    return {path:uploadPath(file),order:Number(input.value),bytes:await sourceFileBytes(file)};
  }))});
  if(manifest) request.manifest={bytes:await sourceFileBytes(manifest)};
  const preview=await api("source_preview",request);
  el("sourcePreview").replaceChildren(sourceParagraph(preview.errors.join(" · ") ||
    "Chương thiếu giữa danh mục: "+(preview.missing.join(", ") || "không có")),...preview.documents.map(d=>sourceParagraph(
      "Chương "+d.chapter+" · "+({new:"Tài liệu mới",revision:"Tạo phiên bản mới",identical:"Đã có, giữ nguyên"}[d.status])+
      " · "+d.original_characters+" ký tự gốc · "+d.before.paragraphs+" → "+d.after.paragraphs+" đoạn · "+d.settings.layout+
      ""+(d.warning ? " · Cảnh báo bố cục: "+d.warning : ""))));
  el("sourcePreview").append(uxDetails("Danh tính, byte và checksum của bản xem trước",preview));
  sourcePreviewRequest=preview.token ? {...request,token:preview.token} : null;el("sourceApply").disabled=!sourcePreviewRequest;
});
bind("sourceApply","click",async()=>{
  if(!sourcePreviewRequest) return;
  if(sourcePreviewRequest.collection!==sourceCollection || sourcePreviewRequest.story!==library.story || sourcePreviewRequest.episode!==library.episode) {
    invalidateSourcePreview();throw Error("Bản xem trước thuộc bộ nguồn khác. Chọn tệp và xem trước lại.");
  }
  if(!leaveSource(["sourceContextForm"])) return;
  const result=await api("source_apply",sourcePreviewRequest);
  const state=await api("source_state",sourceData());sourceState=state;
  invalidateSourcePreview();renderSourceNavigation();renderSourceContext();clearSourceDraft("sourceImport");clearSourceDraft("sourceContextForm");
  uxStatus("message","Đã nhập "+result.revisions.length+" bản nguồn. Lựa chọn của tập và tham chiếu cũ được giữ.",result);
});
bind("sourceScriptVersion","change",async()=>{
  const next=Number(el("sourceScriptVersion").value),previous=sourceScript?.version || "";el("sourceScriptVersion").value=previous;
  if(!next || !leaveSource(["sourceLinkForm"])) return;
  const saved=await api("read",{episode:library.episode,version:next});
  sourceScript={...saved,version:next};el("sourceScriptVersion").value=next;
  el("sourceScript").replaceChildren(sourceParagraph(uxVersionLabel(next)+" · "+saved.words+" đơn vị lời dẫn theo bộ đếm pipeline"),
    ...saved.script.sections.map((s,i)=>sourceParagraph("Đoạn "+(i+1)+" · "+s.text)),uxDetails("Bản kịch bản chính xác",{version:next,...saved}));
  el("sourceSection").replaceChildren(...saved.script.sections.map((s,i)=>option("Đoạn "+(i+1),s.beat_id)));renderSourceLinkScope();clearSourceDraft("sourceLinkForm");
});
bind("sourceLinkForm","submit",async()=>{
  await api("source_link",sourceData({revision:sourceRevision,script_version:sourceScript?.version,
    section:el("sourceSection").value,passage:el("sourcePassage").value,notes:el("sourceLinkNotes").value}));
  const links=await api("source_links",sourceData());showSourceLinks(links);clearSourceDraft("sourceLinkForm");
  el("message").textContent="Đã ghi tham chiếu thủ công; chưa xác minh tính đúng nội dung.";
});
bind("sourceSearchForm","submit",async()=>{
  const revisions=[...new Set(collectionRevisions().map(r=>r.chapter))].map(n=>sourceChoices.get(n) || collectionRevisions().find(r=>r.chapter===n).id);
  const results=await api("source_search",sourceData({revisions,query:el("sourceQuery").value}));
  el("sourceSearchResults").replaceChildren(sourceParagraph(results.length+" đoạn khớp · chỉ tìm trong các bản đã chọn để đọc (chương chưa chọn dùng bản mới nhất)."),...results.map(hit=>{
    const button=document.createElement("button");button.textContent=uxSourceLabel(sourceState.revisions.find(r=>r.id===hit.revision))+" · đoạn "+hit.passage.label+" · "+hit.passage.text.slice(0,180);
    button.addEventListener("click",()=>perform(()=>openSource(hit.chapter,hit.revision)));const item=node("div");item.append(button,uxDetails("Danh tính chính xác của kết quả nguồn",hit));return item;
  }));
});
bind("sourceContextForm","submit",async()=>{
  const current=[],history=[],ep=library.rows.find(r=>r.id===library.episode),start=Number(ep?.chapters.split(/[–-]/)[0]);
  for(const check of el("sourceContextRows").querySelectorAll("input:checked")) {
    const chapter=Number(check.dataset.chapter),select=el("sourceContextRows").querySelector('select[data-chapter="'+chapter+'"]');
    if(!select.value) throw Error("Chọn phiên bản cho chương "+chapter+".");
    (chapter<start ? history : current).push(Number(select.value));
  }
  await api("source_select",sourceData({expected:sourceDisplayedSelectionRevision,selection:{collection:sourceCollection,current,history}}));
  try {
    sourceState=await api("source_state",sourceData());renderSourceContext();clearSourceDraft("sourceContextForm");
    renderStudioSourceSummary(sourceState);
  } catch(error) {renderStudioSourceSummary(null,true);throw Error("Đã lưu lựa chọn nguồn; chưa tải được bản tóm tắt. "+error.message);}
  el("message").textContent="Đã ghim bộ phiên bản nguồn. Bản nhập mới không thay lựa chọn này.";
});
function downloadSource(result,type) {
  const raw=Uint8Array.from(atob(result.bytes),c=>c.charCodeAt(0)),url=URL.createObjectURL(new Blob([raw],{type})),a=document.createElement("a");
  a.href=url;a.download=result.filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
bind("sourceOriginal","click",async()=>downloadSource(await api("source_original",sourceData({revision:sourceRevision})),"text/plain;charset=utf-8"));
bind("sourceExport","click",async()=>{
  const result=await api("source_export",sourceData({expected:sourceDisplayedSelectionRevision,glossary:el("sourceIncludeGlossary").checked,script_version:sourceScript?.version}));
  downloadSource(result,"application/zip");el("message").textContent="Đã xuất đúng bộ nguồn đã ghim. Hash từng tệp có trong manifest.json; số ký tự nguồn và đơn vị lời dẫn là hai phép đếm khác nhau.";
});
for(const id of sourceDrafts) el(id).addEventListener("input",()=>sourceDirty(id));
