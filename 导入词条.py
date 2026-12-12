"""Import the editable glossary worksheet. Uses standard-library XLSX reading only."""
from pathlib import Path
from copy import deepcopy
import argparse,datetime,json,re,sys,zipfile,xml.etree.ElementTree as ET,subprocess
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
REL='{http://schemas.openxmlformats.org/package/2006/relationships}'
def read_rows(file):
 with zipfile.ZipFile(file) as z:
  strings=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   strings=[''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',NS)]
  wb=ET.fromstring(z.read('xl/workbook.xml'))
  sheet=next((x for x in wb.findall('s:sheets/s:sheet',NS) if x.attrib.get('name')=='词条补充'),None)
  if sheet is None:raise ValueError('缺少“词条补充”工作表')
  rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
  rel=next(x for x in rels if x.attrib['Id']==sheet.attrib['{'+NS['r']+'}id'])
  target=rel.attrib['Target'];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
  doc=ET.fromstring(z.read(target));rows=[]
  for row in doc.findall('s:sheetData/s:row',NS):
   values={}
   for cell in row.findall('s:c',NS):
    col=re.sub(r'\d','',cell.attrib['r']);typ=cell.attrib.get('t');v=cell.find('s:v',NS)
    if typ=='inlineStr':val=''.join(t.text or '' for t in cell.findall('.//s:t',NS))
    elif typ=='s':val=strings[int(v.text)] if v is not None else ''
    else:val=v.text if v is not None and v.text is not None else ''
    values[col]=val
   rows.append(values)
  return rows
def merge(current,rows):
 header=next((i for i,r in enumerate(rows) if r.get('A')=='词条ID' and r.get('C')=='词条解释'),None)
 if header is None:raise ValueError('表头已改变；需要“词条ID / 词条 / 词条解释 / 补充备注 / 适用版本”')
 output=deepcopy(current);byid={t['id']:t for t in output};seen=set()
 for row in rows[header+1:]:
  ident=row.get('A','').strip()
  if not ident and not any(row.get(c,'').strip() for c in ['B','C','D','E']):continue
  if not re.fullmatch(r'T\d{3,}',ident):raise ValueError('无效词条ID：'+ident)
  if ident in seen:raise ValueError('词条ID重复：'+ident)
  seen.add(ident);term=row.get('B','').strip()
  if not term:raise ValueError(ident+' 的词条名称为空')
  item=byid.get(ident)
  if item is None:item={'id':ident,'cards':[]};output.append(item);byid[ident]=item
  item.update(term=term,definition=row.get('C','').strip(),notes=row.get('D','').strip(),version=row.get('E','').strip())
 if not seen:raise ValueError('没有可导入的词条')
 names=[t['term'] for t in output]
 if len(set(names))!=len(names):raise ValueError('词条名称重复，请检查后再导入')
 return output,len(seen)
def main():
 root=Path(__file__).resolve().parent
 parser=argparse.ArgumentParser();parser.add_argument('file',nargs='?',default=str(root/'词条补充.xlsx'));parser.add_argument('--check',action='store_true')
 args=parser.parse_args();current=json.loads((root/'glossary.json').read_text(encoding='utf8'))
 updated,count=merge(current,read_rows(Path(args.file)))
 filled=sum(bool(t['definition']) for t in updated)
 if args.check:print(f'校验通过：{count} 个词条，{filled} 个已有解释。');return
 backup=root/'maintenance'/('glossary-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
 backup.parent.mkdir(parents=True,exist_ok=True)
 backup.write_text(json.dumps(current,ensure_ascii=False,indent=2),encoding='utf8')
 temp=root/'glossary.json.tmp';temp.write_text(json.dumps(updated,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(root/'glossary.json')
 subprocess.run([sys.executable,str(root/'build.py')],check=True)
 print(f'已导入 {count} 个词条，其中 {filled} 个已有解释。刷新网页即可查看。')
if __name__=='__main__':
 try:main()
 except Exception as exc:print('导入失败：'+str(exc));sys.exit(1)
