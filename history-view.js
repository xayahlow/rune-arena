'use strict';
window.RuneHistory=(()=>{
 const meta=window.SITE_META||{dataVersion:'7.3g'};
 const all=window.RUNE_UPDATES||[];
 const byId=new Map(window.RUNES.map(r=>[r.id,r]));
 const $=s=>document.querySelector(s);
 function element(tag,cls,text){const node=document.createElement(tag);if(cls)node.className=cls;if(text!==undefined)node.textContent=text;return node}
 function active(version=meta.dataVersion){const major=Number(String(version).split('.')[0]);return all.filter(r=>Number(r.major)===major)}
 function sourceLink(record){const a=element('a','','国服公告 ↗');a.href=record.sourceUrl;a.target='_blank';a.rel='noopener';return a}
 function recordNode(record,compact=false){
  const node=element('article','history-record');
  const header=element('div','history-record-head');
  header.append(element('span','history-category',record.category),element('strong','',record.label));
  if(compact)header.append(element('span','history-version',record.version));
  node.append(header);
  const ul=element('ul');
  for(const line of record.lines){const li=element('li');const match=line.match(/^(.*?)(?:>{2,}|→|⇒)(.*)$/);
   if(match){li.append(element('span','change-before',match[1].trim()),element('span','change-arrow',' → '),element('span','change-after',match[2].trim()))}
   else li.textContent=line;
   ul.append(li);
  }
  node.append(ul);
  const foot=element('div','history-record-foot');
  foot.append(element('span','',record.effectiveDate||record.publishedAt.slice(0,10)),sourceLink(record));
  for(const id of record.cardIds||[]){const r=byId.get(id);if(!r)continue;const b=element('button','history-card-link',r.name);b.type='button';b.onclick=()=>{$('#updates-dialog').close();openRune(r)};foot.append(b)}
  node.append(foot);return node;
 }
 function renderCard(rune){
  const target=$('#card-history-list');target.replaceChildren();
  const records=active().filter(r=>(r.cardIds||[]).includes(rune.id));
  $('#card-history-heading').textContent='符文卡更新记录 · '+meta.dataVersion.split('.')[0]+'.x';
  if(!records.length)target.append(element('p','history-empty','当前大版本暂无这张符文卡的公告记录。'));
  else for(const record of records)target.append(recordNode(record,true));
 }
 function renderList(){
  const term=$('#history-search').value.trim().toLowerCase(),version=$('#history-version').value;
  const records=active().filter(r=>(!version||r.version===version)&&(!term||(r.label+' '+r.cardNames.join(' ')+' '+r.lines.join(' ')).toLowerCase().includes(term)));
  const list=$('#history-list');list.replaceChildren();
  const groups=new Map();
  for(const r of records){if(!groups.has(r.articleId))groups.set(r.articleId,[]);groups.get(r.articleId).push(r)}
  $('#history-count').textContent=groups.size+' 篇公告 · '+records.length+' 条符文卡记录';
  if(!records.length)list.append(element('p','history-empty','没有符合条件的当前大版本记录。'));
  let i=0;
  for(const rows of groups.values()){
   const r=rows[0],group=element('details','history-group');group.open=i++===0||!!term;
   const summary=element('summary');summary.append(element('strong','',r.version),element('span','',r.effectiveDate+' · '+rows.length+' 条'));group.append(summary);
   for(const row of rows)group.append(recordNode(row));list.append(group);
  }
 }
 function init(){
  const major=meta.dataVersion.split('.')[0];$('#history-scope').textContent='仅展示 '+major+'.0 起的 '+major+'.x 符文卡记录；不包含英雄和装备平衡。';
  const versions=[...new Set(active().map(r=>r.version))];
  $('#history-version').append(element('option','','全部版本'));
  $('#history-version').children[0].value='';
  for(const v of versions){const o=element('option','',v);o.value=v;$('#history-version').append(o)}
  $('#history-search').oninput=renderList;$('#history-version').onchange=renderList;
  $('#updates-open').onclick=()=>{renderList();$('#updates-dialog').showModal()};
  $('#updates-close').onclick=()=>$('#updates-dialog').close();
  $('#updates-dialog').onclick=e=>{if(e.target===$('#updates-dialog')){const b=e.target.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)e.target.close()}};
  const status=$('#update-status');
  status.textContent=meta.checkedAt?'已核对国服 '+meta.latestCheckedVersion+' · '+meta.checkedAt.slice(0,10)+(meta.latestRuneChangeCount===0?' · 本次无符文卡改动':''):'运行“更新游戏公告.cmd”检查最新正式服公告';
  if(meta.pendingCount)status.textContent+=' · '+meta.pendingCount+' 项待核对';
 }
 return {active,renderCard,renderList,init};
})();
RuneHistory.init();
