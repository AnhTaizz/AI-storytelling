/* Library forms share the editor's guarded navigation and error feedback. */
const stages = {script:"Chuẩn bị kịch bản",review:"Chủ sở hữu duyệt thủ công",audio:"Chuẩn bị âm thanh",video:"Dựng video",publication:"Xuất bản"};
const states = {todo:"Chưa làm",doing:"Đang làm",done:"Hoàn tất"};
function readFilters() {
  return {search:el("search").value,archived:el("archived").checked,filter:el("filter").value};
}
function restoreFilters(filters) {
  el("search").value=filters.search;
  el("archived").checked=filters.archived;
  el("filter").value=filters.filter;
}
function visibleStories(stories, filters=library.filters) {
  const term = filters.search.trim().toLocaleLowerCase("vi");
  return stories.filter(s => (filters.archived || !s.archived) &&
    (s.title + " " + s.id + " " + s.metadata).toLocaleLowerCase("vi").includes(term));
}
function episodeRows(rows, story, season, filters=library.filters) {
  const status = filters.filter;
  return rows.filter(r => r.story === story && r.season === season &&
    (!status || JSON.parse(r.production).script === status ||
      (status === "todo" && !JSON.parse(r.production).script)));
}
function renderManagement(row) {
  const story = library.stories.find(s => s.id === library.story);
  el("storyDetails").hidden = !story;
  el("episodeDetails").hidden = !row;
  if (story) {
    const metadata = JSON.parse(story.metadata);
    el("storyId").value = story.id;
    el("storyTitle").value = story.title;
    for (const key of ["alternatives","language","source_type","description","reference"]) el(key).value = metadata[key] || "";
    el("archive").textContent = story.archived ? "Mở lại truyện" : "Lưu trữ truyện";
    el("coverPreview").hidden = !story.has_cover;
    if (story.has_cover) el("coverPreview").src = "/cover?story=" + encodeURIComponent(story.id);
    else el("coverPreview").removeAttribute("src");
  }
  if (row) {
    el("episodeTitle").value = row.title;
    el("chapters").value = row.chapters;
    el("episodeNotes").value = row.notes;
    el("ordering").value = row.ordering;
    const production = JSON.parse(row.production);
    el("productionVersion").replaceChildren(option("Chưa chọn", ""),
      ...library.history.map(h=>option(titleOf(h),h.id)));
    el("productionVersion").value = production.version ?? "";
    for (const key of Object.keys(stages)) el(key+"State").value = production[key] || "todo";
    el("publicationUrl").value = production.url || "";
    el("productionNotes").value = production.notes || "";
    el("productionExport").hidden = !production.version;
    uxStatus("productionPin",production.version ? "Đã ghim "+uxVersionLabel(production.version) : "Chưa chọn bản sản xuất",{episode:row.id,production});
    for (const format of ["txt","json"]) {
      el("production"+format).href="/export."+format+"?episode="+row.id+"&version="+production.version;
    }
    el("productionHistory").replaceChildren(...(production.history || []).map(item=>{
      const block=document.createElement("section"), heading=document.createElement("strong"), details=document.createElement("p");
      const record=item.record;
      heading.textContent=uxVersionLabel(record.version)+" · thay lúc "+item.replaced_at;
      details.textContent=Object.entries(stages).map(([key,label])=>label+" — "+(states[record[key]] || states.todo)).join(" · ") +
        "\n"+(record.url || "")+"\n"+(record.notes || "");
      block.append(heading,details,uxDetails("Hồ sơ sản xuất gốc",item));
      return block;
    }));
    const complete = Object.keys(stages).filter(k=>production[k] === "done").length;
    el("progress").textContent = complete + "/5 bước hoàn tất · Bản mới nhất " + (row.latest ? uxVersionLabel(row.latest) : "chưa có") +
      " · Bản sản xuất " + (production.version ? uxVersionLabel(production.version) : "chưa chọn");
  }
}
async function reloadLibrary(story=library.story, season=library.season, episode=library.episode, filters=library.filters) {
  const [rows, stories, seasons] = await Promise.all([api("library"),api("stories"),api("seasons")]);
  const visible = visibleStories(stories,filters);
  story = visible.some(s=>s.id===story) ? story : visible[0]?.id;
  const available = seasons.filter(s=>s.story===story);
  season = available.some(s=>s.id===season) ? season : available[0]?.id;
  const episodes = episodeRows(rows,story,season,filters);
  await openEpisode(episodes.find(e=>e.id===episode) || episodes[0], rows, {story,season,stories,seasons,filters});
}
for (const [key,label] of Object.entries(stages)) {
  const wrapper=document.createElement("label"), select=document.createElement("select");
  wrapper.append(label);
  select.id=key+"State";
  select.replaceChildren(...Object.entries(states).map(([value,title])=>option(title,value)));
  wrapper.append(select); el("stages").append(wrapper);
}
async function navigateFilters() {
  const requested=readFilters();
  restoreFilters(library.filters);
  if (leaveDraft()) await reloadLibrary(library.story,library.season,library.episode,requested);
}
bind("search","input",navigateFilters);
bind("archived","change",navigateFilters);
bind("filter","change",navigateFilters);
bind("seasons","change",async()=>{
  const next=Number(el("seasons").value);
  el("seasons").value=library.season ?? "";
  if(leaveDraft()) await reloadLibrary(library.story,next,null);
});
bind("createStory","submit",async()=>{
  if(!leaveDraft()) return;
  const id=el("newStoryId").value.trim();
  await api("story",{id,title:el("newStoryTitle").value,create:true});
  await reloadLibrary(id,null,null);
});
bind("storyForm","submit",async()=>{
  if (!allowFormSave("storyForm")) return;
  const data={id:library.story,title:el("storyTitle").value};
  for(const key of ["alternatives","language","source_type","description","reference"]) data[key]=el(key).value;
  await api("story",data); await reloadLibrary();
});
bind("archive","click",async()=>{
  const story=library.stories.find(s=>s.id===library.story);
  if(!confirm(story.archived ? "Mở lại truyện này?" : "Lưu trữ truyện và giữ toàn bộ lịch sử?") || !leaveDraft()) return;
  await api("archive",{id:story.id,archived:!story.archived}); await reloadLibrary();
});
bind("newSeason","submit",async()=>{
  if(!leaveDraft()) return;
  const {season}=await api("season",{story:library.story,title:el("seasonTitle").value});
  await reloadLibrary(library.story,season,null);
});
bind("renameSeason","click",async()=>{
  const title=prompt("Tên mùa / nhóm tập",el("seasons").selectedOptions[0]?.text);
  if(!title || !leaveDraft()) return;
  await api("season",{id:library.season,story:library.story,title}); await reloadLibrary();
});
bind("episodeForm","submit",async()=>{
  if (!allowFormSave("episodeForm")) return;
  await api("episode",{episode:library.episode,title:el("episodeTitle").value,chapters:el("chapters").value,
    notes:el("episodeNotes").value,ordering:Number(el("ordering").value)});
  await reloadLibrary();
});
bind("productionForm","submit",async()=>{
  if (!allowFormSave("productionForm")) return;
  const data={episode:library.episode,version:Number(el("productionVersion").value)||null,
    url:el("publicationUrl").value,notes:el("productionNotes").value};
  const previous=JSON.parse(library.rows.find(row=>row.id===library.episode).production);
  data.expected_version=previous.version ?? null;
  if (previous.version != null && data.version !== previous.version) {
    if (!confirm("Thay bản sản xuất "+uxVersionLabel(previous.version)+"? Tiến độ duyệt, âm thanh, video, xuất bản, URL và ghi chú sẽ đặt lại. Hồ sơ cũ được giữ để tham khảo.")) {
      el("productionVersion").value=previous.version;
      return;
    }
    data.confirm_replace=true;
    data.replace_from=previous.version;
  }
  for(const key of Object.keys(stages)) data[key]=el(key+"State").value;
  await api("production",data); await reloadLibrary();
});
bind("coverFile","change",async()=>{
  const file=el("coverFile").files[0];
  if(!file || !leaveDraft()) return;
  if(file.size>2097152) throw Error("Ảnh vượt quá 2 MiB.");
  const bytes=new Uint8Array(await file.arrayBuffer());
  let binary="";
  for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
  await api("cover",{id:library.story,bytes:btoa(binary)}); await reloadLibrary();
});
function allowFormSave(form) {
  return !(library.scriptDirty || [...(library.formDirty || [])].some(id=>id!==form)) || leaveDraft();
}
document.querySelectorAll("#storyForm,#episodeForm,#productionForm").forEach(form=>{
  form.addEventListener("input",()=>{
    library.dirty=true;
    library.formDirty ||= new Set();
    library.formDirty.add(form.id);
  });
});
perform(()=>reloadLibrary());
