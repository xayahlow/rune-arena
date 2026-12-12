'use strict';
window.RuneCombos=(()=>{
 const version=window.SITE_META.dataVersion,api=window.RecommendationAPI;
 const major=v=>{const m=String(v).match(/^(\d+)\.\d+(?:\.\d+)?(?:[a-z]\d*)?$/i);return m?Number(m[1]):null};
 const byId=new Map(window.RUNES.map(r=>[r.id,r])),$=s=>document.querySelector(s);
 let entries=[],chosen=new Set(),offset=0,busy=false;
 function node(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
 function validate(raw){
  if(!raw||typeof raw!=='object'||typeof raw.id!=='string'||raw.id.length>100)throw Error('推荐记录格式不正确');
  const title=typeof raw.title==='string'?raw.title.trim():'',description=typeof raw.description==='string'?raw.description.trim():'';
  if(!title||title.length>80||!description||description.length>5000||major(raw.version)===null)throw Error('标题、说明或版本格式不正确');
  if(!Array.isArray(raw.runeIds)||!raw.runeIds.length||raw.runeIds.length>window.RUNES.length||raw.runeIds.some(id=>!Number.isInteger(id)))throw Error('请选择有效符文卡');
  if(!Number.isFinite(Date.parse(raw.createdAt)))throw Error('发布时间格式不正确');
  return {id:raw.id,title,description,version:raw.version,runeIds:[...new Set(raw.runeIds)],createdAt:raw.createdAt,status:['pending','approved','rejected'].includes(raw.status)?raw.status:'pending'};
 }
 function visible(records=entries,v=version){return records.filter(r=>major(r.version)===major(v)).sort((a,b)=>Date.parse(b.createdAt)-Date.parse(a.createdAt))}
 async function load(reset=true){
  if(busy)return;busy=true;$('#combo-more').disabled=true;$('#combo-refresh').disabled=true;
  try{const rows=await api.list(reset?0:offset);const clean=rows.map(validate);
   entries=reset?clean:[...entries,...clean];offset=reset?rows.length:offset+rows.length;
   $('#combo-more').hidden=rows.length<50;render();$('#combo-message').textContent='';
  }catch(err){$('#combo-message').textContent=err.message;}
  finally{busy=false;$('#combo-more').disabled=false;$('#combo-refresh').disabled=false;}
 }
 function render(){
  const q=$('#combo-search').value.trim().toLowerCase(),list=$('#combo-list');list.replaceChildren();
  const filter=$('#combo-status').value;const rows=visible(entries).filter(r=>['pending','approved'].includes(r.status)&&(!filter||r.status===filter)).filter(r=>(r.title+r.description+r.runeIds.map(id=>byId.get(id)?.name||'').join('')).toLowerCase().includes(q));
  if(!rows.length)list.append(node('p','combo-empty',q?'没有匹配的推荐组合。':'当前大版本还没有推荐组合，来发布第一组吧。'));
  for(const r of rows){
   const card=node('article','combo-card');card.append(node('h3','',r.title));
   card.append(node('p','combo-meta',({approved:'已通过 · ',pending:'待审核 · ',rejected:'已移除 · '}[r.status])+'发布版本 '+r.version+' · '+new Date(r.createdAt).toLocaleString('zh-CN')));
   const runes=node('div','combo-runes');
   for(const id of r.runeIds){const rune=byId.get(id),b=node('button');b.type='button';
    if(rune){const img=node('img');img.src=rune.icon;img.alt='';img.loading='lazy';b.append(img,node('span','',rune.name));b.onclick=()=>openRune(rune)}
    else{b.textContent='已移除的符文 #'+id;b.disabled=true}
    runes.append(b);
   }
   card.append(runes,node('p','description',r.description));
   list.append(card);
  }
 }
 function selectRender(){
  $('#combo-selected-count').textContent='已选择 '+chosen.size+' 张符文卡（点击可移除）';
  const target=$('#combo-selected');target.replaceChildren();
  for(const id of chosen){const b=node('button','',byId.get(id).name+' ×');b.type='button';b.onclick=()=>{chosen.delete(id);selectRender();picker()};target.append(b)}
 }
 function picker(){
  const q=$('#combo-picker-search').value.trim().toLowerCase(),target=$('#combo-picker');target.replaceChildren();
  for(const r of window.RUNES.filter(r=>r.active!==false&&(r.name+r.text).toLowerCase().includes(q))){
   const b=node('button');b.type='button';b.setAttribute('aria-pressed',chosen.has(r.id));const img=node('img');img.src=r.icon;img.alt='';img.loading='lazy';b.append(img,node('span','',r.name));
   b.onclick=()=>{chosen.has(r.id)?chosen.delete(r.id):chosen.add(r.id);selectRender();picker()};target.append(b);
  }
 }
 $('#combo-scope').textContent='当前 '+major(version)+'.x · 仅展示同一大版本发布的符文组合';
 $('#combo-version').textContent='投稿将记录当前游戏版本：'+version;
 $('#combo-create').onclick=()=>{$('#combo-form').reset();chosen=new Set();$('#combo-form-error').textContent='';selectRender();picker();$('#combo-dialog').showModal()};
 $('#combo-close').onclick=()=>$('#combo-dialog').close();
 $('#combo-picker-search').oninput=picker;$('#combo-search').oninput=render;
 let submitting=false;
 $('#combo-form').onsubmit=async e=>{
  e.preventDefault();if(submitting)return;$('#combo-form-error').textContent='';
  const button=$('#combo-form').querySelector('button[type="submit"]');
  try{
   if(!chosen.size)throw Error('至少选择一张符文卡。');
   submitting=true;button.disabled=true;
   await api.submit({title:$('#combo-title').value.trim(),description:$('#combo-description').value.trim(),runeIds:[...chosen]});
   $('#combo-dialog').close();$('#combo-search').value='';$('#combo-status').value='';
   await load();$('#combo-message').textContent='推荐已提交，状态为待审核。';
  }catch(err){$('#combo-form-error').textContent=err.message||'提交失败，请稍后重试。';}
  finally{submitting=false;button.disabled=false;}
 };
 $('#combo-status').onchange=render;
 $('#combo-more').onclick=()=>load(false);$('#combo-refresh').onclick=()=>load();
 $('#combo-create').disabled=!api.configured;
 render();load();return {major,visible,validate};
})();
