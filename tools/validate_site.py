"""Validate portable repository files before publication. Standard library only."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,re
ROOT=Path(__file__).resolve().parents[1]
class References(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  for key in ('href','src'):
   if a.get(key):self.refs.append(a[key])
def validate(root=ROOT):
 data=json.loads((root/'data.json').read_text(encoding='utf8'))
 glossary=json.loads((root/'glossary.json').read_text(encoding='utf8'))
 meta=json.loads((root/'site-meta.json').read_text(encoding='utf8'))
 assert data and len({r['id'] for r in data})==len(data),'Duplicate rune IDs'
 assert len({t['id'] for t in glossary})==len(glossary),'Duplicate term IDs'
 def local(ref):
  parsed=urlsplit(ref)
  if parsed.scheme or parsed.netloc:return
  if not parsed.path:return
  path=root/unquote(parsed.path)
  assert path.resolve().is_relative_to(root.resolve()),'Path escapes root: '+ref
  assert path.is_file(),'Missing reference: '+ref
 for r in data:
  for key in ('icon','source','effect'):
   if r.get(key):local(r[key])
  assert ''.join(p['text'] for p in r.get('runs',[]))==r['text'],'Color runs mismatch: '+r['name']
  assert all(p['color']=='plain' or re.fullmatch('#[0-9a-fA-F]{6}',p['color']) for p in r['runs'])
 page=(root/'index.html').read_text(encoding='utf8');parser=References();parser.feed(page)
 for ref in parser.refs:local(ref)
 assert '<span class="version">'+meta['dataVersion']+'</span>' in page,'Version mismatch'
 records=json.loads((root/'updates.js').read_text(encoding='utf8').split('=',1)[1].rstrip(';'))
 assert all(r['major']==int(meta['dataVersion'].split('.')[0]) for r in records),'Mixed-major history'
 for file in ['data.js','glossary.js','site-meta.js','updates.js']:
  assert not re.search(r'[CE]:\\\\Users\\\\',(root/file).read_text(encoding='utf8')),'Local user path leaked'
 for file in ['更新游戏公告.cmd','更新词条.cmd','重建网页数据.cmd']:
  blob=(root/file).read_bytes();assert b'\n' not in blob.replace(b'\r\n',b''),'Batch needs CRLF'
 print(f'PASS: {len(data)} runes, {len(glossary)} terms, {len(records)} records; all references valid.')
if __name__=='__main__':validate()
