const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path');
const root=path.resolve(__dirname,'..');
async function main(){
 const requests=[],ctx={window:{SITE_META:{dataVersion:'7.3h'},RECOMMENDATION_CONFIG:{url:'https://test-project.supabase.co',publishableKey:'sb_publishable_test'}},AbortController,setTimeout,clearTimeout,fetch:async(url,options)=>{requests.push({url,options});return {ok:true,json:async()=>options.method==='POST'?'created-id':[{id:'a',title:'组合',description:'出装',rune_ids:[1],game_version:'7.3h',created_at:'2026-12-12',status:'pending'}]};}};
 vm.runInNewContext(fs.readFileSync(path.join(root,'recommendation-api.js'),'utf8'),ctx);
 const api=ctx.window.RecommendationAPI;assert(api.configured);
 const rows=await api.list();assert.equal(rows[0].runeIds[0],1);assert.equal(rows[0].status,'pending');assert(requests[0].url.includes('game_major=eq.7'));
 await api.submit({title:'测试',description:'说明',runeIds:[1],status:'approved',version:'8.0'});
 const body=JSON.parse(requests[1].options.body);assert.equal(body.p_expected_version,'7.3h');assert(!('status' in body));assert(!requests[1].options.headers.Authorization);
 ctx.fetch=async()=>({ok:false,status:409});await assert.rejects(api.submit({title:'a',description:'b',runeIds:[1]}),/刷新/);
 ctx.window.RECOMMENDATION_CONFIG={};vm.runInNewContext(fs.readFileSync(path.join(root,'recommendation-api.js'),'utf8'),ctx);assert(!ctx.window.RecommendationAPI.configured);await assert.rejects(ctx.window.RecommendationAPI.list(),/配置/);
 const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),js=fs.readFileSync(path.join(root,'recommendations.js'),'utf8');
 assert(!html.includes('combo-moderator'));assert(!js.includes('localStorage'));assert(!js.includes('reviewButton'));assert(html.includes('href="#recommendations"'));assert(html.includes('site-disclaimer'));
 // Exercise the actual form and rendering, including version/status isolation.
 class E{constructor(tag='div'){this.tag=tag;this.children=[];this.value='';this.textContent='';this.attrs={};}append(...v){this.children.push(...v)}replaceChildren(...v){this.children=v}setAttribute(k,v){this.attrs[k]=v}showModal(){this.open=true}close(){this.open=false}reset(){}querySelector(){return submitButton;}}
 const nodes=new Map(),submitButton=new E('button'),get=s=>{if(!nodes.has(s))nodes.set(s,new E());return nodes.get(s)};
 let records=[{id:'pending',title:'待审核组合',description:'<img onerror=alert(1)>',runeIds:[1],version:'7.3h',createdAt:'2026-12-12',status:'pending'},{id:'old',title:'旧版本',description:'old',runeIds:[1],version:'6.0',createdAt:'2026-12-12',status:'approved'},{id:'rejected',title:'已移除',description:'removed',runeIds:[1],version:'7.3h',createdAt:'2026-12-12',status:'rejected'}];
 const ui={SITE_META:{dataVersion:'7.3h'},RUNES:[{id:1,name:'符文',text:'效果',icon:'assets/1.webp'}],RecommendationAPI:{configured:true,list:async()=>records,submit:async entry=>{assert.equal(entry.title,'新组合');records=[{...records[0],id:'new',title:entry.title,description:entry.description}];}},document:{querySelector:get,createElement:tag=>new E(tag)},openRune(){}};ui.window=ui;
 vm.runInNewContext(js,ui);await new Promise(resolve=>setImmediate(resolve));
 assert.equal(get('#combo-list').children.length,1);assert.equal(get('#combo-list').children[0].children[3].textContent,'<img onerror=alert(1)>');
 get('#combo-create').onclick();assert(get('#combo-dialog').open);
 await get('#combo-form').onsubmit({preventDefault(){}});assert(get('#combo-form-error').textContent.includes('至少'));
 get('#combo-picker').children[0].onclick();get('#combo-title').value='新组合';get('#combo-description').value='适配英雄与出装';
 await get('#combo-form').onsubmit({preventDefault(){}});assert(!get('#combo-dialog').open);assert(!submitButton.disabled);assert.equal(get('#combo-list').children[0].children[0].textContent,'新组合');
 console.log('PASS: shared API, server version, no approval payload/login/localStorage, errors and missing configuration.');
}
main().catch(e=>{console.error(e);process.exitCode=1});
