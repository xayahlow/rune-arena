"""Prepare browser assets only; scripts and archived JSON stay out of Pages."""
from pathlib import Path
import shutil
from validate_site import validate
ROOT=Path(__file__).resolve().parents[1]
FILES=['index.html','style.css','app.js','text-format.js','history-view.js','data.js','glossary.js','site-meta.js','updates.js','recommendations.js','recommendation-api.js','recommendation-config.js','词条补充.xlsx','说明.txt','.nojekyll']
def main():
 validate(ROOT);dest=ROOT/'_site';dest.mkdir(exist_ok=True)
 for name in FILES:shutil.copy2(ROOT/name,dest/name)
 for name in ['assets','screenshots']:shutil.copytree(ROOT/name,dest/name,dirs_exist_ok=True)
 print('Prepared static output in _site/')
if __name__=='__main__':main()
