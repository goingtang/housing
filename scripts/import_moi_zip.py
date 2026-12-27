#!/usr/bin/env python3
"""把 moi_browser_fetch.js 存下的 zip 檢查後匯入 data/moi/，內容有變才寫入。

用法：python3 scripts/import_moi_zip.py [--all] moi_E3030_日期.zip moi_E4040_日期.zip moi_E1050_日期.zip
  --all：三頁必須齊全（排程用）
任何檢查不過就整批放棄、不寫入，並以錯誤結束：檔案缺漏或大小不符、格式不對、
既有項目消失、筆數比現有少一成以上（含變成空檔）。
輸出 changed=true/false、summary=…，以及有變動的檔案清單。
"""
import os,sys,re,csv,json,zipfile,hashlib,datetime
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','moi')
PAGES={'E3030':'統計資訊整合項目下載區','E4040':'統計資訊主題項目下載區','E1050':'房價負擔能力統計（季報 PDF）'}
SRC={p:f'https://pip.moi.gov.tw/Publicize/Info/{p}' for p in PAGES}
ID={'E3030':r'\d+-\d+-\d+','E4040':r'T\d+','E1050':r'\d{3}Q\d(-\d)?'}

def die(s):raise SystemExit('停止，未寫入任何檔案：'+s)

def describe(page,m,b):
    title=re.sub(r'[\\/:*?"<>|\s]+','',m['title']);ext='pdf' if page=='E1050' else 'csv'
    d=dict(page=page,id=m['id'],title=m['title'],file=f"{page}/{m['id']}_{title}.{ext}")
    if ext=='pdf':
        if not b.startswith(b'%PDF') or b'%%EOF' not in b[-2048:]:die(f"{page} {m['id']} 不是完整的 PDF")
        d.update(rows=None,first=m['id'],last=m['id'])
    else:
        rows=list(csv.reader(b.decode('utf-8-sig').splitlines()));q=[r[0] for r in rows[1:] if r and r[0]]
        d.update(rows=max(len(rows)-1,0),first=min(q,default=''),last=max(q,default=''))
    return {**d,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source_filename':m['source_filename']}

def readme(m):
    fs=m['files'];o=['# 內政部不動產資訊平台 住宅統計原始檔','',f"最近更新：{m['downloaded']}。內容為官方原檔，未經修改（CSV 為 UTF-8 含 BOM），只有檔名重新命名。",'']
    o+=[f"- `{p}/`：[{t}]({SRC[p]})，{sum(f['page']==p for f in fs)} 檔" for p,t in PAGES.items()]
    o+=['- `manifest.json`：每檔的筆數、起訖期別、大小、SHA-256 與官方檔名','','下載用 `scripts/moi_browser_fetch.js`，檢查與匯入用 `scripts/import_moi_zip.py`。','','## 使用前注意','',
    '- 期別為民國年，例如 `115Q3` 是 2026 年第 3 季；`114Y` 是年資料。',
    '- E3030 部分檔案遇到無資料時會直接少一欄（不是空白欄），讀取時請當作缺值，不要當成 0。',
    '- E4040 的數字帶千分位逗號，轉數值前要先去除。','- 筆數為 0 的檔案是官方網站匯出的空檔。','- 3-3-1 租金單價官方只提供到 102Q4。','','## 檔案清單','','| 檔案 | 筆數 | 期間 |','|---|--:|---|']
    for f in fs:o.append(f"| {f['file']} | PDF | {f['last']} |" if f['rows'] is None else f"| {f['file']} | {f['rows']:,} | {f['first']}–{f['last']} |" if f['rows'] else f"| {f['file']} | 0 | 官方空檔 |")
    return '\n'.join(o)+'\n'

def main():
    zips=[a for a in sys.argv[1:] if a!='--all'];mp=os.path.join(OUT,'manifest.json')
    cur=json.load(open(mp,encoding='utf-8'))['files'];old={(f['page'],f['id']):f for f in cur}
    new,blob={},{}
    for z in zips:
        with zipfile.ZipFile(z) as f:
            man=json.loads(f.read('manifest.json'));page=man['page']
            if page not in PAGES or page in new:die(f'{z} 的頁面代號不對或重複')
            new[page]=[]
            for m in man['files']:
                if not re.fullmatch(ID[page],m['id']):die(f"{page} 有不認得的項目 {m['id']!r} {m['title']}")
                b=f.read(m['file'])
                if len(b)!=m['bytes']:die(f"{page} {m['id']} 大小不符")
                d=describe(page,m,b);o=old.get((page,m['id']))
                if d['file'] in blob:die(f"{d['file']} 重複")
                if o and o['rows'] and d['rows']<o['rows']*0.9:die(f"{d['file']} 筆數由 {o['rows']} 變成 {d['rows']}，請人工確認")
                new[page].append(d);blob[d['file']]=b
            gone=[f"{i} {x['title']}" for (p,i),x in old.items() if p==page and i not in {d['id'] for d in new[page]}]
            if gone or not new[page]:die(f'{page} 官方頁面少了：{gone}')
    if '--all' in sys.argv and set(new)!=set(PAGES):die(f'缺少 {sorted(set(PAGES)-set(new))}')
    if not new:die('沒有指定 zip')
    ch=[];files=[]
    for p in PAGES:
        if p not in new:files+=[f for f in cur if f['page']==p];continue
        for d in new[p]:
            o=old.get((p,d['id']));same=o and o['sha256']==d['sha256'] and o['file']==d['file']
            files.append(o if same else d)
            if not same:ch.append((o,d))
    if not ch:print('changed=false\nsummary=沒有新資料');return
    for o,d in ch:
        if o and o['file']!=d['file'] and os.path.exists(os.path.join(OUT,o['file'])):os.remove(os.path.join(OUT,o['file']))
        os.makedirs(os.path.join(OUT,d['page']),exist_ok=True)
        with open(os.path.join(OUT,d['file']),'wb') as f:f.write(blob[d['file']])
    today=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=8)).date().isoformat()
    m=dict(downloaded=today,source=SRC,files=files)
    with open(mp,'w',encoding='utf-8') as f:json.dump(m,f,ensure_ascii=False,indent=1)
    with open(os.path.join(OUT,'README.md'),'w',encoding='utf-8') as f:f.write(readme(m))
    n=sum(o is None for o,_ in ch);print(f"changed=true\nsummary=新增 {n} 檔、更新 {len(ch)-n} 檔")
    for o,d in ch:print('新增' if o is None else '更新',d['file'],(o['last'] if o else '-'),'→',d['last'],o['rows'] if o else '-','→',d['rows'])
if __name__=='__main__':main()
