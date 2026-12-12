'use strict';
window.RuneText=(()=>{
 function render(target,rune,{interactive=false,onTerm=()=>{}}={}){
  target.replaceChildren();
  const runs=rune.runs?.map(r=>({...r}))||[{text:rune.text,color:'plain'}];
  const valid=runs.map(r=>r.text).join('')===rune.text;
  const parts=valid?runs:[{text:rune.text,color:'plain'}];
  let pos=0;const pieces=parts.map(r=>{const p={...r,start:pos,end:pos+r.text.length};pos=p.end;return p});
  function append(parent,start,end){
   for(const p of pieces){const a=Math.max(start,p.start),b=Math.min(end,p.end);if(a>=b)continue;
    const span=document.createElement('span');span.textContent=rune.text.slice(a,b);
    if(/^#[0-9a-f]{6}$/i.test(p.color))span.style.color=p.color;
    parent.append(span);
   }
  }
  if(!interactive){append(target,0,rune.text.length);return}
  const names=(window.GLOSSARY||[]).map(t=>t.term).sort((a,b)=>b.length-a.length);
  let cursor=0;
  while(cursor<rune.text.length){
   let at=rune.text.length,found=null;
   for(const name of names){const n=rune.text.indexOf(name,cursor);if(n>=0&&n<at){at=n;found=name}}
   append(target,cursor,at);if(!found)break;
   const item=window.GLOSSARY.find(t=>t.term===found),button=document.createElement('button');
   button.type='button';button.className='term-word';button.setAttribute('aria-label','查看词条：'+found);
   append(button,at,at+found.length);button.onclick=e=>{e.stopPropagation();onTerm(item)};
   target.append(button);cursor=at+found.length;
  }
 }
 return {render};
})();
