'use strict';
window.RecommendationAPI=(()=>{
 const c=window.RECOMMENDATION_CONFIG||{},url=String(c.url||'').replace(/\/$/,''),key=String(c.publishableKey||'');
 const configured=/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url)&&!!key;
 const version=window.SITE_META.dataVersion;
 async function request(path,body){
  if(!configured)throw Error('共享推荐正在配置中，暂时无法投稿。');
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),15000);
  try{
   const response=await fetch(url+'/rest/v1/'+path,{method:body?'POST':'GET',headers:{apikey:key,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,signal:controller.signal,cache:'no-store'});
   if(!response.ok){
    if(response.status===409)throw Error('投稿版本已更新，请刷新网页后重试。');
    if(response.status===400)throw Error('投稿内容无效，请检查标题、描述和符文卡。');
    throw Error('推荐服务暂时不可用，请稍后重试。');
   }
   return await response.json();
  }catch(err){if(err.name==='AbortError')throw Error('连接超时，请稍后重试。');throw err;}
  finally{clearTimeout(timeout);}
 }
 function map(r){return {id:r.id,title:r.title,description:r.description,runeIds:r.rune_ids,version:r.game_version,createdAt:r.created_at,status:r.status};}
 return {configured,
  async list(offset=0){
   const major=Number(version.split('.')[0]);
   const rows=await request('rune_recommendations?select=id,title,description,rune_ids,game_version,created_at,status&game_major=eq.'+major+'&order=created_at.desc,id.desc&limit=50&offset='+offset);
   return rows.map(map);
  },
  async submit(entry){return request('rpc/submit_rune_recommendation',{p_title:entry.title,p_description:entry.description,p_rune_ids:entry.runeIds,p_expected_version:version});}
 };
})();
