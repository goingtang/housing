#!/usr/bin/env python3
"""從內政部實價登錄季度批次檔產生網站資料。

產出：
  assets/records/{city}-{idx}.json   兩季買賣逐筆（依行政區）
  assets/presale/{city}.json         兩季預售建案
  assets/meta.json                   季別、筆數與整理日期（roll_season.py、build_pages.py 會讀）
  index.html 內的 var LVR=           最新一季行政區統計（加 --write-lvr 才寫回）

用法：
  1. 下載季度檔並解壓到 <資料夾>/<季別>/，例如：
     https://plvr.land.moi.gov.tw/DownloadSeason?season=115S3&type=zip&fileName=lvr_landcsv.zip
  2. python3 scripts/build_assets.py <資料夾> assets --seasons 115S2,115S3 --write-lvr
行政區檔案編號依 LVR 的行政區順序（件數由多到少），逐筆檔與 LVR 一起產生，編號一致。
"""
import csv,re,json,sys,os,collections,argparse,datetime

ap=argparse.ArgumentParser()
ap.add_argument('data');ap.add_argument('out')
ap.add_argument('--seasons',default='115S2,115S3',help='前一季,最新季')
ap.add_argument('--index',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html'))
ap.add_argument('--write-lvr',action='store_true')
A=ap.parse_args()
D=A.data.rstrip('/')+'/';OUT=A.out
PREV,CUR=A.seasons.split(',')
def scode(s):  # '115S3' -> 1153
    y,qq=s.split('S');return int(y)*10+int(qq)

C={'a':'臺北市','f':'新北市','h':'桃園市','b':'臺中市','d':'臺南市','e':'高雄市'}
CODE={'臺北市':'tpe','新北市':'ntp','桃園市':'tao','臺中市':'txg','臺南市':'tnn','高雄市':'khs'}
SPECIAL=re.compile('親友、員工、共有人或其他特殊關係|急買急賣|瑕疵物件|民情風俗|地清或未辦繼承|[二三]親等|血親|債務抵償|法院|破產')
WARN=['凶宅','海砂','輻射','火災','非自然身故','瑕疵']
PRESALE_REG='預售屋、或土地及建物分件登記'
RENT_TYPES=re.compile('公寓|住宅大樓|華廈|透天厝')

def rows(s,c,k='a'):
    with open(f'{D}{s}/{c}_lvr_land_{k}.csv',encoding='utf-8-sig') as f:
        r=csv.reader(f);h=next(r);next(r)
        for x in r: yield dict(zip(h,x))
def ok(x): return '房地' in x['交易標的'] and float(x['單價元平方公尺'] or 0)>0
def unit(x): return float(x['單價元平方公尺'])*3.30579/10000
def q(v,p):
    v=sorted(v);i=(len(v)-1)*p;lo=int(i);hi=min(lo+1,len(v)-1);return v[lo]+(v[hi]-v[lo])*(i-lo)
def ival(s):
    s=re.sub(r'\D','',s or '');return int(s) if s else 0
def strip_addr(a,city,dist):
    for p in (city,city.replace('臺','台')):
        if a.startswith(p):a=a[len(p):];break
    if a.startswith(dist):a=a[len(dist):]
    return a
def rtype(t):
    for i,k in enumerate(['住宅大樓','華廈','公寓','透天厝']):
        if t.startswith(k):return i
    return 4
def flags(x):
    r=x['備註'];f=0
    if PRESALE_REG in r:f|=1
    if SPECIAL.search(r):f|=2
    if '瑕疵' in r:f|=4
    if re.search('增建|外推|夾層|頂樓加蓋',r):f|=8
    if re.search('傢俱|家具|裝潢',r):f|=16
    if '租約' in r:f|=32
    if '持分' in r:f|=64
    if '毛胚' in r:f|=128
    if '急買急賣' in r:f|=256
    if '車位' in x['交易標的']:f|=512
    return f
def warn(r):
    ks=[k for k in WARN if k in r]
    if not ks:return ''
    i=min(r.index(k) for k in ks);s=max(0,i-30)
    return '、'.join(ks)+'|'+('…' if s else '')+r[s:s+90]+('…' if s+90<len(r) else '')
def layout(x):
    return f"{ival(x['建物現況格局-房'])}/{ival(x['建物現況格局-廳'])}/{ival(x['建物現況格局-衛'])}"
def r2(v,n=2): return None if v is None else round(v,n)

html=open(A.index,encoding='utf-8').read()
OLD=json.loads(re.search(r'var LVR=(\{.*?\});\n',html).group(1))

# ---------- 買賣逐筆 ----------
rec=collections.defaultdict(list)
sale={PREV:collections.defaultdict(list),CUR:collections.defaultdict(list)}   # 排除特殊交易：(單價, 總價萬)
oldp=collections.defaultdict(list)   # 最新季中古（排除預售／分件與特殊交易）
meta={'prev':PREV,'cur':CUR,'built':datetime.date.today().isoformat()}
cur_total=cur_special=0
for s in (PREV,CUR):
    sn=scode(s)
    for c,city in C.items():
        for x in rows(s,c):
            if not ok(x):continue
            d=x['鄉鎮市區'];r=x['備註'];f=flags(x)
            use=x['主要用途'].strip()
            row=[strip_addr(x['土地位置建物門牌'],city,d),ival(x['交易年月日']),ival(x['總價元']),round(unit(x),2),
                 round(float(x['建物移轉總面積平方公尺'] or 0)*0.3025,2),x['移轉層次'],x['總樓層數'],rtype(x['建物型態']),
                 ival(x['建築完成年月']) or 0,sn,f,warn(r),ival(x['車位總價元']),layout(x),'' if use in ('住家用','') else use]
            rec[(city,d)].append(row)
            if s==CUR:
                cur_total+=1
                if f&2:cur_special+=1
            if not f&2: sale[s][(city,d)].append((unit(x),ival(x['總價元'])/1e4))
            if s==CUR and not f&3: oldp[(city,d)].append(row[3])

# ---------- 租賃（最新季，訂約日期） ----------
rent=collections.defaultdict(list);rent_total=0
for c,city in C.items():
    for x in rows(CUR,c,'c'):
        if x.get('出租型態')!='整棟(戶)出租' or not RENT_TYPES.match(x['建物型態']):continue
        if float(x['單價元平方公尺'] or 0)<=0:continue
        rent[(city,x['鄉鎮市區'])].append(float(x['單價元平方公尺'])*3.30579);rent_total+=1

# ---------- 行政區統計 LVR ----------
def stats(cur,prev,rents,full=True):
    u=[a for a,_ in cur];t=[b for _,b in cur];pu=[a for a,_ in prev]
    o={'n':len(cur),'u':r2(q(u,.5)) if u else None,'t':r2(q(t,.5),1) if t else None}
    if full:
        o.update({'a':r2(q(u,.25)) if u else None,'b':r2(q(u,.75)) if u else None,
                  'q':[r2(q(u,i/20)) for i in range(1,20)] if u else [],
                  'rn':len(rents),'r':r2(q(rents,.5),1) if rents else None})
        o['y']=r2(o['r']*12/(o['u']*1e4)*100) if o['r'] and o['u'] else None
    o['pn']=len(prev);o['pu']=r2(q(pu,.5)) if pu else None
    o['du']=r2((o['u']/o['pu']-1)*100,1) if o['u'] and o['pu'] else None
    o['dn']=r2((o['n']/o['pn']-1)*100,1) if o['n'] and o['pn'] else None
    return o
LVR={}
for city in CODE:
    names=[d['d'] for d in OLD.get(city,{}).get('d',[])]
    names+=sorted({d for (c,d) in rec if c==city and d not in names})
    ds=[dict(d=n,**stats(sale[CUR].get((city,n),[]),sale[PREV].get((city,n),[]),rent.get((city,n),[]))) for n in names]
    ds.sort(key=lambda d:-d['n'])   # 穩定排序：同件數保留原順序
    allc=[v for (c,_),vs in sale[CUR].items() if c==city for v in vs]
    allp=[v for (c,_),vs in sale[PREV].items() if c==city for v in vs]
    LVR[city]=dict(stats(allc,allp,[],full=False),d=ds)

# ---------- 寫出逐筆 ----------
os.makedirs(OUT+'/records',exist_ok=True);os.makedirs(OUT+'/presale',exist_ok=True)
for f in os.listdir(OUT+'/records'):
    if f.endswith('.json'):os.remove(os.path.join(OUT+'/records',f))
nrec=0
for city,v in LVR.items():
    for i,d in enumerate(v['d']):
        rs=sorted(rec.get((city,d['d']),[]),key=lambda r:(-r[1],r[0]))
        nrec+=len(rs)
        json.dump({'c':city,'d':d['d'],'r':rs},open(f'{OUT}/records/{CODE[city]}-{i:02d}.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

# ---------- 預售建案 ----------
PT=['住宅大樓','華廈','透天厝','套房','店面','辦公商業大樓','廠辦','公寓']
def ptype(t):
    for i,k in enumerate(PT):
        if t.startswith(k):return i
    return 8
proj=collections.defaultdict(lambda:{'r':[],'x':0,'addr':collections.Counter()})
npre=0;ncx=0
for s in (PREV,CUR):
    for c,city in C.items():
        for x in rows(s,c,'b'):
            name=x['建案名稱'].strip();d=x['鄉鎮市區']
            if not name or '房地' not in x['交易標的']:continue
            if x['解約情形'].strip():proj[(city,d,name)]['x']+=1;ncx+=1;continue
            if not ok(x):continue
            p=proj[(city,d,name)]
            r=x['備註'];f=0
            if '親友、員工、共有人或其他特殊關係' in r:f|=1
            if re.search('裝潢|傢俱|家具|家電',r):f|=2
            if '毛胚' in r:f|=4
            if '地上權' in r:f|=8
            has_pk='車位' in x['交易標的']
            if has_pk:f|=32
            pk=ival(x['車位總價元'])
            if has_pk and (pk==0 or '不可拆' in r or '無法拆' in r):f|=16
            area=float(x['建物移轉總面積平方公尺'] or 0)-float(x['車位移轉總面積平方公尺'] or 0)
            p['r'].append([ival(x['交易年月日']),ival(x['總價元']),round(unit(x),2),round(area*0.3025,2),x['移轉層次'],x['總樓層數'],
                           layout(x),pk,f,ptype(x['建物型態']),x['棟及號'].strip(),r[:70]])
            p['addr'][strip_addr(x['土地位置建物門牌'],city,d)]+=1
            npre+=1
nproj=0
for city in CODE:
    old={d:[round(q(v,.5),2),len(v)] for (c,d),v in oldp.items() if c==city and v}
    ps=[]
    for (c,d,n),p in proj.items():
        if c!=city or not p['r']:continue
        p['r'].sort(key=lambda r:-r[0])
        ps.append({'d':d,'n':n,'a':p['addr'].most_common(1)[0][0],'x':p['x'],'r':p['r']})
    nproj+=len(ps)
    json.dump({'c':city,'old':old,'p':ps},open(f'{OUT}/presale/{CODE[city]}.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

meta.update(records=nrec,sale_cur=cur_total,sale_cur_special=cur_special,sale_cur_kept=cur_total-cur_special,
            rent_cur=rent_total,presale_projects=nproj,presale_rows=npre,presale_cancel=ncx,
            districts=sum(len(v['d']) for v in LVR.values()))
json.dump(meta,open(f'{OUT}/meta.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps(meta,ensure_ascii=False))

if A.write_lvr:
    new='var LVR='+json.dumps(LVR,ensure_ascii=False,separators=(',',':'))+';\n'
    html=re.sub(r'var LVR=\{.*?\};\n',lambda m:new,html,count=1)
    open(A.index,'w',encoding='utf-8').write(html)
    print('LVR written to',A.index)
