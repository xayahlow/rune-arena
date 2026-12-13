// GitHub JWTs are verified here, since Supabase's gateway only knows its own issuer.
const REPO='xayahlow/rune-arena';
const ISSUER='https://token.actions.githubusercontent.com';
const AUDIENCE='rune-arena-catalog-sync';
const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
const decode=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(s.length/4)*4,'=')),c=>c.charCodeAt(0));
let cachedKeys=null,cachedAt=0;
async function authorize(req){
 try{
  const token=req.headers.get('Authorization')?.match(/^Bearer ([A-Za-z0-9_.-]+)$/)?.[1];
  if(!token||token.length>20000)return false;
  const parts=token.split('.');if(parts.length!==3)return false;
  const header=JSON.parse(new TextDecoder().decode(decode(parts[0]))),claims=JSON.parse(new TextDecoder().decode(decode(parts[1])));
  const now=Date.now()/1000;
  if(header.alg!=='RS256'||typeof header.kid!=='string'||claims.iss!==ISSUER||claims.aud!==AUDIENCE
   ||!Number.isFinite(claims.exp)||claims.exp<=now||!Number.isFinite(claims.nbf)||claims.nbf>now+30
   ||!Number.isFinite(claims.iat)||claims.iat>now+30||claims.exp-claims.iat>600
   ||claims.repository!==REPO||claims.ref!=='refs/heads/main'
   ||claims.workflow_ref!==REPO+'/.github/workflows/pages.yml@refs/heads/main'
   ||!['push','workflow_dispatch','schedule'].includes(claims.event_name))return false;
  if(!cachedKeys||Date.now()-cachedAt>300000){cachedKeys=await readJson(ISSUER+'/.well-known/jwks');cachedAt=Date.now();}
  const jwk=cachedKeys.keys.find(k=>k.kid===header.kid&&k.kty==='RSA'&&k.alg==='RS256');if(!jwk)return false;
  const key=await crypto.subtle.importKey('jwk',jwk,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify']);
  return await crypto.subtle.verify('RSASSA-PKCS1-v1_5',key,decode(parts[2]),new TextEncoder().encode(parts[0]+'.'+parts[1]));
 }catch{return false;}
}
async function readJson(url){
 const response=await fetch(url,{headers:{'User-Agent':'rune-arena-catalog-sync','Accept':'application/json'},signal:AbortSignal.timeout(15000)});
 if(!response.ok)throw Error('Trusted source unavailable');
 return response.json();
}
Deno.serve(async req=>{
 if(req.method!=='POST')return json({error:'Method not allowed'},405);
 if(!await authorize(req))return json({error:'Unauthorized'},401);
 try{
  const {sourceSha:sha}=await req.json();
  if(!/^[0-9a-f]{40}$/.test(sha||''))throw Error('Invalid source revision');
  const base='https://raw.githubusercontent.com/'+REPO+'/'+sha+'/';
  const [meta,runes]=await Promise.all([readJson(base+'site-meta.json'),readJson(base+'data.json')]);
  if(!/^\d+\.\d+(?:[a-z]\d*)?$/.test(meta.dataVersion)||!Array.isArray(runes)||!runes.length)throw Error('Invalid catalog');
  const ids=runes.filter(r=>r.active!==false).map(r=>r.id);
  if(!ids.length||ids.some(id=>!Number.isSafeInteger(id)||id<1)||new Set(ids).size!==ids.length)throw Error('Invalid rune IDs');
  const secret=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY'),url=Deno.env.get('SUPABASE_URL');
  if(!secret||!url)throw Error('Missing server configuration');
  const response=await fetch(url+'/rest/v1/rpc/sync_rune_catalog',{method:'POST',headers:{apikey:secret,Authorization:'Bearer '+secret,'Content-Type':'application/json'},body:JSON.stringify({p_version:meta.dataVersion,p_rune_ids:ids}),signal:AbortSignal.timeout(15000)});
  if(!response.ok)throw Error('Catalog synchronization failed');
  return json({version:meta.dataVersion,runeCount:ids.length,sourceSha:sha});
 }catch{return json({error:'Could not synchronize the trusted catalog; existing data retained.'},502);}
});
