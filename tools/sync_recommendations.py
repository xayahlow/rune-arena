"""Use a short-lived GitHub OIDC token. No Supabase management key in CI."""
import os,json,urllib.request,urllib.parse,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ENDPOINT='https://kbmmcuvycfotmfznhghj.supabase.co/functions/v1/sync-rune-catalog'
AUDIENCE='rune-arena-catalog-sync'
def main():
 request_url=os.getenv('ACTIONS_ID_TOKEN_REQUEST_URL','');request_token=os.getenv('ACTIONS_ID_TOKEN_REQUEST_TOKEN','')
 if not request_url or not request_token:raise RuntimeError('Run catalog sync in the authorized GitHub Actions workflow.')
 url=request_url+('&' if '?' in request_url else '?')+urllib.parse.urlencode({'audience':AUDIENCE})
 req=urllib.request.Request(url,headers={'Authorization':'Bearer '+request_token})
 try:
  with urllib.request.urlopen(req,timeout=30) as response:token=json.load(response)['value']
  sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
  req=urllib.request.Request(ENDPOINT,data=json.dumps({'sourceSha':sha}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
  with urllib.request.urlopen(req,timeout=45) as response:result=json.load(response)
 except Exception:raise RuntimeError('Authenticated catalog sync failed; deployment stopped.') from None
 version=json.loads((ROOT/'site-meta.json').read_text(encoding='utf8'))['dataVersion']
 if result.get('version')!=version or result.get('sourceSha')!=sha:raise RuntimeError('Server catalog differs from the site; deployment stopped.')
 print('Synchronized server version '+version)
if __name__=='__main__':main()
