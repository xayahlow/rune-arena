
'use strict';
const $=s=>document.querySelector(s),runes=window.RUNES;
let query='',tag='全部',onlyFavorites=false,selected=null,favorites=new Set();
try{favorites=new Set(JSON.parse(localStorage.getItem('rune-favorites')||'[]'))}catch{}
const tags=['全部',...new Set(runes.flatMap(r=>r.tags))];
function el(type,cls,text){const e=document.createElement(type);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function persist(){try{localStorage.setItem('rune-favorites',JSON.stringify([...favorites]))}catch{}}
function toggle(id){favorites.has(id)?favorites.delete(id):favorites.add(id);persist();render();if(selected)$('#save').textContent=favorites.has(selected.id)?'★ 已收藏':'☆ 收藏符文'}
tags.forEach(t=>{const b=el('button',t==='全部'?'active':'',t);b.type='button';b.setAttribute('aria-pressed',t==='全部');b.onclick=()=>{tag=t;render()};$('#filters').append(b)});
function openRune(r){selected=r;$('#detailName').textContent=r.name;$('#term-panel').hidden=true;RuneText.render($('#effect'),r,{interactive:true,onTerm:item=>{$('#term-name').textContent=item.term;$('#term-definition').textContent=item.definition||'词条解释待补充。';$('#term-notes').textContent=item.notes||'';$('#term-notes').hidden=!item.notes;$('#term-panel').hidden=false}});$('#source').href=r.source;$('#save').textContent=favorites.has(r.id)?'★ 已收藏':'☆ 收藏符文';renderOfficialFields(r);if(window.RuneHistory)RuneHistory.renderCard(r);$('#detail').showModal()}
function render(){
 let list=runes.filter(r=>r.active!==false&&(tag==='全部'||r.tags.includes(tag))&&(!onlyFavorites||favorites.has(r.id))&&query.split(/\s+/).every(q=>(r.name+r.text+r.tags.join('')+(r.officialFields||[]).map(f=>f.field+f.value).join('')).toLowerCase().includes(q.toLowerCase())));
 if($('#sort').value==='name')list.sort((a,b)=>a.name.localeCompare(b.name,'zh-CN'));
 $('#grid').replaceChildren();
 for(const r of list){
  const card=el('article','card');card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label','查看'+r.name);card.onclick=()=>openRune(r);card.onkeydown=e=>{if(e.target===card&&['Enter',' '].includes(e.key)){e.preventDefault();openRune(r)}};
  const head=el('div','card-head'),img=el('img');img.src=r.icon;img.alt='';img.loading='lazy';head.append(img);const names=el('div');names.append(el('h3','',r.name),el('span','number','RUNE / '+String(r.id).padStart(3,'0')));head.append(names);
  const fav=el('button','fav'+(favorites.has(r.id)?' on':''),favorites.has(r.id)?'★':'☆');fav.type='button';fav.setAttribute('aria-label',(favorites.has(r.id)?'取消收藏':'收藏')+r.name);fav.setAttribute('aria-pressed',favorites.has(r.id));fav.onclick=e=>{e.stopPropagation();toggle(r.id)};
  const pills=el('div','tags');r.tags.slice(0,3).forEach(t=>pills.append(el('span','tag',t)));
  const excerpt=el('p','excerpt');const fields=r.officialFields||[];if(fields.length){const lead=fields.map(f=>f.field+'：'+f.value).join('；');RuneText.render(excerpt,{text:lead+'。'+r.text,runs:[{text:lead+'。',color:'#b9dcb8'},...r.runs]})}else RuneText.render(excerpt,r);card.append(head,fav,excerpt,pills);$('#grid').append(card);
 }
 $('#count').textContent='显示 '+list.length+' / '+runes.length+' 张符文卡'+(query?' · “'+query+'”':'');
 $('#empty').hidden=list.length>0;
 [...$('#filters').children].forEach(b=>{b.classList.toggle('active',b.textContent===tag);b.setAttribute('aria-pressed',b.textContent===tag)});
 $('#favorites').setAttribute('aria-pressed',onlyFavorites);$('#favorites').textContent=(onlyFavorites?'★':'☆')+' 我的收藏 ('+favorites.size+')';
}
$('#search').oninput=e=>{query=e.target.value.trim();render()};
$('#clear').onclick=()=>{$('#search').value='';query='';render();$('#search').focus()};
$('#sort').onchange=render;
$('#favorites').onclick=()=>{onlyFavorites=!onlyFavorites;render()};
$('#reset').onclick=()=>{query='';tag='全部';onlyFavorites=false;$('#search').value='';$('#sort').value='original';render()};
$('#save').onclick=()=>toggle(selected.id);
$('#close').onclick=()=>$('#detail').close();
$('#detail').onclick=e=>{if(e.target===$('#detail')){const b=e.target.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)e.target.close()}};
render();

function renderOfficialFields(r){
 const target=$('#official-fields');target.replaceChildren();const fields=r.officialFields||[];
 target.hidden=!fields.length;$('#base-description').open=!fields.length;$('#base-description-label').hidden=!fields.length;
 if(!fields.length)return;
 target.append(el('h3','','最新公告规则'));
 target.append(el('p','note','以下字段优先于基础说明；其余效果保持基础说明。'));
 for(const field of fields){const row=el('div','official-rule');row.append(el('strong','',field.field+' · '+field.version));row.append(el('p','',field.value));target.append(row)}
}
