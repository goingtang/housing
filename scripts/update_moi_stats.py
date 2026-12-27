#!/usr/bin/env python3
"""檢查內政部不動產資訊平台的住宅統計 CSV；內容有變才更新 data/moi/。

用法：python3 scripts/update_moi_stats.py [--probe]
  --probe：只測能不能連線（每頁各抓一檔），不寫入任何檔案
原則：
  - 全部檔案都抓成功、檢查通過才寫入；任何一檔失敗就整批放棄並以錯誤結束。
  - 網站若擋下連線或要求驗證，直接停止，不嘗試繞過。
  - 原本有資料的檔案若變成空檔、筆數大減，或整檔消失，也停止，由人工確認。
結束時輸出 changed=true/false 與 summary=…，給 GitHub Actions 讀。
"""
import os,sys,re,csv,json,time,hashlib,datetime,urllib.request,urllib.parse,urllib.error,http.cookiejar
from html.parser import HTMLParser
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
OUT=os.path.join(ROOT,'data','moi')
BASE=os.environ.get('MOI_BASE','https://pip.moi.gov.tw')+'/Publicize/Info/'
PAUSE=float(os.environ.get('MOI_PAUSE','1'))
SRC={p:f'https://pip.moi.gov.tw/Publicize/Info/{p}' for p in('E3030','E4040')}
UA='housing.kimrich.com data updater (+https://github.com/goingtang/housing)'
opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
opener.addheaders=[('User-Agent',UA)]

class Page(HTMLParser):
    def __init__(s):super().__init__();s.links=[];s.token=''
    def handle_starttag(s,tag,a):
        a=dict(a);t=(a.get('title') or '').replace('(CSV格式下載)','')
        if tag=='input' and a.get('name')=='__RequestVerificationToken':s.token=a.get('value') or ''
        elif tag=='a' and a.get('data-keyt'):s.links.append(('-'.join((a['data-keyt'],a['data-keyk'],a['data-keyn'])),t,None))
        elif tag=='a' and a.get('data-kind') and a.get('data-name'):s.links.append((a['data-name'],t,a['data-kind']))

def get(path,data=None):
    """回傳 (content-type, 官方檔名, bytes)；連線中斷或 5xx 最多試三次，4xx 直接停止。"""
    for i in range(3):
        try:
            body=urllib.parse.urlencode(data).encode() if data else None
            with opener.open(BASE+path,body,timeout=180) as r:
                cd=r.headers.get('Content-Disposition') or ''
                return r.headers.get('Content-Type') or '',urllib.parse.unquote(cd.split("UTF-8''")[1]) if "UTF-8''" in cd else '',r.read()
        except urllib.error.HTTPError as e:
            if e.code<500 or i==2:raise SystemExit(f'{path}：網站回應 HTTP {e.code}，停止')
        except OSError as e:
            if i==2:raise SystemExit(f'{path}：連線失敗 {e}')
        time.sleep(10*(i+1))

def load(page):
    _,_,b=get(page);p=Page();p.feed(b.decode('utf-8','replace'))
    if not p.links or (page=='E3030' and not p.token):
        raise SystemExit(f'{page}：頁面沒有下載連結（{len(b)} bytes），可能被網站擋下或已改版')
    return p

def fetch(page,p,link):
    id,title,kind=link
    if page=='E3030':
        t,k,n=id.split('-')
        r=get(page,{'F01Sel':'','F02':'','F01':'','T':t,'K':k,'N':n,'Command':'匯出CSV檔','CommandArgument':'','ResponseCommand':'','__RequestVerificationToken':p.token})
    else:r=get('E4041?'+urllib.parse.urlencode({'m':'csv','k':kind,'n':id}))
    if 'csv' not in r[0]:raise SystemExit(f'{page} {id} {title}：回傳的不是 CSV（{r[0]}），停止')
    return r[1],r[2]

def describe(page,id,title,name,b):
    rows=list(csv.reader(b.decode('utf-8-sig').splitlines()));q=[r[0] for r in rows[1:] if r and r[0]]
    fn=f"{id}_{re.sub(r'[\\/:*?\"<>|\s]+','',title)}.csv"
    return dict(page=page,id=id,title=title,file=f'{page}/{fn}',rows=max(len(rows)-1,0),first=min(q,default=''),last=max(q,default=''),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),source_filename=name)

def readme(m):
    fs=m['files'];n=lambda p:sum(f['page']==p for f in fs)
    o=['# 內政部不動產資訊平台 住宅統計原始檔','',f"最近更新：{m['downloaded']}。內容為官方 CSV 原檔，未經修改（UTF-8 含 BOM），只有檔名重新命名。由 `scripts/update_moi_stats.py` 產生。",'',
    f"- `E3030/`：[統計資訊整合項目下載區]({SRC['E3030']})，{n('E3030')} 檔",f"- `E4040/`：[統計資訊主題項目下載區]({SRC['E4040']})，{n('E4040')} 檔",
    '- `manifest.json`：每檔的筆數、起訖期別、大小、SHA-256 與官方檔名','','## 使用前注意','',
    '- 期別為民國年，例如 `115Q3` 是 2026 年第 3 季；`114Y` 是年資料。',
    '- E3030 部分檔案遇到無資料時會直接少一欄（不是空白欄），讀取時請當作缺值，不要當成 0。',
    '- E4040 的數字帶千分位逗號，轉數值前要先去除。','- 筆數為 0 的檔案是官方網站匯出的空檔。','','## 檔案清單','','| 檔案 | 筆數 | 期間 |','|---|--:|---|']
    o+=[f"| {f['file']} | {f['rows']:,} | {f['first']}–{f['last']} |" if f['rows'] else f"| {f['file']} | 0 | 官方空檔 |" for f in fs]
    return '\n'.join(o)+'\n'

def out(**kw):
    line='\n'.join(f'{k}={v}' for k,v in kw.items());print(line)
    if os.environ.get('GITHUB_OUTPUT'):open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8').write(line+'\n')

def main():
    mp=os.path.join(OUT,'manifest.json');old={(f['page'],f['id']):f for f in json.load(open(mp,encoding='utf-8'))['files']}
    if '--probe' in sys.argv:
        for page in SRC:
            p=load(page);l=p.links[0];name,b=fetch(page,p,l);d=describe(page,l[0],l[1],name,b)
            print(page,len(p.links),'個連結；',d['title'],d['rows'],'筆，到',d['last'],'；與現有檔案相同：',d['sha256']==old[page,l[0]]['sha256'])
        return
    files,blobs=[],{}
    for page in SRC:
        p=load(page)
        for l in p.links:
            name,b=fetch(page,p,l);d=describe(page,l[0],l[1],name,b);o=old.get((page,l[0]))
            if o and d['rows']<o['rows']*0.9:raise SystemExit(f"{d['file']}：筆數由 {o['rows']} 變成 {d['rows']}，請人工確認")
            files.append(d);blobs[d['file']]=b;print(d['file'],d['rows'],d['last'],flush=True);time.sleep(PAUSE)
    gone=set(old)-{(f['page'],f['id']) for f in files}
    if gone:raise SystemExit(f'官方頁面少了這些項目，請人工確認：{sorted(gone)}')
    ch=[f for f in files if (f['page'],f['id']) not in old or any(f[k]!=old[f['page'],f['id']][k] for k in('sha256','file'))]
    if not ch:out(changed='false',summary='沒有新資料');return
    for f in ch:
        o=old.get((f['page'],f['id']))
        if o and o['file']!=f['file'] and os.path.exists(os.path.join(OUT,o['file'])):os.remove(os.path.join(OUT,o['file']))
        os.makedirs(os.path.join(OUT,f['page']),exist_ok=True);open(os.path.join(OUT,f['file']),'wb').write(blobs[f['file']])
    today=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=8)).date().isoformat()
    new=set(f['file'] for f in ch);m=dict(downloaded=today,source=SRC,files=[f if f['file'] in new else old[f['page'],f['id']] for f in files])
    json.dump(m,open(mp,'w',encoding='utf-8'),ensure_ascii=False,indent=1);open(os.path.join(OUT,'README.md'),'w',encoding='utf-8').write(readme(m))
    q=[f['last'] for f in ch if 'Q' in f['last']]
    out(changed='true',summary=f"{len(ch)} 個檔案有變，最新到 {max(q,default='—')}")
if __name__=='__main__':main()
