import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import path from "node:path";

export async function characterWorkflow({js,ready,choose,screenshot,send,tmp}) {
  await js("window.confirm=()=>true; el('search').value=''; el('search').dispatchEvent(new Event('input',{bubbles:true}))");
  await ready("el('stories').options.length === 2");
  await js("el('seasons').selectedIndex=0;el('seasons').dispatchEvent(new Event('change'))");
  await ready("el('seasons').selectedIndex === 0 && library.episode === 1");
  await js("el('characterPanel').open=true;el('characterPanel').scrollIntoView()");
  await js("el('characterImport').parentElement.open=true");
  const roster={characters:[{key:"P1",name:"林婉儿",romanized_name:"Lin Waner",aliases:["Nhi"],first_chapter:1,refs:["c1.CH1"]}],warnings:[]};
  await choose("#characterFile","invalid.json",Buffer.from([255]));
  await js("el('characterReference').value='roster-ch1';el('importThrough').value=1;document.querySelector('#characterImport button').click()");
  await ready("el('message').textContent.includes('UTF-8 hợp lệ')");
  assert.equal(await js("characterState.characters.length"),0);
  await choose("#characterFile","roster.json",JSON.stringify(roster));
  await js("el('characterReference').value='roster-ch1';el('importThrough').value=1;document.querySelector('#characterImport button').click()");
  await ready("el('importProposals').querySelectorAll('select').length === 1");
  assert.equal(await js("characterState.characters.length"),0);
  await js("el('importThrough').value=2;el('importThrough').dispatchEvent(new Event('input',{bubbles:true}))");
  assert.equal(await js("el('applyCharacters').disabled"),true);
  await js("el('importThrough').value=1;document.querySelector('#characterImport button').click()");
  await ready("!el('applyCharacters').disabled");
  await js("el('applyCharacters').click()");
  await ready("characterState.characters.length === 1");
  await js("el('characterSelect').selectedIndex=1;el('characterSelect').dispatchEvent(new Event('change'))");
  await ready("selectedCharacter !== null");
  const identity=await js("selectedCharacter.id");
  await js("el('char_display').value='Lâm Uyển Nhi';el('char_pronoun').value='cô';el('char_confirmed').checked=true;el('pronunciationHint').value='Lâm Uyển Ny';el('pronunciationAliases').value='Lin Waner';el('pronunciationVariants').value='demo=Lam';el('pronunciationConfirmed').checked=true;document.querySelector('#characterForm button').click()");
  await ready("characterState.characters[0].confirmed === true");
  await choose("#characterFile","glossary.json",JSON.stringify({format:"STORY_GLOSSARY/v0",characters:[
    {source_names:["林婉儿"],display:"Lin Wrong",also_allowed:["Nhi"],first_chapter:1,pronoun:"hắn",confirmed:true}]}));
  await js("el('characterReference').value='external-glossary';el('importThrough').value=2;document.querySelector('#characterImport button').click()");
  await ready("el('importProposals').textContent.includes('Cần chọn danh tính')");
  assert.equal(await js("el('characterChoice0').value"),"skip");
  await js("el('characterImport').scrollIntoView({block:'start'})");
  await js("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))");
  await screenshot("character-import");
  await js("el('characterChoice0').value='"+identity+"';el('applyCharacters').click()");
  await ready("characterState.characters[0].known_through === 2");
  assert.deepEqual(await js("[characterState.characters[0].display,characterState.characters[0].pronoun]"),["Lâm Uyển Nhi","cô"]);
  await js("document.querySelector('#characterImport button').click()");
  await ready("el('characterChoice0') !== null && el('characterChoice0').value === '"+identity+"'");
  const revision=await js("characterState.revision");
  await js("el('applyCharacters').click()");
  await ready("el('applyCharacters').disabled");
  assert.equal(await js("characterState.revision"),revision);
  assert.equal(await js("characterState.characters.length"),1);
  await js("el('newCharacter').click()");
  await ready("selectedCharacter === null");
  await js("el('char_display').value='Nhân vật tương lai';el('char_first_chapter').value=8;el('char_known_through').value=8;document.querySelector('#characterForm button').click()");
  await ready("characterState.characters.length === 2");
  await js("el('characterSelect').value='"+identity+"';el('characterSelect').dispatchEvent(new Event('change'))");
  await ready("selectedCharacter?.id === '"+identity+"'");
  await js("el('char_display').scrollIntoView({block:'center'})");
  await screenshot("characters");
  await js("el('pronunciationHint').scrollIntoView({block:'center'})");
  await screenshot("character-pronunciation");
  await js("el('archiveCharacter').click()");
  await ready("characterState.characters[0].archived === true");
  await js("el('characterArchived').checked=true;document.querySelector('#characterFilters button').click()");
  await ready("[...el('characterSelect').options].some(o=>o.value==='"+identity+"')");
  await js("el('characterSelect').value='"+identity+"';el('characterSelect').dispatchEvent(new Event('change'))");
  await ready("selectedCharacter?.archived === true");
  await js("el('archiveCharacter').click()");
  await ready("characterState.characters[0].archived === false");
  await js("el('characterStatus').value='confirmed';document.querySelector('#characterFilters button').click()");
  await ready("el('characterSelect').options.length === 2");
  await choose("#file","names.json",JSON.stringify({title_idea:"Kiểm tra tên",sections:[
    {beat_id:"B1",text:"Lin Waner đi về."},{beat_id:"B2",text:"Lâm Uyển Nhi nhìn hắn."}]}));
  await js("document.querySelector('#upload button').click()");
  await ready("library.current.script.title_idea === 'Kiểm tra tên'");
  const scriptBefore=await js("JSON.stringify(library.current.script)");
  const pinBefore=await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version");
  await js("el('characterSelect').value='"+identity+"';el('characterSelect').dispatchEvent(new Event('change'))");
  await ready("selectedCharacter?.id === '"+identity+"'");
  await js("el('char_notes').value='Ghi chú đã lưu';el('char_notes').dispatchEvent(new Event('input',{bubbles:true}));const draftBox=document.querySelector('#sections textarea');draftBox.value='Lời dẫn chưa lưu';draftBox.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#characterForm button').click()");
  await ready("characterState.characters[0].notes === 'Ghi chú đã lưu'");
  assert.deepEqual(await js("[library.dirty,library.scriptDirty,document.querySelector('#sections textarea').value]"),[true,true,"Lời dẫn chưa lưu"]);
  await js("window.confirm=()=>false;el('stories').value='suoi';el('stories').dispatchEvent(new Event('change'))");
  await ready("el('stories').value==='ben-song'");
  assert.equal(await js("library.dirty"),true);
  await js("window.confirm=()=>true;el('episodes').dispatchEvent(new Event('change'))");
  await ready("library.dirty === false");
  await js("el('characterCutoff').value=2;el('characterScan').click()");
  await ready("el('characterResults').textContent.includes('Lệch quy tắc tên đã xác nhận')");
  assert.equal(await js("el('characterResults').textContent.includes('Gợi ý đại từ')"),true);
  await js("el('characterResults').scrollIntoView()");
  await screenshot("character-check");
  await js("el('pronunciationPreview').click()");
  await ready("el('characterResults').textContent.includes('Lâm Uyển Ny')");
  assert.equal(await js("JSON.stringify(library.current.script)"),scriptBefore);
  assert.equal(await js("JSON.parse(library.rows.find(r=>r.id===library.episode).production).version"),pinBefore);
  await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:tmp});
  await js("el('characterCutoff').value=8;el('exportPronunciation').click()");
  await ready("el('message').textContent.includes('sau chương cuối')");
  await js("el('characterCutoff').value=2");
  await js("el('exportPronunciation').click()");
  let dictionary;
  for(let i=0;i<100;i++) {
    try {dictionary=JSON.parse(await readFile(path.join(tmp,"pronunciation-v1.json"),"utf8"));break;}
    catch {await new Promise(resolve=>setTimeout(resolve,100));}
  }
  assert.equal(dictionary?.format,"PRONUNCIATION_DICTIONARY/v1");
  assert.equal(dictionary.characters.length,1);
  assert.equal(dictionary.characters[0].display,"Lâm Uyển Nhi");
  assert.equal(dictionary.characters[0].pronunciation.hint,"Lâm Uyển Ny");
  assert.equal(typeof dictionary.version,"string");
  await js("el('exportGlossary').click()");
  let glossary;
  for(let i=0;i<100;i++) {
    try {glossary=JSON.parse(await readFile(path.join(tmp,"glossary-v0.json"),"utf8"));break;}
    catch {await new Promise(resolve=>setTimeout(resolve,100));}
  }
  assert.equal(glossary?.format,"STORY_GLOSSARY/v0");
  assert.equal(glossary.characters.length,1);
  await js("el('char_notes').value='Ghi chú chưa lưu';el('char_notes').dispatchEvent(new Event('input',{bubbles:true}));window.confirm=()=>true;");
  await js("{const original=window.fetch;window.fetch=(url,init)=>{if(url==='/api/characters'){window.fetch=original;return Promise.resolve(Response.json({error:'Không tải nhân vật'},{status:503}));}return original(url,init);};el('stories').value='suoi';el('stories').dispatchEvent(new Event('change'));}");
  await ready("el('message').textContent === 'Không tải nhân vật'");
  assert.deepEqual(await js("[el('stories').value,el('char_notes').value,library.story]"),["ben-song","Ghi chú chưa lưu","ben-song"]);
  await js("el('stories').value='suoi';el('stories').dispatchEvent(new Event('change'))");
  await ready("library.story === 'suoi'");
  assert.equal(await js("characterState.characters.length"),0);
  console.log("Character browser workflow passed");
}
