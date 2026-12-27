#!/usr/bin/env python3
"""產生「同門牌長期走勢」資料：近 N 季（預設 20 季）六都買賣，依門牌到「號」彙總每季件數與中位單價。

產出 assets/history/{city}-{idx}.json：{"s":[季代碼...], "b":{門牌:[[季索引,件數,中位單價],...]}}
  - 季代碼如 1153＝115S3；季索引指向 s 陣列
  - 行政區編號與 assets/records 相同（依 index.html 的 LVR 順序）
  - 篩選口徑同逐筆查詢（交易標的含「房地」、官方單價 > 0），另排除備註可辨識的特殊交易
  - 只保留至少兩季有成交的門牌，單季資料畫不出走勢

用法：python3 scripts/build_history.py <季度檔資料夾> assets [--count 20] [--download]
  資料夾內每季一個子資料夾（如 115S3/a_lvr_land_a.csv）；--download 會自動補下載缺少的季別。
最新季取自 assets/meta.json 的 cur。
"""
import csv,re,json,os,sys,argparse,unicodedata,collections,statistics,urllib.request,zipfile,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
ap=argparse.ArgumentParser()
ap.add_argument('data');ap.add_argument('out')
ap.add_argument('--count',type=int,default=20)
ap.add_argument('--download',action='store_true')
A=ap.parse_args()
D=A.data.rstrip('/')+'/'
C={'a':'臺北市','f':'新北市','h':'桃園市','b':'臺中市','d':'臺南市','e':'高雄市'}
CODE={'臺北市':'tpe','新北市':'ntp','桃園市':'tao','臺中市':'txg','臺南市':'tnn','高雄市':'khs'}
SPECIAL=re.compile('親友、員工、共有人或其他特殊關係|急買急賣|瑕疵物件|民情風俗|地清或未辦繼承|[二三]親等|血親|債務抵償|法院|破產')
URL='https://plvr.land.moi.gov.tw/DownloadSeason?season={}&type=zip&fileName=lvr_landcsv.zip'

meta=json.load(open(os.path.join(A.out,'meta.json'),encoding='utf-8'))
def prev(s):
    y,q=map(int,s.split('S'));return f'{y-1}S4' if q==1 else f'{y}S{q-1}'
seasons=[meta['cur']]
while len(seasons)<A.count:seasons.append(prev(seasons[-1]))
seasons.reverse()

def ensure(s):
    if all(os.path.exists(f'{D}{s}/{c}_lvr_land_a.csv') for c in C):return
    if not A.download:raise SystemExit(f'缺少 {s} 季度檔，請加 --download 或手動放入 {D}{s}/')
    with urllib.request.urlopen(URL.format(s),timeout=300) as r:data=r.read()
    if len(data)<1_000_000:raise SystemExit(f'{s} 尚未釋出')
    z=zipfile.ZipFile(io.BytesIO(data))
    for c in C:z.extract(f'{c}_lvr_land_a.csv',f'{D}{s}')

def base(a,city,dist):
    for p in (city,city.replace('臺','台')):
        if a.startswith(p):a=a[len(p):];break
    if a.startswith(dist):a=a[len(dist):]
    a=unicodedata.normalize('NFKC',a);i=a.find('號')
    return a[:i+1] if i>=0 else a

html=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
LVR=json.loads(re.search(r'var LVR=(\{.*?\});\n',html).group(1))
agg=collections.defaultdict(lambda:collections.defaultdict(list))   # (city,dist) -> base -> [(si,unit)]
for si,s in enumerate(seasons):
    ensure(s)
    for c,city in C.items():
        with open(f'{D}{s}/{c}_lvr_land_a.csv',encoding='utf-8-sig') as f:
            r=csv.reader(f);h=next(r);next(r)
            for x in r:
                x=dict(zip(h,x))
                if '房地' not in x['交易標的'] or float(x['單價元平方公尺'] or 0)<=0:continue
                if SPECIAL.search(x['備註']):continue
                d=x['鄉鎮市區'];b=base(x['土地位置建物門牌'],city,d)
                if '號' not in b:continue
                agg[(city,d)][b].append((si,float(x['單價元平方公尺'])*3.30579/10000))
os.makedirs(A.out+'/history',exist_ok=True)
for f in os.listdir(A.out+'/history'):os.remove(os.path.join(A.out+'/history',f))
codes=[int(s.replace('S',''))for s in seasons]
nb=0;size=0
for city,v in LVR.items():
    for i,dd in enumerate(v['d']):
        out={}
        for b,rows in agg.get((city,dd['d']),{}).items():
            by=collections.defaultdict(list)
            for si,u in rows:by[si].append(u)
            if len(by)<2:continue
            out[b]=[[si,len(us),round(statistics.median(us),2)] for si,us in sorted(by.items())]
        nb+=len(out)
        p=f'{A.out}/history/{CODE[city]}-{i:02d}.json'
        json.dump({'s':codes,'b':out},open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
        size+=os.path.getsize(p)
meta.update(history_from=seasons[0],history_to=seasons[-1],history_addresses=nb)
json.dump(meta,open(os.path.join(A.out,'meta.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(f'history {seasons[0]}–{seasons[-1]} addresses {nb} size {size/1e6:.1f}MB')
