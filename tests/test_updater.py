import copy,importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('official',ROOT/'update_official.py')
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
class UpdaterTests(unittest.TestCase):
 def setUp(self):
  self.runes=[{'id':1,'name':'仆从打击','text':'自身获得40%暴击率，召唤物可以暴击。','runs':[]}]
 def test_title_filter(self):
  self.assertTrue(u.title_allowed('7.3h版本更新及平衡性调整公告'))
  self.assertTrue(u.title_allowed('7.1a娱乐模式平衡性调整公告'))
  for title in ['体验服7.3h版本更新及平衡性调整公告','版本更新时间调整公告','新皮肤随版本更新上线','7.4国际服版本更新公告']:self.assertFalse(u.title_allowed(title))
 def test_version_order(self):
  self.assertLess(u.version_key('7.0a'),u.version_key('7.0a2'))
  self.assertLess(u.version_key('7.3h'),u.version_key('8.0'))
 def test_section_boundaries(self):
  article={'sContent':'<h3>英雄调整</h3><h4>仆从打击</h4><p>伤害增强。</p><h3>符文大乱斗</h3><h4>装备调整</h4><h5>原铸·心之钢</h5><p>伤害增强。</p><h4>符文卡调整</h4><h5>仆从打击</h5><p>暴击率：40% &gt;&gt;&gt; 45%。</p><h3>系统调整</h3><p>装备改动。</p>'}
  records,mode,_=u.extract(article,self.runes)
  self.assertTrue(mode);self.assertEqual(len(records),1);self.assertEqual(records[0]['cardIds'],[1])
 def test_unique_patch(self):
  record={'lines':['暴击率：40% >>> 45%。'],'label':'仆从打击','version':'8.0','sourceUrl':'https://lolm.qq.com/v2/news-page.html?docid=1','articleId':'1'}
  rune=copy.deepcopy(self.runes[0]);edits,pending=u.apply_record(rune,record)
  self.assertIn('45%暴击率',rune['text']);self.assertFalse(pending)
  rune={'text':'获得140%暴击率。'};edits,pending=u.apply_record(rune,record)
  self.assertEqual(rune['text'],'获得140%暴击率。');self.assertTrue(pending)
 def test_no_card_change(self):
  article={'sContent':'<h3>符文大乱斗</h3><h3>英雄平衡调整</h3><h4>巴德</h4><p>攻击距离：100 >>> 75。</p><h3>系统调整</h3>'}
  self.assertEqual(u.extract(article,self.runes)[0],[])
if __name__=='__main__':unittest.main()
