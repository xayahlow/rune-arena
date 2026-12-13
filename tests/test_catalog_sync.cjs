const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path'),{webcrypto}=require('crypto');
const code=fs.readFileSync(path.join(__dirname,'../supabase/functions/sync-rune-catalog/index.js'),'utf8');
async function main(){
 let handler,calls=[],invalid=false;
 const keypair=await webcrypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
 const jwk=await webcrypto.subtle.exportKey('jwk',keypair.publicKey);Object.assign(jwk,{kid:'test-key',alg:'RS256'});
 const sha='a'.repeat(40),context={Response,AbortSignal,TextEncoder,TextDecoder,atob,crypto:webcrypto,Deno:{serve:fn=>handler=fn,env:{get:name=>name==='SUPABASE_URL'?'https://example.supabase.co':'server-test-secret'}},fetch:async(url,options)=>{
  calls.push({url,options});
  const data=url.endsWith('/jwks')?{keys:[jwk]}:url.endsWith('site-meta.json')?{dataVersion:'8.0'}:url.endsWith('data.json')?[{id:invalid?'bad':1}]:null;
  return {ok:true,json:async()=>data};
 }};
 vm.runInNewContext(code,context);
 const now=Math.floor(Date.now()/1000),claims={iss:'https://token.actions.githubusercontent.com',aud:'rune-arena-catalog-sync',repository:'xayahlow/rune-arena',ref:'refs/heads/main',workflow_ref:'xayahlow/rune-arena/.github/workflows/pages.yml@refs/heads/main',event_name:'push',iat:now,nbf:now-5,exp:now+300};
 async function token(overrides={}){const input=Buffer.from(JSON.stringify({alg:'RS256',kid:'test-key'})).toString('base64url')+'.'+Buffer.from(JSON.stringify({...claims,...overrides})).toString('base64url');const signature=await webcrypto.subtle.sign('RSASSA-PKCS1-v1_5',keypair.privateKey,Buffer.from(input));return input+'.'+Buffer.from(signature).toString('base64url');}
 const request=t=>new Request('https://example/',{method:'POST',headers:{Authorization:'Bearer '+t},body:JSON.stringify({sourceSha:sha,repository:'attacker/repo',version:'9.0'})});
 for(const t of ['sb_publishable_public',await token({repository:'attacker/repo'}),await token({exp:now-1}),await token({event_name:'pull_request'}),await token({workflow_ref:'xayahlow/rune-arena/.github/workflows/other.yml@refs/heads/main'})])assert.equal((await handler(request(t))).status,401);
 const valid=await token();const forged=valid.split('.');forged[1]=Buffer.from(JSON.stringify({...claims,exp:now+301})).toString('base64url');assert.equal((await handler(request(forged.join('.')))).status,401);
 let result=await handler(request(valid));assert.equal(result.status,200);assert.equal((await result.json()).version,'8.0');
 const write=calls.find(c=>c.url.endsWith('/rpc/sync_rune_catalog'));assert.equal(JSON.parse(write.options.body).p_version,'8.0');assert(calls.every(c=>!c.url.includes('attacker')));assert(calls.some(c=>c.url.includes('/'+sha+'/data.json')));
 invalid=true;calls=[];result=await handler(request(valid));assert.equal(result.status,502);assert(!calls.some(c=>c.url.includes('/rpc/')));
 console.log('PASS: OIDC signature, repository/workflow/event/expiry restrictions, forged token rejection, fixed source and server-only credential.');
}
main().catch(e=>{console.error(e);process.exitCode=1});
