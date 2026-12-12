"""Official CN Wild Rift rune-card updater. Standard library only; no downloaded code executes."""
from __future__ import annotations
import argparse,copy,datetime as dt,hashlib,html,json,re,sys,time,urllib.parse,urllib.request,subprocess,shutil
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'maintenance/official-cache'
CN=dt.timezone(dt.timedelta(hours=8))
VERSION_RE=re.compile(r'(?<![\d.])(\d+\.\d+(?:\.\d+)?(?:[a-z]\d*)?)(?![\da-z.])',re.I)
def version_key(v):
 m=re.fullmatch(r'(\d+)\.(\d+)(?:\.(\d+))?([a-z]?)(\d*)',v.lower())
 if not m:raise ValueError('无效版本号：'+str(v))
 return (int(m[1]),int(m[2]),int(m[3] or 0),ord(m[4])-96 if m[4] else 0,int(m[5] or 0))
def title_allowed(title):
 return bool('公告' in title and re.search(r'版本更新|平衡性?调整',title) and not re.search(r'体验服|测试服|先遣服|PBE|国际服|更新时间调整',title,re.I))
def load(name,default=None):
 p=ROOT/name
 return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else copy.deepcopy(default)
def write(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(path)
class Node:
 def __init__(self,tag='',attrs=()):self.tag=tag;self.attrs=dict(attrs);self.children=[]
 def text(self):return ''.join(c.text() if isinstance(c,Node) else c for c in self.children)
 def walk(self):
  yield self
  for c in self.children:
   if isinstance(c,Node):yield from c.walk()
class Tree(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.root=Node('root');self.stack=[self.root]
 def handle_starttag(self,tag,attrs):
  n=Node(tag,attrs);self.stack[-1].children.append(n)
  if tag not in {'img','br','hr','input','meta','link','source','wbr'}:self.stack.append(n)
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,0,-1):
   if self.stack[i].tag==tag:self.stack=self.stack[:i];break
 def handle_data(self,data):self.stack[-1].children.append(data)
def blocks(content):
 parser=Tree();parser.feed(content);out=[];blocktags={'div','p','blockquote','li','h1','h2','h3','h4','h5','h6','td','th'}
 for n in parser.root.walk():
  if n.tag not in blocktags or any(c.tag in blocktags for c in n.walk() if c is not n):continue
  text=re.sub(r'\s+',' ',n.text()).strip()
  if not text:continue
  strong=''.join(c.text() for c in n.walk() if c.tag in {'strong','b'})
  heading=bool(re.fullmatch('h[1-6]',n.tag)) or (strong.strip()==text and len(text)<80)
  out.append({'text':text,'tag':n.tag,'heading':heading,'level':int(n.tag[1]) if re.fullmatch('h[1-6]',n.tag) else 0})
 return out
def normalize(s):
 return re.sub(r'[\s·•・，,。:：;；“”"【】\[\]（）()]','',s).replace('原铸心之钢','原铸心之钢')
def extract(article,runes):
 bs=blocks(article.get('sContent',''));names={normalize(r['name']):r for r in runes}
 found_mode=False;in_mode=False;section='';category='';current=None;records=[];unknown=[]
 def flush():
  nonlocal current
  if current and current['lines']:records.append(current)
  current=None
 for bi,b in enumerate(bs):
  text=b['text'];norm=normalize(text)
  is_mode=(norm=='符文大乱斗' or (norm.startswith('游戏模式调整') and norm.endswith('符文大乱斗')))
  if is_mode:
   flush();found_mode=True;in_mode=True;section='';category='';continue
  if not in_mode:continue
  if (b['heading'] and (text in {'系统','系统调整','双人竞技场','极地大乱斗','极地试炼','狂野激斗','超能进化','峡谷','系统优化','新皮肤','皮肤表现优化'} or (b['level'] in [1,2] and '符文' not in text))) or '以上就是本次更新' in text or '英雄联盟手游运营团队' in text:
   flush();in_mode=False;section='';category='';continue
  card_section=bool(len(text)<36 and not re.search(r'[。！：:，？?；]|>>>|\d',text) and re.search(r'符文卡|符文新增|新增符文|强化符文改动|符文返场|卡池调整|返场与下架|音浪赛季主题氛围',text) and norm not in names)
  if card_section:
   flush();section=text;category='新增' if re.search('新增|上架|主题',text) else '轮换' if re.search('返场|下架',text) else '调整'
   current={'label':section,'category':category,'section':section,'lines':[],'cardIds':[]}
   continue
  # Equipment, hero and easter-egg sections are never interpreted as rune-card updates.
  if len(text)<36 and (b['heading'] or re.fullmatch(r'.*(?:调整|改动|优化|修复|返场|上架)',text)) and re.search('装备|英雄|彩蛋|战场|体型功能|新增发现机制|召唤师|问题修复|Bug修复|体验优化',text):
   flush();section=text;category='修复' if re.search('问题修复|Bug修复',text) else '优化' if '体验优化' in text else '';continue
  if category in {'修复','优化'}:
   named=names.get(norm)
   if named:
    flush();current={'label':named['name'],'category':category,'section':section,'lines':[],'cardIds':[named['id']]};continue
   if current is None or current['label']==section:
    associated=[r['id'] for key,r in names.items() if len(key)>2 and r['name'] in text]
    if not associated and not re.search('符文卡|系列|卡牌',text):continue
    if current:flush()
    current={'label':section,'category':category,'section':section,'lines':[],'cardIds':associated}
   current['lines'].append(text.lstrip('•· '));continue
  if not category and not section and re.search('全新强化符文|新增.*符文|符文.*登场',text):
   category='新增';section='符文卡新增';current={'label':section,'category':category,'section':section,'lines':[text],'cardIds':[]};continue
  if category=='新增' and text.startswith(('•','·')):
   if current is None:current={'label':section,'category':category,'section':section,'lines':[],'cardIds':[]}
   current['lines'].append(text.lstrip('•· '));continue
  if not category and not section and norm in names:
   category='调整';section='符文卡调整'
  if not category:continue
  named=names.get(norm)
  short_label=(len(text)<32 and not re.search(r'[：:。；;]|>>>|→',text) and not text.startswith(('•','·')) and b['tag'] in {'div','h4','h5','h6','p'} and (b['heading'] or b['tag']=='div' or (len(text)<22 and not re.search(r'[0-9]|提供|获得|减少|增加|新增|调整|删除|修复|降低|现在|每|触发|持续|并且|上架|下架|返场|优化',text))))
  if named or short_label:
   flush();current={'label':named['name'] if named else text,'category':category,'section':section,'lines':[],'cardIds':[named['id']] if named else []}
   if named and category=='新增':current['lines']=['上架：'+named['name']]
   continue
  if current is None:current={'label':section,'category':category,'section':section,'lines':[],'cardIds':[]}
  current['lines'].append(text.lstrip('•· '))
 flush()
 for rec in records:
  if not rec['cardIds']:
   # Match quoted exact card names in broad announcements; keep unknown series as a group.
   rec['cardIds']=[r['id'] for r in runes if re.search(r'[“「【"]'+re.escape(r['name'])+r'[”」】"]',' '.join(rec['lines'])) or (rec['category']=='新增' and any(normalize(line)==normalize(r['name']) for line in rec['lines']))]
  rec['cardNames']=[r['name'] for r in runes if r['id'] in rec['cardIds']]
 # Include bullet-only additions as group records rather than inventing unknown card descriptions.
 return records,found_mode,bs
def request(endpoint,params):
 url='https://apps.game.qq.com/cmc/'+endpoint+'?'+urllib.parse.urlencode(params)
 last=None
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 RuneCatalog/2.0','Referer':'https://lolm.qq.com/v2/news.html?goNews=2'})
   with urllib.request.urlopen(req,timeout=25) as response:result=json.loads(response.read().decode('utf-8-sig'))
   if result.get('status')!=0:raise RuntimeError('官网接口错误：'+str(result.get('msg')))
   return result['data']
  except Exception as exc:
   last=exc
   if attempt<2:time.sleep(attempt+1)
 raise RuntimeError('无法读取国服公告：'+str(last))
def fetch_articles(floor_major,max_pages=100,offline=False):
 CACHE.mkdir(parents=True,exist_ok=True)
 if offline:
  items=json.loads((CACHE/'index.json').read_text(encoding='utf8'))
  docs=[json.loads((CACHE/(str(i['id'])+'.json')).read_text(encoding='utf8')) for i in items]
  return [d for d in docs if title_allowed(d.get('sTitle',''))],{'offline':True,'scanned':len(items),'excluded':0}
 docs=[];seen=set();excluded=0;scanned=0;complete=False
 for page in range(max_pages):
  listing=request('cross',dict(serviceId=166,source='web_pc',filter='tag',tagids='119437,113539',typeids='1,2',start=page*50,limit=50,logic='or'))
  items=listing.get('items',[])
  if not items:complete=True;break
  older=False
  for item in items:
   scanned+=1;title=item.get('sTitle','')
   if not title_allowed(title):excluded+=1;continue
   m=VERSION_RE.search(title)
   if m and version_key(m[1])[0]<floor_major:older=True;continue
   ident=str(item.get('iDocID',''))
   if not re.fullmatch(r'\d+',ident):continue
   if ident in seen:continue
   seen.add(ident);ts=int(time.time());sign=hashlib.md5(('web_pcweb_pc166'+str(ts)).encode()).hexdigest()
   result=request('complexDetail',dict(sign=sign,ibiz=166,source='web_pc',subBiz=0,t=ts,id=ident,detailFlag=1,status=1))
   if not result:raise RuntimeError('公告正文为空：'+ident)
   article=result[0];article['_docId']=ident
   if not title_allowed(article.get('sTitle','')):excluded+=1;continue
   write(CACHE/(ident+'.json'),article);docs.append(article)
  print(f'公告列表第 {page+1} 页，已读取 {len(docs)} 篇正式服版本公告。',flush=True)
  if older or (page+1)*50>=listing.get('total',0):complete=True;break
 if not complete:raise RuntimeError('达到分页上限，尚未完整回溯当前大版本；未更新网页。')
 write(CACHE/'index.json',[{'id':d['_docId'],'title':d['sTitle'],'date':d['sIdxTime']} for d in docs])
 return docs,{'offline':False,'scanned':scanned,'excluded':excluded}
def get_version(article):
 m=VERSION_RE.search(article.get('sTitle',''))
 if not m:m=re.search(r'(\d+\.\d+(?:\.\d+)?(?:[a-z]\d*)?)版本',html.unescape(re.sub('<[^>]+>','',article.get('sContent',''))),re.I)
 return m[1].lower() if m else ''
def article_id(article):
 if article.get('_docId'):return str(article['_docId'])
 return str(article.get('iDocID') or '')
def effective_date(article):
 text=' '.join(b['text'] for b in blocks(article.get('sContent',''))[:25])
 m=re.search(r'(?:版本更新日期|版本更新时间|更新日期|更新时间)[：:]\s*(\d{4})年(\d{1,2})月(\d{1,2})日',text)
 return f'{int(m[1]):04}-{int(m[2]):02}-{int(m[3]):02}' if m else article.get('sIdxTime','')[:10]
def history_from_articles(articles,runes):
 history=[];checked=[];warnings=[]
 for article in articles:
  version=get_version(article)
  if not version:continue
  records,mode,bs=extract(article,runes);ident=article_id(article)
  if not ident:raise ValueError('公告缺少文档ID')
  sha=hashlib.sha256(article.get('sContent','').encode()).hexdigest()
  checked.append({'id':ident,'version':version,'title':article['sTitle'],'publishedAt':article['sIdxTime'],'effectiveDate':effective_date(article),'contentHash':sha,'runeChangeCount':len(records),'hasMode':mode})
  for i,record in enumerate(records):
   history.append(dict(record,id=f'{ident}:{i}',articleId=ident,version=version,major=version_key(version)[0],publishedAt=article['sIdxTime'],effectiveDate=effective_date(article),sourceTitle=article['sTitle'],sourceUrl='https://lolm.qq.com/v2/news-page.html?docid='+ident))
  # An explicit mode mention without a recognizable mode heading needs a parser review.
  if len(''.join(b['text'] for b in bs))<120 and '<img' in article.get('sContent',''):warnings.append({'articleId':ident,'version':version,'reason':'公告主要为图片，需核对符文卡改动，未宣称无变化'})
  if '符文大乱斗' in ''.join(b['text'] for b in bs) and '符文卡' in ''.join(b['text'] for b in bs) and not mode:warnings.append({'articleId':ident,'version':version,'reason':'正文提到符文大乱斗，但未识别到独立模式段落'})
 return history,checked,warnings
def normalize_rule(s):
 s=re.sub(r'\s+','',s).replace('治疗和护盾强度','治疗护盾强度')
 s=s.replace('～','~').replace('—','~').replace('％','%')
 return s.rstrip('。.;；')
def apply_record(rune,record):
 """Patch only uniquely matched old phrases. Always keep official after-values as authoritative structured fields."""
 edits=[];unresolved=[];fields=copy.deepcopy(rune.get('officialFields',[]))
 split_lines=[]
 for raw in record['lines']:
  split_lines.extend(re.split(r'[；;](?=[^；;]*?(?:>{2,}|→|⇒))',raw) if len(re.findall(r'>{2,}|→|⇒',raw))>1 else [raw])
 for line in split_lines:
  clean=line.lstrip('•· ')
  if re.search(r'>{2,}|→|⇒',clean):
   before,after=re.split(r'>{2,}|→|⇒',clean,maxsplit=1)
   if '：' in before:label,old=before.split('：',1)
   elif ':' in before:label,old=before.split(':',1)
   else:label,old=record['label'],before
   old,new=normalize_rule(old),normalize_rule(after);label=label.strip()
   old_text=normalize_rule(rune['text'])
   count=old_text.count(old) if old else 0
   # Match normalized substrings while preserving surrounding punctuation and words.
   normalized='';mapping=[]
   for i,ch in enumerate(rune['text']):
    if ch.isspace():continue
    normalized+=ch.replace('～','~').replace('％','%');mapping.append(i)
   old_pattern=(r'(?<![0-9.])' if old and old[0].isdigit() else '')+re.escape(old)+(r'(?![0-9.])' if old and old[-1].isdigit() else '')
   matches=list(re.finditer(old_pattern,normalized)) if old else []
   anchors=re.findall(r'冷却|伤害|暴击|治疗|护盾|攻击|移速|移动速度|生命|韧性|法术|护甲|魔抗|充能|距离|次数|持续',label)
   if len(matches)==1 and (len(old)>6 or any(a in normalized[max(0,matches[0].start()-35):matches[0].end()+35] for a in anchors)):
    at=matches[0].start();start,end=mapping[at],mapping[at+len(old)-1]+1
    if normalize_rule(rune['text'][start:end])==old:
     rune['text']=rune['text'][:start]+new+rune['text'][end:];rune['runs']=[]
     edits.append({'field':label,'before':old,'after':new,'method':'exact-phrase'})
    else:unresolved.append(label)
   elif new and re.search((r'(?<![0-9.])' if new[0].isdigit() else '')+re.escape(new)+(r'(?![0-9.])' if new[-1].isdigit() else ''),normalized):edits.append({'field':label,'before':old,'after':new,'method':'already-current'})
   else:unresolved.append(label)
   field={'field':label,'value':new,'version':record['version'],'sourceUrl':record['sourceUrl'],'articleId':record['articleId']}
   fields=[f for f in fields if normalize(f['field'])!=normalize(label)];fields.append(field)
  else:
   # Narrative fixes and new mechanics remain exact official text; no numeric inference.
   field={'field':'规则说明','value':clean,'version':record['version'],'sourceUrl':record['sourceUrl'],'articleId':record['articleId']}
   if field not in fields:fields.append(field)
 rune['officialFields']=fields;rune['version']=record['version']
 return edits,unresolved
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--offline',action='store_true',help='仅用已缓存公告，供离线核对')
 parser.add_argument('--dry-run',action='store_true',help='读取公告并输出报告，不改变网页数据')
 parser.add_argument('--max-pages',type=int,default=100)
 args=parser.parse_args()
 config=load('update-config.json',{'baselineVersion':'7.3g','series':{}})
 metadata=load('site-meta.json',{'dataVersion':config['baselineVersion'],'baselineVersion':config['baselineVersion']})
 runes=load('data.json');current=metadata['dataVersion'];baseline=config['baselineVersion']
 articles,scan=fetch_articles(version_key(current)[0],args.max_pages,args.offline)
 # Old cached payloads are reconciled to their numeric filename IDs.
 for a in articles:
  if not article_id(a):
   for f in CACHE.glob('*.json'):
    if f.stem.isdigit():
     d=json.loads(f.read_text(encoding='utf8'))
     if d.get('sTitle')==a.get('sTitle') and d.get('sIdxTime')==a.get('sIdxTime'):a['_docId']=f.stem;break
 extracted,checked,warnings=history_from_articles(articles,runes)
 if not checked:raise RuntimeError('未找到可确认版本号的正式服公告；未改变网页。')
 today=dt.datetime.now(CN).date().isoformat()
 released=[a for a in checked if a['effectiveDate']<=today]
 if not released:raise RuntimeError('所有抓取公告均尚未生效；未改变网页。')
 latest=max(released,key=lambda a:version_key(a['version']))
 for rec in extracted:
  if not rec['cardIds'] and rec['label'] in config.get('series',{}):
   rec['cardIds']=config['series'][rec['label']];rec['cardNames']=[r['name'] for r in runes if r['id'] in rec['cardIds']]
 old_history=load('update-history.json',[])
 sourceids={a['id'] for a in checked}
 history=[r for r in old_history if r.get('articleId') not in sourceids]+extracted
 history.sort(key=lambda r:(version_key(r['version']),r['publishedAt'],r['id']),reverse=True)
 ledger=load('update-ledger.json',{})
 report={'checkedAt':dt.datetime.now(CN).isoformat(timespec='seconds'),'fromVersion':current,'latestOfficialVersion':latest['version'],'scan':scan,'warnings':warnings,'applied':[],'unmatched':[]}
 byid={r['id']:r for r in runes};series=config.get('series',{})
 for article in sorted(released,key=lambda a:version_key(a['version'])):
  aid=article['id'];ver=article['version']
  # Existing 7.3g screenshots are authoritative for all announcements through the baseline.
  if version_key(ver)<=version_key(baseline) or version_key(ver)<version_key(current):continue
  if ledger.get(aid)==article['contentHash']:continue
  records=[r for r in history if r['articleId']==aid]
  unmatched_before=len(report['unmatched'])
  for record in records:
   ids=record['cardIds'] or series.get(record['label'],[])
   if not ids:
    report['unmatched'].append({'version':ver,'label':record['label'],'lines':record['lines'],'sourceUrl':record['sourceUrl'],'reason':'公告未列出可唯一匹配的单张符文卡，保留公告原文'})
    continue
   for ident in ids:
    if ident not in byid:
     report['unmatched'].append({'version':ver,'label':record['label'],'reason':'配置中的符文ID不存在：'+str(ident)});continue
    rune=byid[ident];edits,overrides=apply_record(rune,record)
    action=' '.join(record['lines'])
    if ('下架' in record['section'] and '返场' not in record['section']) or action.strip()=='下架':rune['active']=False
    elif record['category']=='新增' or action.strip() in ['上架','返场']:rune['active']=True
    report['applied'].append({'version':ver,'cardId':ident,'cardName':rune['name'],'edits':edits,'officialFields':len(record['lines']),'overrideOnlyFields':overrides})
   record['cardIds']=list(ids);record['cardNames']=[byid[i]['name'] for i in ids if i in byid]
  if len(report['unmatched'])==unmatched_before:ledger[aid]=article['contentHash']
 # Never roll the current data version backwards, including when the remote list is stale.
 if version_key(latest['version'])<version_key(current):raise RuntimeError('官网返回的最新版本早于本地版本；未改变网页。')
 active_warnings=[w for w in warnings if version_key(w['version'])>version_key(baseline)]
 unresolved_new=bool(report['unmatched'] or active_warnings)
 metadata.update(latestCheckedVersion=latest['version'],latestRuneChangeCount=latest['runeChangeCount'],latestCheckedTitle=latest['title'],latestCheckedUrl='https://lolm.qq.com/v2/news-page.html?docid='+latest['id'],checkedAt=report['checkedAt'],baselineVersion=baseline,pendingCount=len(report['unmatched'])+len(active_warnings))
 # Advance only after all card records are represented. Complex field overrides are shown explicitly as the official rule.
 if not unresolved_new:metadata['dataVersion']=latest['version']
 if unresolved_new and version_key(latest['version'])[0]!=version_key(current)[0]:
  runes=load('data.json');ledger=load('update-ledger.json',{});report['heldForMajorUpgrade']=report['applied'];report['applied']=[]
 report['dataVersion']=metadata['dataVersion'];report['historyCount']=sum(r['major']==version_key(metadata['dataVersion'])[0] for r in history)
 write(ROOT/'update-report.json',report)
 if args.dry_run:
  print(json.dumps(report,ensure_ascii=False,indent=2));return
 files=['data.json','update-history.json','site-meta.json','update-ledger.json','data.js','glossary.json','glossary.js','site-meta.js','updates.js','index.html']
 backup=ROOT/'maintenance'/('before-official-update-'+dt.datetime.now(CN).strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir(parents=True)
 existed=[]
 for name in files:
  if (ROOT/name).exists():shutil.copy2(ROOT/name,backup/name);existed.append(name)
 try:
  for name,value in [('data.json',runes),('update-history.json',history),('site-meta.json',metadata),('update-ledger.json',ledger)]:write(ROOT/name,value)
  subprocess.run([sys.executable,str(ROOT/'build.py')],check=True)
 except Exception:
  for name in existed:shutil.copy2(backup/name,ROOT/name)
  raise
 print(f"完成：已核对正式服 {latest['version']}，网页数据版本 {metadata['dataVersion']}；当前大版本历史 {report['historyCount']} 条；更新 {len(report['applied'])} 张次。")
 if metadata['pendingCount']:print(f"另有 {metadata['pendingCount']} 项需核对，详见 update-report.json；未擅自补写数值。")
 print('刷新网页，点击“更新记录”查看。')
if __name__=='__main__':
 try:main()
 except Exception as exc:print('更新失败：'+str(exc),file=sys.stderr);sys.exit(1)
