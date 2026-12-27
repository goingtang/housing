"""實價登錄季度期間與頁面文字格式（民國年）。

季度批次檔的期間：
  買賣：依登記日期，S1＝前一年 12/11 至 3/10，S2＝3/11–6/10，S3＝6/11–9/10，S4＝9/11–12/10
  預售屋、租賃：依交易（訂約）日期，比買賣早一個月，S1＝前一年 11/11 至 2/10，以此類推
"""
SALE={1:((12,11),(3,10)),2:((3,11),(6,10)),3:((6,11),(9,10)),4:((9,11),(12,10))}
EARLY={1:((11,11),(2,10)),2:((2,11),(5,10)),3:((5,11),(8,10)),4:((8,11),(11,10))}

def parse(s):
    y,q=s.split('S');return int(y),int(q)

def period(season,kind='sale'):
    """回傳 ((年,月,日),(年,月,日))。kind='sale' 或 'early'（預售屋、租賃）。"""
    y,q=parse(season)
    (m1,d1),(m2,d2)=(SALE if kind=='sale' else EARLY)[q]
    return ((y-1 if q==1 else y,m1,d1),(y,m2,d2))

def long_range(a,b):
    """115 年 6 月 11 日至 9 月 10 日；跨年時兩端都寫年。"""
    s=f'{a[0]} 年 {a[1]} 月 {a[2]} 日至 '
    return s+(f'{b[1]} 月 {b[2]} 日' if a[0]==b[0] else f'{b[0]} 年 {b[1]} 月 {b[2]} 日')

def md_range(a,b):
    """6 月 11 日至 9 月 10 日（不寫年）。"""
    return f'{a[1]} 月 {a[2]} 日至 {b[1]} 月 {b[2]} 日'

def short_md(a,b):
    """6/11–9/10"""
    return f'{a[1]}/{a[2]}–{b[1]}/{b[2]}'

def slash_range(a,b):
    """115/06/11–09/10；跨年時 115/12/11–116/03/10。"""
    s=f'{a[0]}/{a[1]:02d}/{a[2]:02d}–'
    return s+(f'{b[1]:02d}/{b[2]:02d}' if a[0]==b[0] else f'{b[0]}/{b[1]:02d}/{b[2]:02d}')

def long_date(d): return f'{d[0]} 年 {d[1]} 月 {d[2]} 日'

def phrases(prev,cur):
    """頁面上依季別而變的文字片段，key 固定，供換季時以舊值換新值。"""
    Rp,Rc=period(prev),period(cur)
    Pp,Pc=period(prev,'early'),period(cur,'early')
    return {
     'sale_cur_long':'登記日期 '+long_range(*Rc),
     'sale_prev_md':'前一季為 '+md_range(*Rp),
     'sale_both_long':'登記期間為 '+long_range(Rp[0],Rc[1]),
     'sale_both_short':f'（{prev}：{short_md(*Rp)}；{cur}：{short_md(*Rc)}）',
     'sale_cur_slash':'登記 '+slash_range(*Rc),
     'rent_cur_long':'訂約日期 '+long_range(*Pc),
     'rent_cur_md':'訂約日期 '+md_range(*Pc),
     'pre_both_long':'日期為 '+long_range(Pp[0],Pc[1]),
     'pre_both_short':f'（{prev}：{short_md(*Pp)}；{cur}：{short_md(*Pc)}）',
     'pre_end_long':'到 '+long_date(Pc[1]),
     'pre_both_slash':slash_range(Pp[0],Pc[1]),
     'cur_cn':'{} 年第 {} 季（{}）'.format(*parse(cur),cur),
    }
