#!/usr/bin/env python3
"""換季或重建資料後，把 index.html 上的季別、資料期間與筆數換成新值。

用法：python3 scripts/roll_season.py index.html <舊 meta.json> <新 meta.json>
meta.json 由 build_assets.py 產生（assets/meta.json）。每個片段都要找得到，
找不到就中止且不寫檔，避免頁面文字一半新一半舊。
"""
import sys,json,re,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seasons import phrases

def fmt(n): return f'{n:,}'
def cdate(iso):
    y,m,d=map(int,iso.split('-'));return f'{y} 年 {m} 月 {d} 日'

def counts(m):
    """依上下文定位的筆數片段。"""
    return {
     'sale':f'{fmt(m["sale_cur"])} 件中排除 {fmt(m["sale_cur_special"])} 件',
     'kept':f'最後納入 {fmt(m["sale_cur_kept"])} 件',
     'rent':f'共 {fmt(m["rent_cur"])} 件',
     'records':f'六都 {fmt(m["records"])} 筆',
     'presale':f'六都 {fmt(m["presale_projects"])} 個建案／{fmt(m["presale_rows"])} 筆',
     'cancel':f'解約 {fmt(m["presale_cancel"])} 筆',
     'built1':f'於 {cdate(m["built"])}彙總',
     'built2':f'{cdate(m["built"])}下載最新可用季度批次檔',
    }

def roll(html,old,new):
    po,pn=phrases(old['prev'],old['cur']),phrases(new['prev'],new['cur'])
    co,cn=counts(old),counts(new)
    marks={}
    # 1) 先把舊片段換成佔位符，避免新舊值互相干擾
    for tag,(a,b) in [('P'+k,(po[k],pn[k])) for k in po]+[('C'+k,(co[k],cn[k])) for k in co]:
        if a not in html: raise SystemExit(f'找不到片段 {tag}：{a}')
        mark=f'\x00{tag}\x00';html=html.replace(a,mark);marks[mark]=b
    # 2) 季別標籤（前一季、最新季同時換）
    lab={old['prev']:'\x01P\x01',old['cur']:'\x01C\x01'}
    html=re.sub('|'.join(map(re.escape,lab)),lambda m:lab[m.group(0)],html)
    html=html.replace('\x01P\x01',new['prev']).replace('\x01C\x01',new['cur'])
    for mark,b in marks.items():html=html.replace(mark,b)
    return html

if __name__=='__main__':
    path,oldp,newp=sys.argv[1:4]
    old=json.load(open(oldp,encoding='utf-8'));new=json.load(open(newp,encoding='utf-8'))
    html=open(path,encoding='utf-8').read()
    out=roll(html,old,new)
    open(path,'w',encoding='utf-8').write(out)
    print('rolled',old['prev'],old['cur'],'->',new['prev'],new['cur'])
