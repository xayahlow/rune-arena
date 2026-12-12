"""Sync server-owned version and allowed rune IDs. Secret is an Actions secret only."""
import os,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 url=os.getenv('SUPABASE_URL','').rstrip('/');key=os.getenv('SUPABASE_SERVICE_ROLE_KEY','')
 if not url and not key:
  print('Recommendation backend not configured; skipped version sync.');return
 if not url or not key:raise RuntimeError('Both Supabase URL and server secret are required.')
 if not url.startswith('https://') or not url.endswith('.supabase.co'):raise RuntimeError('Invalid Supabase project URL')
 meta=json.loads((ROOT/'site-meta.json').read_text(encoding='utf8'))
 runes=json.loads((ROOT/'data.json').read_text(encoding='utf8'))
 payload={'p_version':meta['dataVersion'],'p_rune_ids':[r['id'] for r in runes if r.get('active',True)]}
 req=urllib.request.Request(url+'/rest/v1/rpc/sync_rune_catalog',data=json.dumps(payload).encode(),headers={'apikey':key,'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
 try:
  with urllib.request.urlopen(req,timeout=30) as response:response.read()
 except Exception:raise RuntimeError('Recommendation catalog sync failed; deployment stopped.') from None
 print('Synchronized server version '+meta['dataVersion'])
if __name__=='__main__':main()
