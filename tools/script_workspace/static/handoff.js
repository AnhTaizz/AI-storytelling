/* Only a confirmed preview of the saved production pin can create a handoff. */
let handoffPreviewRequest=null;
function handoffData(extra={}) {return {story:library.story,episode:library.episode,...extra};}
function invalidateHandoff() {handoffPreviewRequest=null;el("handoffCreate").disabled=true;}
async function handoffAction(task) {
  el("handoffStatus").textContent="";
  try {await task();} catch(err) {uxStatus("handoffStatus",uxMessage(err.message),{error:err.message});throw err;}
}
function renderHandoff(history) {
  el("handoffPanel").hidden=!library.episode;
  invalidateHandoff();el("handoffPreview").replaceChildren();el("handoffStatus").textContent="";
  el("handoffMode").value="manual_unverified";el("handoffPronunciation").checked=true;el("handoffGlossary").checked=false;
  el("handoffWpm").value=Number.isSafeInteger(speed) && speed>0 && speed<=10000 ? speed : 220;
  renderHandoffHistory(history);
}
function renderHandoffHistory(history) {
  const labels={production_pin:"Bản ghim đã khác",newer_draft:"Có bản nháp mới hơn",source_selection:"Lựa chọn nguồn đã khác",
    dictionary_revision:"Revision từ điển đã khác",pronunciation_rules:"Quy tắc phát âm đã khác"};
  el("handoffHistory").replaceChildren(...(history.length ? history.map((item,index)=>{
    const section=document.createElement("section"),heading=document.createElement("strong"),button=document.createElement("button");
    heading.textContent="Gói bàn giao "+(history.length-index)+" · "+uxVersionLabel(item.script_version)+" · "+item.created+" UTC";
    const changes=Object.entries(item.changes).filter(([,changed])=>changed).map(([key])=>labels[key]).join(" · ");
    section.append(heading,sourceParagraph(changes || "Bản ghim, nguồn và từ điển vẫn khớp."),uxDetails("Danh tính và checksum của gói bất biến",item));
    button.textContent="Tải đúng gói đã lưu · ZIP";button.dataset.handoff=item.id;
    button.addEventListener("click",()=>perform(()=>handoffAction(async()=>{
      const result=await api("handoff_download",handoffData({id:item.id}));downloadSource(result,"application/zip");
      uxStatus("handoffStatus","Đã tải gói bất biến · gói bàn giao "+(history.length-index)+" · "+uxVersionLabel(item.script_version),{id:item.id,sha256:result.sha256,script_version:item.script_version,filename:result.filename});
    })));
    section.append(button);return section;
  }) : [sourceParagraph("Chưa có gói. Lưu bản sản xuất, xem trước và xác nhận để tạo gói đầu tiên.")]));
}
el("handoffForm").addEventListener("input",()=>{invalidateHandoff();el("handoffPreview").replaceChildren();});
bind("handoffRefresh","click",()=>handoffAction(async()=>{
  const history=await api("handoff_history",handoffData());renderHandoffHistory(history);invalidateHandoff();
  el("handoffStatus").textContent="Đã cập nhật lịch sử. Xem trước lại trước khi tạo gói mới; các bản nháp đang sửa được giữ.";
}));
bind("handoffForm","submit",()=>handoffAction(async()=>{
  invalidateHandoff();
  const request=handoffData({mode:el("handoffMode").value,wpm:Number(el("handoffWpm").value),
    pronunciation:el("handoffPronunciation").checked,glossary:el("handoffGlossary").checked});
  const preview=await api("handoff_preview",request),m=preview.manifest;
  const heading=document.createElement("h3");heading.textContent="Bản sản xuất · "+uxVersionLabel(m.script_version)+" · "+preview.script.title_idea;
  const duration=Math.floor(m.estimated_seconds/60)+" phút "+m.estimated_seconds%60+" giây";
  const labels={todo:"Chưa duyệt",doing:"Đang duyệt",done:"Chủ sở hữu đã duyệt thủ công"};
  const excluded=Object.entries(m.verification.excluded_references).map(([key,n])=>({unresolved:"Chưa phân giải",future:"Tương lai",unverified:"Chưa xác minh",not_selected:"Ngoài bộ nguồn đã chọn"}[key])+": "+n).join(" · ");
  el("handoffPreview").replaceChildren(heading,
    sourceParagraph(uxScopeLabel({story:m.story_id,season:m.season_id,episode:m.episode_id,chapters:m.chapter_range})),
    sourceParagraph(m.narration_units+" đơn vị lời dẫn · Ước tính "+duration+" ở "+m.options.wpm+" đơn vị/phút"),
    sourceParagraph("Duyệt biên tập: "+labels[m.manual_review]+". Workspace không xác nhận phê duyệt M1/M9."),
    sourceParagraph("Bộ nguồn đã ghim · "+m.source_revisions.map(r=>uxSourceLabel(sourceState.revisions.find(s=>s.id===r.revision))).join(", ")),
    sourceParagraph(m.pronunciation_revision ? "Từ điển cách đọc đã ghim theo phạm vi" : "Không có cách đọc phù hợp phạm vi"),uxDetails("Manifest và Script nguyên gốc của bản xem trước",{manifest:m,script:preview.script}),
    sourceParagraph("Tham chiếu bị loại: "+excluded),...preview.warnings.map(sourceParagraph),
    sourceParagraph("Tệp sẽ chụp: "+Object.keys(m.files).join(", ")),
    ...preview.script.sections.map((s,index)=>{
      const block=document.createElement("section"),title=document.createElement("strong");title.textContent="Đoạn "+(index+1)+" · "+uxVersionLabel(m.script_version);
      block.append(title,sourceParagraph(s.text));return block;
    }));
  handoffPreviewRequest={...request,token:preview.token,script_version:m.script_version,source_revision:m.source_selection_revision};
  el("handoffCreate").disabled=false;
}));
bind("handoffCreate","click",()=>handoffAction(async()=>{
  const request=handoffPreviewRequest;
  if(!request) return;
  if(request.story!==library.story || request.episode!==library.episode) {invalidateHandoff();throw Error("Tập đã đổi. Xem trước lại.");}
  if(!confirm("Tạo gói từ bản sản xuất "+uxVersionLabel(request.script_version)+", bộ nguồn đã ghim và cách đọc vừa xem? Gói giữ nguyên lời dẫn; đây không phải phê duyệt M1/M9 hay tạo âm thanh.")) return;
  try {
    const created=await api("handoff_create",{...request,confirm:true});
    invalidateHandoff();
    await refreshStudioOverview();
    renderHandoffHistory(await api("handoff_history",handoffData()));
    uxStatus("handoffStatus","Đã lưu gói bàn giao từ "+uxVersionLabel(created.script_version)+". Lịch sử và byte gốc được giữ.",created);
  } catch(err) {invalidateHandoff();throw err;}
}));
