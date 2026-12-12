# Build offline JavaScript data from the editable JSON files. Does not run OCR.
import json,re,datetime as dt
from pathlib import Path
root=Path(__file__).resolve().parent
data=json.loads((root/'data.json').read_text(encoding='utf-8-sig'))
glossary=json.loads((root/'glossary.json').read_text(encoding='utf-8-sig'))
palette=json.loads((root/'text-colors.json').read_text(encoding='utf8'))
keywords={'攻击力':'orange','法术强度':'purple','护甲':'gold','魔法抗性':'cyan','魔抗':'cyan','魔法伤害':'cyan','物理伤害':'orange','生命值':'green','治疗':'green','护盾':'green','暴击率':'red','暴击伤害':'red','暴击':'red','法力值':'blue','全能吸血':'pink','生命偷取':'pink'}
pattern=re.compile('|'.join(map(re.escape,sorted(keywords,key=len,reverse=True))))
assert len({r['id'] for r in data})==len(data),'Duplicate rune IDs'
assert len({t['id'] for t in glossary})==len(glossary),'Duplicate term IDs'
for r in data:
 if ''.join(p['text'] for p in r.get('runs',[]))!=r['text']:
  runs=[];cursor=0
  for m in pattern.finditer(r['text']):
   if m.start()>cursor:runs.append({'text':r['text'][cursor:m.start()],'color':'plain'})
   runs.append({'text':m.group(),'color':palette[keywords[m.group()]]});cursor=m.end()
  if cursor<len(r['text']):runs.append({'text':r['text'][cursor:],'color':'plain'})
  r['runs']=runs
 r['terms']=[t['term'] for t in glossary if t['term'] in r['text']]
for t in glossary:t['cards']=[r['id'] for r in data if t['term'] in r['terms']]
(root/'data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
(root/'glossary.json').write_text(json.dumps(glossary,ensure_ascii=False,indent=2),encoding='utf8')
for name,var,items in [('data.js','RUNES',data),('glossary.js','GLOSSARY',glossary)]:
 (root/name).write_text('window.'+var+'='+json.dumps(items,ensure_ascii=False)+';',encoding='utf8')
print(f'Built {len(data)} runes and {len(glossary)} glossary terms.')

# Publish only the active major version. Keep older history in the JSON archive.
meta_path=root/'site-meta.json'
meta=json.loads(meta_path.read_text(encoding='utf8')) if meta_path.exists() else {'dataVersion':'7.3g','baselineVersion':'7.3g'}
major=int(meta['dataVersion'].split('.')[0])
history_path=root/'update-history.json'
history=json.loads(history_path.read_text(encoding='utf8')) if history_path.exists() else []
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
visible=[r for r in history if r.get('major')==major and r.get('effectiveDate','')<=today]
(root/'site-meta.js').write_text('window.SITE_META='+json.dumps(meta,ensure_ascii=False)+';',encoding='utf8')
(root/'updates.js').write_text('window.RUNE_UPDATES='+json.dumps(visible,ensure_ascii=False)+';',encoding='utf8')
page=(root/'index.html').read_text(encoding='utf8')
page=re.sub(r'<span class="version">[^<]+</span>','<span class="version">'+meta['dataVersion']+'</span>',page)
page=re.sub(r'<title>[^<]+</title>','<title>符文大乱斗 · 符文卡图鉴 '+meta['dataVersion']+'</title>',page)
active_count=sum(r.get('active',True) for r in data)
page=re.sub(r'<strong>\d+</strong><span>张符文卡</span>','<strong>'+str(active_count)+'</strong><span>张符文卡</span>',page)
(root/'index.html').write_text(page,encoding='utf8')
print(f'Published {len(visible)} update records for major {major}.')
