#!/usr/bin/env python3
"""從內政部實價登錄季度批次檔產生 assets/records 與 assets/presale。

用法：
  1. 下載季度檔並解壓（例：115S2、115S3）：
     https://plvr.land.moi.gov.tw/DownloadSeason?season=115S3&type=zip&fileName=lvr_landcsv.zip
     解壓到 <資料夾>/115S2/、<資料夾>/115S3/
  2. python3 scripts/build_assets.py <資料夾> assets
行政區檔案編號依 index.html 內 LVR 物件的行政區順序。
"""
import csv,re,json,statistics,sys,os,collections
C={'a':'臺北市','f':'新北市','h':'桃園市','b':'臺中市','d':'臺南市','e':'高雄市'}
def rows(s,c,k="a"):
    with open(f'{D}{s}/{c}_lvr_land_{k}.csv',encoding='utf-8-sig') as f:
        r=csv.reader(f);h=next(r);next(r)
        for x in r: yield dict(zip(h,x))
def ok(x): return '房地' in x['交易標的'] and float(x['單價元平方公尺'] or 0)>0
def unit(x): return float(x['單價元平方公尺'])*3.30579/10000
def q(v,p):
    v=sorted(v);i=(len(v)-1)*p;lo=int(i);hi=min(lo+1,len(v)-1);return v[lo]+(v[hi]-v[lo])*(i-lo)
D=sys.argv[1].rstrip('/')+'/';OUT=sys.argv[2]
_h=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html'),encoding='utf-8').read()
L=json.loads(re.search(r'var LVR=(\{.*?\});\n',_h).group(1))
CODE={'臺北市':'tpe','新北市':'ntp','桃園市':'tao','臺中市':'txg','臺南市':'tnn','高雄市':'khs'}
SPECIAL=re.compile('親友、員工、共有人或其他特殊關係|急買急賣|瑕疵物件|民情風俗|地清或未辦繼承|[二三]親等|血親|債務抵償|法院|破產')
WARN=['凶宅','海砂','輻射','火災','非自然身故','瑕疵']
PRESALE_REG='預售屋、或土地及建物分件登記'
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
rec=collections.defaultdict(list);oldp=collections.defaultdict(list)
for s,sn in (('115S2',2),('115S3',3)):
    for c,city in C.items():
        for x in rows(s,c):
            if not ok(x):continue
            d=x['鄉鎮市區'];r=x['備註'];f=flags(x)
            use=x['主要用途'].strip()
            row=[strip_addr(x['土地位置建物門牌'],city,d),ival(x['交易年月日']),ival(x['總價元']),round(unit(x),2),
                 round(float(x['建物移轉總面積平方公尺'] or 0)*0.3025,2),x['移轉層次'],x['總樓層數'],rtype(x['建物型態']),
                 ival(x['建築完成年月']) or 0,sn,f,warn(r),ival(x['車位總價元']),layout(x),'' if use in ('住家用','') else use]
            rec[(city,d)].append(row)
            if sn==3 and not f&3: oldp[(city,d)].append(row[3])
os.makedirs(OUT+'/records',exist_ok=True);os.makedirs(OUT+'/presale',exist_ok=True)
nrec=0;miss=[]
for city,v in L.items():
    names=[d['d'] for d in v['d']]
    for i,d in enumerate(names):
        rs=sorted(rec.get((city,d),[]),key=lambda r:(-r[1],r[0]))
        nrec+=len(rs)
        json.dump({'c':city,'d':d,'r':rs},open(f'{OUT}/records/{CODE[city]}-{i:02d}.json','w'),ensure_ascii=False,separators=(',',':'))
    miss+=[k for k in rec if k[0]==city and k[1] not in names]
print('records',nrec,'missing districts',miss)
# presale
PT=['住宅大樓','華廈','透天厝','套房','店面','辦公商業大樓','廠辦','公寓']
def ptype(t):
    for i,k in enumerate(PT):
        if t.startswith(k):return i
    return 8
proj=collections.defaultdict(lambda:{'r':[],'x':0,'addr':collections.Counter()})
npre=0;ncx=0
for s in ('115S2','115S3'):
    for c,city in C.items():
        for x in rows(s,c,'b'):
            name=x['建案名稱'].strip();d=x['鄉鎮市区'] if '鄉鎮市区' in x else x['鄉鎮市區']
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
for city in L:
    old={d:[round(q(v,.5),2),len(v)] for (c,d),v in oldp.items() if c==city and v}
    ps=[]
    for (c,d,n),p in proj.items():
        if c!=city or not p['r']:continue
        p['r'].sort(key=lambda r:-r[0])
        ps.append({'d':d,'n':n,'a':p['addr'].most_common(1)[0][0],'x':p['x'],'r':p['r']})
    nproj+=len(ps)
    json.dump({'c':city,'old':old,'p':ps},open(f'{OUT}/presale/{CODE[city]}.json','w'),ensure_ascii=False,separators=(',',':'))
print('presale projects',nproj,'rows',npre,'cancel',ncx)
