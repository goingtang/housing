#!/usr/bin/env python3
"""內政部不動產資訊平台住宅統計（E3030）→ assets/moi-loans.json。

讀三個官方 CSV（本季新增購置住宅貸款平均利率、平均貸款成數、平均貸款期數），
只取全國與六都，不補值、不推算；沒有資料的季別存為 null。
官方原始檔保存在 claude/moi-housing-stats 分支的 data/moi/E3030/。

用法：python3 scripts/build_moi_loans.py <CSV 資料夾> assets [--downloaded 2026-12-27]
"""
import csv,json,os,glob,argparse
ap=argparse.ArgumentParser();ap.add_argument('src');ap.add_argument('out')
ap.add_argument('--downloaded',default='2026-12-27')
A=ap.parse_args()
FILES={'rate':'5-3-2_*.csv','ltv':'5-3-3_*.csv','term':'5-3-4_*.csv'}
CITIES=['全國','臺北市','新北市','桃園市','臺中市','臺南市','高雄市']
def norm(c): return c.replace('台','臺')
raw={}
for k,pat in FILES.items():
    fs=glob.glob(os.path.join(A.src,pat))
    if len(fs)!=1:raise SystemExit(f'{pat} 應有且只有一個檔案，找到 {len(fs)}')
    with open(fs[0],encoding='utf-8-sig') as f:
        r=csv.reader(f);h=next(r)
        if h[:2]!=['資料期別','縣市'] or len(h)!=3:raise SystemExit(f'{fs[0]} 欄位不符：{h}')
        d={}
        for row in r:
            if len(row)!=3:raise SystemExit(f'{fs[0]} 欄數不符：{row}')
            c=norm(row[1])
            if c in CITIES and row[2].strip()!='':d[(row[0],c)]=float(row[2])
        raw[k]=d
periods=sorted({p for d in raw.values() for p,_ in d})
series={k:{c:[raw[k].get((p,c)) for p in periods] for c in CITIES} for k in FILES}
# 逐筆核對：JSON 值與 CSV 原值相同
for k in FILES:
    for (p,c),v in raw[k].items():
        assert series[k][c][periods.index(p)]==v
missing=[(k,c,p) for k in FILES for c in CITIES for i,p in enumerate(periods) if series[k][c][i] is None]
out={'source':'內政部不動產資訊平台 住宅統計（統計資訊整合項目下載區 E3030）',
     'url':'https://pip.moi.gov.tw/Publicize/Info/E3030','downloaded':A.downloaded,
     'fields':{'rate':'本季新增購置住宅貸款平均利率（%）','ltv':'本季新增購置住宅貸款平均貸款成數','term':'本季新增購置住宅貸款平均貸款期數（月）'},
     'periods':periods,'series':series}
json.dump(out,open(os.path.join(A.out,'moi-loans.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('periods',periods[0],'–',periods[-1],len(periods),'missing',len(missing),missing[:5])
print('latest',{k:{c:series[k][c][-1] for c in CITIES} for k in FILES})
