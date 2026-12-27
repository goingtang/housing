#!/usr/bin/env python3
"""檢查內政部是否釋出新一季季度批次檔；有的話重建網站資料。

用法：python3 scripts/update_data.py [--force]
  --force：季別不變也重新下載、重建（用於官方更正資料後）
流程：讀 assets/meta.json 的最新季 → 試下載下一季 → 有新資料就
  build_assets.py（含寫回 LVR）→ build_history.py（近 20 季門牌走勢）→ roll_season.py（頁面季別、日期、筆數）→ build_pages.py（資料來源頁）
結束時輸出 changed=true/false 與 seasons=…，給 GitHub Actions 讀。
"""
import os,sys,json,subprocess,tempfile,urllib.request,zipfile,io,shutil
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
URL='https://plvr.land.moi.gov.tw/DownloadSeason?season={}&type=zip&fileName=lvr_landcsv.zip'

def nxt(s):
    y,q=map(int,s.split('S'));return f'{y+1}S1' if q==4 else f'{y}S{q+1}'

def fetch(season,dest):
    with urllib.request.urlopen(URL.format(season),timeout=300) as r:data=r.read()
    if len(data)<1_000_000:return False   # 尚未釋出時官方只回一小段內容
    zipfile.ZipFile(io.BytesIO(data)).extractall(os.path.join(dest,season))
    return True

def run(*a):subprocess.run([sys.executable,'-I',*a],check=True,cwd=ROOT)

def out(**kw):
    line='\n'.join(f'{k}={v}' for k,v in kw.items())
    print(line)
    if os.environ.get('GITHUB_OUTPUT'):open(os.environ['GITHUB_OUTPUT'],'a').write(line+'\n')

meta_path=os.path.join(ROOT,'assets','meta.json')
old=json.load(open(meta_path,encoding='utf-8'))
force='--force' in sys.argv
tmp=tempfile.mkdtemp()
try:
    cand=nxt(old['cur'])
    if fetch(cand,tmp):prev,cur=old['cur'],cand
    elif force:prev,cur=old['prev'],old['cur']
    else:
        out(changed='false',seasons=f"{old['prev']},{old['cur']}");sys.exit(0)
    for s in (prev,cur):
        if not os.path.isdir(os.path.join(tmp,s)) and not fetch(s,tmp):
            raise SystemExit(f'下載 {s} 失敗')
    shutil.copy(meta_path,os.path.join(tmp,'old_meta.json'))
    run('scripts/build_assets.py',tmp,'assets','--seasons',f'{prev},{cur}','--write-lvr')
    run('scripts/build_history.py',tmp,'assets','--download')
    run('scripts/roll_season.py','index.html',os.path.join(tmp,'old_meta.json'),meta_path)
    run('scripts/build_pages.py','.')
    out(changed='true',seasons=f'{prev},{cur}')
finally:
    shutil.rmtree(tmp,ignore_errors=True)
