/* Read-only presentation helpers. IDs remain values, never inferred identities. */
const uxLabels={chapter:"Chương",chapters:"Phạm vi chương",cutoff:"Chỉ biết đến chương",status:"Trạng thái",origin:"Xuất xứ",kind:"Loại",filename:"Tên tệp",title:"Tên",scope:"Phạm vi",valid:"Hợp lệ cấu trúc",warnings:"Cần lưu ý",errors:"Lỗi",error:"Lỗi",missing:"Còn thiếu",overlaps:"Chương giao nhau",duplicates:"Trùng lặp",duplicate_content:"Nội dung trùng",layout:"Bố cục",notes:"Ghi chú",provenance:"Xuất xứ",historical_notes:"Ghi chú lịch sử",narration_units:"Đơn vị lời dẫn",seconds_estimate:"Giây ước tính",sections:"Số đoạn",length_compliant:"Trong khoảng độ dài",minimum:"Tối thiểu",maximum:"Tối đa",target:"Mục tiêu",through_chapter:"Đến chương",first_chapter:"Xuất hiện đầu",known_through:"Thông tin đến chương",text:"Nội dung",summary:"Tóm tắt",reason:"Lý do",advisory:"Cảnh báo tham khảo",excluded:"Không đủ điều kiện",omitted:"Bị bỏ khỏi ngữ cảnh",selected:"Được chọn",language:"Ngôn ngữ",stream:"Luồng nguồn",edition:"Ấn bản",reference:"Tham chiếu",collection:"Bộ nguồn",current:"Nguồn tập hiện tại",history:"Nguồn chương trước",count:"Số lượng",total:"Tổng số",confirmed:"Đã xác nhận thủ công",source_reference:"Tham chiếu nguồn",scope_verified:"Phạm vi có căn cứ",schema_valid:"Đúng cấu trúc",contract:"Yêu cầu đầu ra",compliant:"Đáp ứng yêu cầu",format_compliant:"Đúng định dạng yêu cầu",alignment:"Đối chiếu với dàn ý",findings:"Phát hiện",rule:"Quy tắc",confidence:"Loại bằng chứng",confidence_label:"Loại bằng chứng",duplicate:"Trùng",new:"Mới",source_verification:"Kiểm tra binding nguồn"};
const uxValues={true:"Có",false:"Không",verified:"Binding nguồn đã kiểm tra",unverified:"Chưa xác minh",historical_unknown:"Lịch sử — không biết input gốc",historical_exact:"Lịch sử — có input tự cung cấp",studio_prepared:"Chuẩn bị trong Studio",manual:"Nhập tay",imported:"Nhập từ tệp",generated:"Pipeline tạo",external:"Nhập ngoài",ready:"Có thể đọc",invalid:"Cần kiểm tra lỗi",prepared:"Đã chuẩn bị, chưa xác minh đã gửi",matched:"Khớp dàn ý",mismatched:"Không khớp dàn ý",unverifiable_txt:"TXT chưa xác minh được beat",not_applicable:"Không áp dụng",character_budget:"Vượt giới hạn ký tự",passage_budget:"Vượt giới hạn số đoạn",event:"Sự kiện",fact:"Thông tin nhân vật",relationship:"Quan sát quan hệ"};
const uxTechnical=/^(id|.*_id|.*_ids|sha256|.*_sha256|fingerprint|.*_fingerprint|token|revision|.*_revision|manifest|format|schema|observed|locator|.*_locator|reference_span|original_bytes|bytes|prompt)$/;
function uxText(value){if(value===null||value===undefined)return "Chưa biết";return uxValues[String(value)]??String(value);}
function uxDetails(title,value){const d=panel("",title);d.removeAttribute("id");d.className="technical-inspection";d.append(node("pre",typeof value==="string"?value:JSON.stringify(value,null,2)));return d;}
function uxReadable(value,depth=0){
  if(value===null||typeof value!=="object")return node("span",uxText(value));
  if(depth>5)return uxDetails("Xem đầy đủ dữ liệu lồng nhau",value);
  if(Array.isArray(value)){
    const box=node("div",undefined,"readable-list");let offset=0;
    const more=action("Xem thêm",()=>append(),true);
    function append(){more.remove();for(const v of value.slice(offset,offset+20)) {const row=node("div",undefined,"readable-row");row.append(uxReadable(v,depth+1));box.append(row);}offset+=20;if(offset<value.length){more.textContent="Xem thêm (còn "+(value.length-offset)+")";box.append(more);}}
    if(value.length)append();else box.append(node("p","Không có mục nào."));return box;
  }
  const dl=node("dl",undefined,"readable-summary"),technical={};
  for(const [key,v] of Object.entries(value)){
    if(uxTechnical.test(key)){technical[key]=v;continue;}
    const dd=node("dd");dd.append(uxReadable(v,depth+1));dl.append(node("dt",uxLabels[key]||key.replaceAll("_"," ")),dd);
  }
  const box=node("div");box.append(dl);if(Object.keys(technical).length)box.append(uxDetails("Danh tính và dữ liệu kỹ thuật",technical));return box;
}
function uxArtifactName(item){
  const filename=item.filename||item.payload?.filename;
  if(filename&&!/[a-f0-9]{32}/i.test(filename))return filename;
  return ({run:"Phiên viết",candidate:"Bản viết nhận về",plan:"Dàn ý",assessment:"Nhận xét",template:"Mẫu viết"})[item.kind]||"Bản ghi đã lưu";
}
const uxStrategyLabels={direct:"Viết thẳng từ nguồn",planner:"Lập dàn ý",writer:"Viết từ dàn ý",compression:"Rút gọn bản viết",review:"Phản biện bản viết",historical_response:"Phản hồi lịch sử"};
function uxTemplateName(t){return t.id.startsWith("builtin")?(uxStrategyLabels[t.payload.strategy]||t.payload.title):t.payload.title;}
function uxArtifactReadView(item){
  let box=el("wbArtifactReadable");if(!box){box=node("section",undefined,"ux-summary");box.id="wbArtifactReadable";el("wbArtifactRead").closest("details").before(box);}
  box.replaceChildren(node("h2",wbArtifactLabel(item)),node("p",wbContractLabel(item.payload)));
  const sections=item.payload.script?.sections||item.payload.content?.beats;
  if(sections)for(const [i,s] of sections.entries())box.append(node("h3","Đoạn "+(i+1)),node("p",s.text||s.description||s.summary||"Xem cấu trúc đầy đủ trong nâng cao."));
  else box.append(node("p","Bản này không có lời dẫn để hiển thị. Cấu trúc và byte gốc vẫn có trong nâng cao / tải tệp."));
  box.scrollIntoView({block:"nearest"});
}
function uxScopeLabel(scope){const story=library.stories?.find(s=>s.id===scope?.story),season=library.seasons?.find(s=>s.id===scope?.season),ep=library.rows.find(r=>r.id===scope?.episode);return [story?.title,season?.title,ep?"Tập "+ep.number+(ep.title?": "+ep.title:""):null,scope?.chapters?"Chương "+scope.chapters:null].filter(Boolean).join(" · ")||"Chưa chọn tập";}
function uxSize(text){const value=String(text??"");return {characters:[...value].length,bytes:new TextEncoder().encode(value).length};}
