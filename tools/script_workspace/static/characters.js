/* Editorial character library. Every change uses the loaded story revision. */
const characterFields=["display","pronoun","first_chapter","known_through","notes"];
const characterLists=["original_names","romanized_names","aliases","nicknames","references"];
let characterState={revision:0,characters:[]}, selectedCharacter=null, importRequest=null;
let committedCharacterFilters={};
const characterFilterIds=["characterSearch","characterCutoff","characterStatus","characterArchived"];
function characterFilterValues() {
  return Object.fromEntries(characterFilterIds.map(id=>[id,el(id).type==="checkbox" ? el(id).checked : el(id).value]));
}
const lines=value=>value.split("\n").map(s=>s.trim()).filter(Boolean);
function characterData(extra={}) {
  return {story:library.story,revision:characterState.revision,...extra};
}
function characterDirty() {
  library.dirty=true;
  library.formDirty ||= new Set();
  library.formDirty.add("characterForm");
}
function clearCharacterDraft() {
  library.formDirty?.delete("characterForm");
  library.dirty=Boolean(library.scriptDirty || library.formDirty?.size);
}
function leaveCharacter() {
  return !library.formDirty?.has("characterForm") || confirm("Bỏ thay đổi nhân vật chưa lưu?");
}
function renderCharacters(state,story,row) {
  characterState=state || {revision:0,characters:[]};
  el("characterPanel").hidden=!story;
  el("characterStory").textContent=library.stories.find(s=>s.id===story)?.title || "";
  importRequest=null; el("importProposals").replaceChildren(); el("applyCharacters").disabled=true;
  el("characterResults").replaceChildren();
  const end=row?.chapters.split(/[–-]/).at(-1);
  el("characterCutoff").value=end || "";
  el("characterSearch").value="";el("characterArchived").checked=false;el("characterStatus").value="";
  el("characterVersion").replaceChildren(...library.history.map(h=>option(titleOf(h),h.id)));
  el("characterScan").disabled=!library.history.length;
  el("pronunciationPreview").disabled=!library.history.length;
  filterCharacters();
}
function filterCharacters() {
  const term=el("characterSearch").value.toLocaleLowerCase("vi");
  const cutoff=Number(el("characterCutoff").value)||null, status=el("characterStatus").value;
  const rows=characterState.characters.filter(c=>
    (el("characterArchived").checked || !c.archived) &&
    (!cutoff || (c.first_chapter && c.known_through && c.scope_verified && c.first_chapter<=cutoff && c.scope_minimum<=cutoff)) &&
    (!status || (status==="confirmed" ? c.confirmed : c.origin===status)) &&
    [c.display,...c.original_names,...c.romanized_names,...c.aliases,...c.nicknames].join(" ").toLocaleLowerCase("vi").includes(term));
  el("characterSelect").replaceChildren(option("Chọn nhân vật",""),...rows.map(c=>option(uxNamed(c,rows,"Nhân vật")+(c.archived ? " · lưu trữ" : ""),c.id)));
  el("characterCount").textContent=rows.length+" nhân vật trong phạm vi. Thông tin chưa rõ chương được ẩn khi lọc theo chương.";
  editCharacter(null);
  committedCharacterFilters=characterFilterValues();
}
function editCharacter(character) {
  clearCharacterDraft();
  selectedCharacter=character;
  el("characterForm").reset();
  el("portraitPreview").hidden=!character?.portrait;
  if(character?.portrait) el("portraitPreview").src="data:"+character.portrait.mime+";base64,"+character.portrait.bytes;
  else el("portraitPreview").removeAttribute("src");
  for(const field of characterFields) el("char_"+field).value=character?.[field] ?? "";
  for(const field of characterLists) el("char_"+field).value=(character?.[field] || []).join("\n");
  el("char_confirmed").checked=character?.confirmed || false;
  const pronunciation=character?.pronunciation || {};
  el("pronunciationHint").value=pronunciation.hint || "";
  el("pronunciationAliases").value=(pronunciation.aliases || []).join("\n");
  el("pronunciationVariants").value=Object.entries(pronunciation.variants || {}).map(([k,v])=>k+"="+v).join("\n");
  el("pronunciationConfirmed").checked=pronunciation.confirmed || false;
  el("characterIdentity").textContent=character ? uxNamed(character,characterState.characters,"Nhân vật")+" · "+(character.origin==="imported" ? "Nhập từ tệp" : "Nhập tay")+
    (character.edited_manually ? " · Đã sửa thủ công" : "")+" · "+(character.confirmed ? "Chủ sở hữu xác nhận tên" : "Tên chưa được chủ sở hữu xác nhận") : "Nhân vật mới";
  el("characterScope").textContent=character ?
    "Mốc thông tin tối thiểu đã lưu: "+(character.scope_minimum || "chưa rõ")+
    (character.scope_verified ? ". Giữ mốc hoặc tăng khi bổ sung dữ liệu." :
      ". Nguồn còn tham chiếu chưa xác minh chương; bản ghi được loại khỏi kiểm tra và xuất theo chương.") : "";
  el("characterSources").textContent=(character?.imports || []).map(s=>s.reference+" · khóa nguồn "+(s.key || "—")+" · SHA256 "+s.artifact_sha256+
    (s.imported_confirmation ? " · Tệp tự khai confirmed; cần chủ sở hữu xác nhận lại" : "")).join("\n");
  uxSetTechnical("characterIdentity",character ? {id:character.id,imports:character.imports,revision:characterState.revision}:null);
  el("archiveCharacter").disabled=!character;
  el("archiveCharacter").textContent=character?.archived ? "Mở lại nhân vật" : "Lưu trữ nhân vật";
}
async function refreshCharacters(preferredId=null) {
  const state=await api("characters",{story:library.story});
  renderCharacters(state,library.story,library.rows.find(r=>r.id===library.episode));
  if(preferredId && [...el("characterSelect").options].some(o=>o.value===preferredId)) {
    el("characterSelect").value=preferredId;
    editCharacter(state.characters.find(c=>c.id===preferredId));
  }
}
bind("characterFilters","submit",async()=>{
  if(!leaveCharacter()) {
    for(const [id,value] of Object.entries(committedCharacterFilters)) {
      if(el(id).type==="checkbox") el(id).checked=value;
      else el(id).value=value;
    }
    return;
  }
  filterCharacters();
});
bind("characterSelect","change",async()=>{
  const id=el("characterSelect").value;
  el("characterSelect").value=selectedCharacter?.id || "";
  if(!leaveCharacter()) return;
  editCharacter(characterState.characters.find(c=>c.id===id)||null);
  el("characterSelect").value=id;
});
bind("newCharacter","click",async()=>{if(leaveCharacter()) editCharacter(null);});
el("characterForm").addEventListener("input",characterDirty);
bind("characterForm","submit",async()=>{
  const c={id:selectedCharacter?.id};
  for(const field of characterFields) c[field]=["first_chapter","known_through"].includes(field) ?
    (el("char_"+field).value ? Number(el("char_"+field).value) : null) : el("char_"+field).value;
  for(const field of characterLists) c[field]=lines(el("char_"+field).value);
  c.confirmed=el("char_confirmed").checked;
  const variants={};
  for(const line of lines(el("pronunciationVariants").value)) {
    const separator=line.indexOf("=");
    if(separator<1 || !line.slice(separator+1).trim()) throw Error("Biến thể dùng dạng engine=cách đọc, mỗi dòng một mục.");
    variants[line.slice(0,separator).trim()]=line.slice(separator+1).trim();
  }
  c.pronunciation={hint:el("pronunciationHint").value,aliases:lines(el("pronunciationAliases").value),
    variants,confirmed:el("pronunciationConfirmed").checked};
  if((c.confirmed || c.pronunciation.confirmed) &&
      !confirm("Xác nhận các tên, đại từ và cách đọc được đánh dấu do chủ sở hữu kiểm tra?")) return;
  const file=el("portraitFile").files[0];
  if(file) {
    if(file.size>2097152) throw Error("Ảnh vượt quá 2 MiB.");
    const bytes=new Uint8Array(await file.arrayBuffer());
    let binary="";
    for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    c.portrait_bytes=btoa(binary);
  }
  const saved=await api("character_save",characterData({character:c}));await refreshCharacters(saved.id);
  el("message").textContent="Đã lưu nhân vật. Kịch bản đã lưu giữ nguyên.";
});
bind("archiveCharacter","click",async()=>{
  if(!leaveCharacter() || !confirm("Thay trạng thái lưu trữ nhân vật và giữ dữ liệu?")) return;
  await api("character_archive",characterData({id:selectedCharacter.id,archived:!selectedCharacter.archived}));
  await refreshCharacters();
});
bind("characterImport","submit",async()=>{
  const file=el("characterFile").files[0];
  if(!file || file.size>2097152) throw Error("Chọn tệp JSON/YAML tối đa 2 MiB.");
  let content;
  try { content=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer()); }
  catch { throw Error("Tệp phải dùng mã hóa UTF-8 hợp lệ."); }
  const request={story:library.story,content,reference:el("characterReference").value,
    known_through:Number(el("importThrough").value)};
  const response=await api("character_preview",request);
  importRequest={...request,revision:response.revision,token:response.token};
  el("importProposals").replaceChildren(...response.proposals.map((p,i)=>{
    const card=document.createElement("section"), label=document.createElement("label"), note=document.createElement("p"), select=document.createElement("select");
    label.textContent=p.incoming.display+" · "+({add:"Thêm mới",update:"Cập nhật",conflict:"Cần chọn danh tính"}[p.status]);
    note.textContent="Tên đề xuất: "+p.incoming.display+" · Đại từ: "+(p.incoming.pronoun || "chưa có")+
      "\nTên gốc: "+p.incoming.original_names.join(", ")+" · Tên Latin: "+p.incoming.romanized_names.join(", ")+
      "\nTên khác: "+p.incoming.aliases.join(", ")+" · Xuất hiện đầu: "+(p.incoming.first_chapter || "chưa rõ")+
      " · Thông tin đến chương: "+p.incoming.known_through+
      "\nNguồn: "+p.incoming.source.reference+
      (p.current ? "\nHiện tại: "+p.current.display+" · "+(p.current.pronoun || "chưa có đại từ") : "")+
      "\nTên và đại từ đã xác nhận, hoặc do nguồn khai confirmed, được giữ. Tệp nhập không tự xác nhận thay chủ sở hữu.";
    select.id="characterChoice"+i;
    select.append(option("Bỏ qua","skip"),option("Tạo nhân vật riêng","new"),
      ...characterState.characters.map(c=>option(uxNamed(c,characterState.characters,"Nhân vật")+(c.confirmed ? " · đã xác nhận" : ""),c.id)));
    select.value=p.target || (p.status==="add" ? "new" : "skip");
    label.append(select);card.append(label,note,uxDetails("Danh tính và nguồn nguyên gốc",{proposal:p,choices:characterState.characters.map(c=>({id:c.id,display:c.display,confirmed:c.confirmed}))}));return card;
  }));
  el("applyCharacters").disabled=!response.proposals.length;
});
el("characterImport").addEventListener("input",()=>{
  importRequest=null;
  el("applyCharacters").disabled=true;
  el("importProposals").replaceChildren();
});
bind("applyCharacters","click",async()=>{
  if(!importRequest || !leaveCharacter()) return;
  const choices=[...el("importProposals").querySelectorAll("select")].map(s=>s.value);
  await api("character_apply",{...importRequest,choices});await refreshCharacters();
  el("message").textContent="Đã áp dụng bản xem trước. Tên đã xác nhận được giữ.";
});
async function downloadCharacterArtifact(action,filename) {
  const cutoff=Number(el("characterCutoff").value);
  const value=await api(action,{story:library.story,episode:library.episode,cutoff});
  const blob=new Blob([JSON.stringify(value,null,2)+"\n"],{type:"application/json;charset=utf-8"});
  const url=URL.createObjectURL(blob), a=document.createElement("a");
  a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
bind("exportPronunciation","click",()=>downloadCharacterArtifact("pronunciation_export","pronunciation-v1.json"));
bind("exportGlossary","click",()=>downloadCharacterArtifact("glossary_export","glossary-v0.json"));
async function scriptCharacterCheck(action) {
  const request={story:library.story,episode:library.episode,version:Number(el("characterVersion").value),
    cutoff:Number(el("characterCutoff").value)};
  const [result,saved]=await Promise.all([api(action,request),api("read",{episode:request.episode,version:request.version})]);
  const blocks=saved.script.sections.map((s,i)=>{
    const block=document.createElement("section"), title=document.createElement("strong"), paragraph=document.createElement("p");
    title.textContent=uxVersionLabel(request.version)+" · đoạn "+(i+1);
    paragraph.textContent=action==="pronunciation_preview" ? result.sections[i].text : s.text;
    block.append(title,paragraph);
    for(const f of (result.findings || []).filter(f=>f.section===s.beat_id)) {
      const message=document.createElement("p");
      message.className="characterFinding";
      message.textContent=({confirmed_name:"Lệch quy tắc tên đã xác nhận",ambiguous_name:"Tên trùng nhiều nhân vật, cần đọc ngữ cảnh",proposed_name:"Tên chưa xác nhận cần xem lại",pronoun_warning:"Gợi ý đại từ, cần người đọc kiểm tra"}[f.kind])+ " · "+f.message;
      block.append(message);
    }
    return block;
  });
  const note=document.createElement("p");
  note.textContent=action==="pronunciation_preview" ? "Bản xem trước dùng cách đọc đã xác nhận. Tên chung của nhiều nhân vật được giữ nguyên, kể cả khi chỉ một người có cách đọc đã xác nhận. "+(result.ambiguous || []).join(", ") :
    (result.findings.length+" gợi ý trong phạm vi chương. Đọc lại ngữ cảnh trước khi sửa.");
  el("characterResults").replaceChildren(note,...blocks,uxDetails("Danh tính và kết quả kiểm tra nguyên gốc",{request,result}));
}
bind("characterScan","click",()=>scriptCharacterCheck("character_scan"));
bind("pronunciationPreview","click",()=>scriptCharacterCheck("pronunciation_preview"));
