#!/usr/bin/env python3
"""產生網站子頁面（專欄、使用手冊、法律頁、資料來源）與 sitemap.xml、robots.txt、CNAME。

用法：python3 scripts/build_pages.py .
"""
import os,sys,re,json
ROOT=sys.argv[1]
SITEMAP=[]
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seasons import period,slash_range
M=json.load(open(os.path.join(ROOT,'assets','meta.json'),encoding='utf-8'))
BUILT=M['built'].replace('-','/')
ML=json.load(open(os.path.join(ROOT,'assets','moi-loans.json'),encoding='utf-8'))
AF=json.load(open(os.path.join(ROOT,'assets','moi-afford.json'),encoding='utf-8'))
SITE='房貸／租屋／買房決策工具'
URL='https://housing.kimrich.com/'
DOMAIN='housing.kimrich.com'
MAIL='goodaycreation@gmail.com'
TODAY='2026 年 12 月 27 日'
ART_DATE='2026 年 12 月 15 日'
ART_ISO='2026-12-15'
FOOT_LINKS=[('guide/','使用手冊'),('articles/','專欄'),('privacy/','隱私權政策'),('terms/','服務條款與著作權'),('terms/#ip','著作權聲明'),('disclaimer/','免責聲明'),('anti-fraud/','防詐騙聲明'),('sources/','資料來源與更新時間')]

def foot(pre):
    links=''.join(f'<a href="{pre}{h}">{t}</a>' for h,t in FOOT_LINKS)
    return (f'<footer class="site-foot"><div><nav aria-label="網站資訊">{links}</nav>'
            f'<p>本網站內容僅供試算與教育參考，不構成投資、貸款或稅務建議。</p>'
            f'<p>實價資料來源：內政部不動產成交案件實際資訊，依政府資料開放授權條款第 1 版使用。</p>'
            f'<p>© 2026 {SITE}・未經授權，禁止轉載、複製或改作。</p></div></footer>')

def page(path,title,desc,body,narrow=True,ogtype='website',jsonld=None):
    depth=path.count('/')
    pre='../'*depth
    loc=URL+path[:-len('index.html')]
    SITEMAP.append(loc)
    full=f'{title}｜{SITE}'
    ld=f'<script type="application/ld+json">{json.dumps(jsonld,ensure_ascii=False)}</script>\n' if jsonld else ''
    html=f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜{SITE}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{loc}">
<meta property="og:type" content="{ogtype}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{full}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{loc}">
<meta property="og:image" content="{URL}assets/og.png">
<meta property="og:locale" content="zh_TW">
<meta name="twitter:card" content="summary_large_image">
{ld}<link rel="icon" href="data:,">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&family=Noto+Serif+TC:wght@700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}assets/site.css">
</head>
<body>
<header class="top"><div><a class="home" href="{pre}">{SITE}</a><a href="{pre}guide/">使用手冊</a><a href="{pre}articles/">專欄</a><a href="{pre}sources/">資料來源</a></div></header>
<main><article class="{'narrow' if narrow else ''}">
{body}
</article></main>
{foot(pre)}
</body>
</html>
'''
    os.makedirs(os.path.dirname(os.path.join(ROOT,path)),exist_ok=True)
    open(os.path.join(ROOT,path),'w',encoding='utf-8').write(html)

T='../'  # from one-level pages to tool root
def tool(anchor,label): return f'<a href="{T}#{anchor}">{label}</a>'

# ---------------- 專欄文章 ----------------
ART_TITLE='買房前先算清楚：把月付、租買與實價放在同一頁'
ART_DESC='介紹房貸／租屋／買房決策工具：房貸寬限期試算、租買損益平衡、六都實價逐筆與預售建案查詢，以及使用時要注意的三件事。'
article_body=f'''<p class="meta">專欄・{ART_DATE}</p>
<h1>{ART_TITLE}</h1>
<p class="lede">看房時最常卡住的問題是「每月繳得起嗎？」。要回答它，通常得開好幾個網頁，數字散在各處，很難對在一起。</p>
<p>「{SITE}」就是把這些步驟收進同一頁，分成四個區塊。</p>

<h2>一、決策試算：先確認付不付得起</h2>
<p>輸入房價、頭期、利率、年限與寬限期，就能同時看到兩個月付：寬限期內只繳利息的金額，以及寬限期結束後的金額。</p>
<p>寬限期有點像信用卡只繳「最低應繳」，當下輕鬆，但本金一塊都沒少，之後月付會往上跳。所以評估負擔，要看的是「寬限後月付」。</p>
<p>同一區還有利率壓力測試、買房總成本清單（契稅、代書、仲介等）、提前還款、租 vs 買損益平衡、六都租屋補助自檢、房地合一稅試算，以及換屋試算（含自住重購退稅）與預售屋付款期程。</p>

<h2>二、行情洞察：這一區貴不貴</h2>
<p>以內政部實價登錄 115S3 季度資料，整理六都 158 個行政區的單價分布。報表上的 p50 就是中位數：把成交單價由低排到高，站在正中間的那一筆。另有預算找區、量價象限、租金報酬與新案價差排行。</p>

<h2>三、案件查詢：同一棟最近賣多少</h2>
<p>收錄 115S2、115S3 兩季六都買賣逐筆 91,727 筆，可用門牌或路段查詢，並彙總同門牌、同路段的中位單價。預售建案共 1,500 個建案，可查簽約申報價。國產署標售與法拍，則整理官方公告的查詢步驟。</p>

<h2>四、清單與諮詢：收成一份摘要</h2>
<p>看房時勾選檢查清單，把試算數字與查到的成交收成一份摘要，複製給家人討論。「情境代碼」可以把同一組參數傳給家人，對方貼上就能還原。</p>

<h2>使用時要注意三件事</h2>
<ol>
<li><b>實價登錄有時間差。</b>申報與登記約晚 1 到 3 個月，查不到最近的成交，不代表沒有成交。</li>
<li><b>成交統計不是估價。</b>行政區中位數混合了不同屋齡、坪數與車位條件，只能當位置參考。</li>
<li><b>試算假設由你決定。</b>房價變化、租金成長、資金報酬率都是情境。建議把房價情境改成 0% 或負值再算一次，如果結論因此翻盤，代表這個決定主要押在房價走勢，而不是居住需求本身。</li>
</ol>
<p>工具不需註冊，輸入的數字只在你的瀏覽器裡計算，不會上傳。</p>
<p><a class="cta" href="{T}">開始使用工具</a>　<a href="{T}guide/">先看使用手冊</a></p>

<h2>資料來源與日期</h2>
<ul>
<li>實價行政區統計：內政部不動產成交案件實際資訊 115S3 季度批次檔，買賣登記期間 115 年 6 月 11 日至 9 月 10 日。</li>
<li>買賣逐筆：同上 115S2＋115S3，登記期間 115 年 3 月 11 日至 9 月 10 日，資料整理於 {ART_DATE}。</li>
<li>預售建案：同上預售屋買賣類，交易日期 115 年 2 月 11 日至 8 月 10 日。</li>
</ul>
<p>完整清單請見<a href="{T}sources/">資料來源與更新時間</a>。</p>
<p class="note"><b>本文不構成投資建議。</b>文中試算與統計僅供參考，實際貸款條件以銀行審核為準，補助與稅務以主管機關最新公告為準。</p>'''
page('articles/housing-tool-intro/index.html',ART_TITLE,ART_DESC,article_body.replace('href="../','href="../../'),ogtype='article',
     jsonld={'@context':'https://schema.org','@type':'Article','headline':ART_TITLE,'description':ART_DESC,'datePublished':ART_ISO,
             'inLanguage':'zh-Hant','image':URL+'assets/og.png','mainEntityOfPage':URL+'articles/housing-tool-intro/',
             'publisher':{'@type':'Organization','name':SITE}})

# ---------------- 專欄列表 ----------------
page('articles/index.html','專欄','房貸、租屋與買房決策的專欄文章。',f'''<h1>專欄</h1>
<p class="lede">把試算與實價資料背後的觀念講清楚。每篇文章都標註資料來源與日期。</p>
<ul class="posts">
<li><a href="housing-tool-intro/"><span>{ART_DATE}・工具介紹</span><b>{ART_TITLE}</b><p>{ART_DESC}</p></a></li>
</ul>''')

# ---------------- 使用手冊 ----------------
groups=[
 ('決策試算','先算付不付得起',[
  ('loan','房貸試算','輸入房價、頭期、利率、年限與寬限期，看寬限期月付、寬限後月付、總利息與月付占收入比例。下方有利率壓力測試與貸款餘額曲線。'),
  ('costs','利率對照','用同一組房價與年限，並排比較青安 3.0、一般房貸與你拿到的自訂利率。'),
  ('total-cost','買房總成本','列出頭期款之外的現金：契稅、印花稅、登記規費、代書費、仲介費、裝潢與搬家。契稅以房屋評定標準價格計算，不是成交價的 6%。'),
  ('prepay','提前還款','輸入每月多還或一次性還款，看省下多少利息、提早幾年還清。'),
  ('rentbuy','租 vs 買','比較整個貸款期間的買房與租屋累計淨成本，找出損益平衡年。可帶入租屋補貼。'),
  ('subsidy','租屋補助','依六都行政區、家庭人數、所得與身分，自檢 2026 年租金補貼資格與每月金額。'),
  ('tax','房地合一稅','依持有年數與自住條件，估算出售時的房地合一稅。'),
  ('move','換屋試算','賣舊買新時，估算舊屋稅額、自住重購可退稅額、賣屋回收現金、新屋頭期與過渡期支出，看資金夠不夠周轉。'),
  ('presale-pay','預售付款','依契約上的訂簽、工程期款與貸款比例，列出每期付款、交屋前現金需求與交屋後月付。'),
 ]),
 ('行情洞察','這一區貴不貴',[
  ('price-sec','實價決策台','選縣市與行政區，看 115S3 單價 p25／p50／p75 與季變化，再輸入物件開價，看它落在該區第幾百分位。'),
  ('budget','預算找區','輸入總預算，先扣除稅費、仲介、裝潢與車位等支出，再比對各行政區中位單價，列出買得起的區並對照捷運路線。'),
  ('ranking','行政區排行','依件數、中位單價或季變化排序六都行政區。'),
  ('loan-stats','房貸條件','看內政部統計的六都「本季新增購屋貸款」平均利率、貸款成數與期數，以及近年利率走勢，可一鍵帶入房貸試算；同頁也有官方房貸負擔率與房價所得比。'),
  ('quadrant','量價象限','比較 115S3 與 115S2 的件數與中位單價變化，把行政區分成四個象限。'),
  ('deals','低估掃描','列出單價明顯低於該區 p25 的逐筆成交，方便追查原因。低於行情常有屋況、持分或增建等理由，請先查證。'),
  ('yield-rank','租金排行','以租金中位數對照買賣中位單價，計算毛租金殖利率。'),
  ('premium','新案價差','比較預售建案與同區中古成交的單價差距。'),
  ('method','資料方法','說明篩選口徑、單價換算與判讀限制。'),
 ]),
 ('案件查詢','同一棟最近賣多少',[
  ('records','逐筆查詢','用門牌或路段關鍵字查兩季買賣逐筆，按「同門牌彙總」或「同路段彙總」看中位單價與最近成交；同門牌彙總另附近 5 年（20 季）各季中位單價走勢圖。'),
  ('presale','預售建案','用建案名稱查簽約申報價、坪數區間與解約筆數，並對照同區中古價差。'),
  ('fnp','國產署標售','查詢國產署標售公告快照，可依開標日期或底價排序；單一建號的房地會換算底價單價，與同區實價對照。投標前請以國產署公告為準。'),
  ('foreclosure','法拍','說明司法院法拍公告的查詢步驟，並可輸入單案底價，與同區實價對照。'),
 ]),
 ('清單與諮詢','收成一份摘要',[
  ('checklist','看房清單','現場逐項勾選，加入查到的實價與建案，產生文字摘要並複製給家人。'),
  ('scenario','情境代碼','把目前所有輸入轉成一段代碼，對方貼上即可還原同一組數字。'),
  ('consult','諮詢','填寫聯絡方式後，透過你的郵件 App 寄出諮詢。按下傳送前不會送出任何資料。'),
  ('newsletter','行情月報','透過你的郵件 App 寄出訂閱信，追蹤指定行政區的行情。'),
 ]),
]
g_cards=''.join(f'<div><b>{n}</b><p>{s}</p></div>' for n,s,_ in groups)
g_body=''
for n,s,items in groups:
    g_body+=f'<h2 id="g-{n}">{n}：{s}</h2>'
    for a,t,d in items:
        g_body+=f'<h3>{tool(a,t)}</h3><p>{d}</p>'
page('guide/index.html','使用手冊','房貸／租屋／買房決策工具的使用手冊：四大區塊、建議使用順序、各功能說明與常見問題。',f'''<h1>使用手冊</h1>
<p class="meta">最後更新：{ART_DATE}</p>
<p class="lede">工具分成四個區塊。由上到下照順序使用，就能從「付不付得起」一路做到「這一間值不值得看」。</p>
<div class="groups">{g_cards}</div>
<h2>建議使用順序</h2>
<ol class="steps">
<li>在{tool('loan','房貸試算')}填入房價、頭期、利率、年限與寬限期，先確認寬限後月付占收入的比例。</li>
<li>到{tool('total-cost','買房總成本')}算頭期款以外的現金，確認存款夠不夠。</li>
<li>用{tool('rentbuy','租 vs 買')}比較租屋與買房的累計成本，並把房價情境改成 0% 再算一次。</li>
<li>到{tool('price-sec','實價決策台')}與{tool('records','逐筆查詢')}，確認目標行政區與同一棟的成交價。</li>
<li>在{tool('checklist','看房清單')}整理成摘要，複製給家人討論。</li>
</ol>
<p class="note"><b>輸入會保留。</b>切換區塊不會重新載入頁面，各區塊會沿用房貸試算的房價、頭期與年限。關閉分頁後數字不會保存，需要保留請用「情境代碼」。</p>
{g_body}
<h2>常見問題</h2>
<h3>為什麼查不到上個月的成交？</h3>
<p>實價登錄申報與登記約晚 1 到 3 個月，而且本站依季度批次檔整理。更新範圍請見<a href="../sources/">資料來源與更新時間</a>。</p>
<h3>行政區中位數可以當成這間房的行情嗎？</h3>
<p>不行。中位數混合了不同屋齡、坪數、樓層與車位條件，只能當位置參考。比較單一物件，請用同門牌或同路段彙總，並注意是否含車位。</p>
<h3>逐筆查詢的「特殊交易」是什麼？</h3>
<p>備註提及親友等特殊關係、急買急賣、瑕疵物件、債務抵償等情形的成交。這類價格通常不反映一般市場，選「排除備註可辨識特殊交易」即可剔除。</p>
<h3>輸入的收入與房價會被上傳嗎？</h3>
<p>不會。所有試算都在你的瀏覽器裡完成。只有在你主動使用「諮詢」或「行情月報」，並在郵件 App 按下傳送時，信件內容才會寄出。詳見<a href="../privacy/">隱私權政策</a>。</p>
<h3>試算結果可以當成銀行核貸結果嗎？</h3>
<p>不行。實際利率、成數與寬限期依銀行審核與擔保品而定，請以銀行正式報價為準。</p>''',narrow=False)

# ---------------- 資料來源與更新時間 ----------------
SRC=[
 ('實價決策台、行政區排行、量價象限、租金排行',f'內政部不動產成交案件實際資訊 {M["cur"]} 季度批次檔（買賣、租賃）',f'買賣登記 {slash_range(*period(M["cur"]))}；租賃訂約 {slash_range(*period(M["cur"],"early"))}',f'{BUILT} 整理'),
 ('逐筆查詢、低估掃描',f'內政部 {M["prev"]}＋{M["cur"]} 季度批次檔（買賣），六都 {M["records"]:,} 筆',f'買賣登記 {slash_range(period(M["prev"])[0],period(M["cur"])[1])}',f'{BUILT} 整理'),
 ('同門牌長期走勢',f'內政部 {M["history_from"]}–{M["history_to"]} 季度批次檔（買賣），{M["history_addresses"]:,} 個門牌',f'買賣登記 {slash_range(period(M["history_from"])[0],period(M["history_to"])[1])}',f'{BUILT} 整理'),
 ('預售建案、新案價差',f'內政部 {M["prev"]}＋{M["cur"]} 季度批次檔（預售屋買賣），{M["presale_projects"]:,} 個建案',f'交易日期 {slash_range(period(M["prev"],"early")[0],period(M["cur"],"early")[1])}',f'{BUILT} 整理'),
 ('房貸條件',f'內政部不動產資訊平台住宅統計（E3030）：本季新增購置住宅貸款平均利率、成數、期數',f'{ML["periods"][0]}–{ML["periods"][-1]}（季）',f'{ML["downloaded"].replace("-","/")} 下載'),
 ('房價負擔能力',f'內政部不動產資訊平台「房價負擔能力統計」季報（E1050）：房貸負擔率、房價所得比',f'{AF["periods"][0]}–{AF["periods"][-1]}（季）',f'{AF["downloaded"].replace("-","/")} 下載'),
 ('國產署標售','財政部國有財產署標售公告（政府資料開放平臺「國有非公用財產標售不動產資訊」）','144 列不動產標示','2026/12/14 22:14 快照'),
 ('法拍','司法院法拍公告查詢系統（本站不轉載案件，只提供查詢步驟）','以法院公告為準','2026/12/14 核對資料集現況'),
 ('利率對照','財政部國庫署青安 3.0 貸款原則；中央銀行公布之五大銀行新承做購屋貸款加權平均利率（中央社 2026/11/20 報導）','10 月五大銀行利率','2026/12 查證'),
 ('租屋補助自檢','內政部國土管理署 115 年度中央擴大租金補貼作業規定（115/01/09 修正、115/01/01 生效）','受理至 2026/12/31 17:00','2026/12 查證'),
 ('買房總成本','契稅條例、印花稅法、土地登記規則','現行稅率','2026/12 查證'),
 ('房地合一稅','所得稅法房地合一稅 2.0（2021/07/01 施行）','現行稅率','2026/12 查證'),
 ('換屋重購退稅','所得稅法第 14 條之 8、土地稅法第 35 條（全國法規資料庫）','現行條文','2026/12/27 查證'),
 ('預算找區捷運路線','臺北捷運、新北捷運、桃園機場捷運、臺中捷運、高雄捷運與輕軌官方路網資訊','現行路網','2026/12 查證'),
]
rows=''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>' for a,b,c,d in SRC)
page('sources/index.html','資料來源與更新時間','房貸／租屋／買房決策工具各功能的資料來源、資料期間與本站更新時間。',f'''<h1>資料來源與更新時間</h1>
<p class="meta">最後更新：{ART_DATE}</p>
<p class="lede">每個功能用的資料、涵蓋期間與本站整理時間都列在下表。官方資料有更新、更正或停標時，以官方公告為準。</p>
<div class="scroll"><table class="stack"><thead><tr><th>功能</th><th>資料來源</th><th>資料期間</th><th>本站更新</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>更新頻率</h2>
<ul>
<li><b>實價登錄：</b>內政部每月 1、11、21 日公布批次資料，季度批次檔於每季結束後提供。本站以季度批次檔為主，每季重新下載並整理。</li>
<li><b>國產署標售：</b>為擷取當時的快照，不是即時連線。停標、更正與新批次請以國產署標售公告系統為準。</li>
<li><b>利率、補助與稅制：</b>政策有變動時更新，頁面上會標示查證年月。</li>
</ul>
<h2>使用口徑</h2>
<ul>
<li>買賣統計只計交易標的含「房地」且官方單價大於 0 的案件，不含純土地與純車位。</li>
<li>單價採官方「單價元平方公尺」乘以 3.30579 再除以 10,000，換算為萬元／坪。坪數為建物移轉面積，含公設。</li>
<li>「特殊交易」依備註文字判定，例如親友等特殊關係、急買急賣、瑕疵物件、債務抵償。備註未寫明者仍可能存在。</li>
<li>行政區百分位為成交統計，不是不動產估價，也不做房價預測。</li>
</ul>
<h2>授權</h2>
<p>實價登錄資料來源為內政部不動產成交案件實際資訊資料供應系統，依<a href="https://data.gov.tw/license">政府資料開放授權條款第 1 版</a>使用。國產署與司法院資料之權利屬各該機關。</p>
<p>官方查詢：<a href="https://lvr.land.moi.gov.tw/jsp/link.jsp">內政部不動產交易實價查詢服務網</a>、<a href="https://esvc.fnp.gov.tw/CFT">國產署標售公告系統</a>。</p>''',narrow=False)

# ---------------- 隱私權政策 ----------------
page('privacy/index.html','隱私權政策',f'{SITE}的隱私權政策：收集哪些資料、用途、第三方服務與刪除方式。',f'''<h1>隱私權政策</h1>
<p class="meta">最後更新：{TODAY}</p>
<p>{SITE}（{URL}，以下稱本網站）重視你的隱私。本政策說明本網站收集哪些資料、用途、保存方式，以及你可以如何要求刪除。</p>
<h2>一、不登入也能使用，試算不上傳</h2>
<ul>
<li>本網站沒有會員系統，使用任何功能都不需要提供個人資料。</li>
<li>你輸入的房價、頭期、收入、租金等數字，只在你的瀏覽器裡計算，不會傳到本網站或任何第三方。</li>
<li>本網站不使用 Cookie，也不在你的瀏覽器儲存資料（localStorage、IndexedDB）。關閉分頁後，輸入的數字即消失。</li>
<li>「情境代碼」是在你的瀏覽器裡把輸入轉成一段文字，只有你自己複製並傳給他人時才會被看到。</li>
</ul>
<h2>二、你主動寄出的資料</h2>
<p>「諮詢」與「行情月報」兩項功能沒有後端系統。按下按鈕後，會開啟你的郵件 App，預填寄到站方信箱 {MAIL} 的信件；你在郵件 App 按下傳送，資料才會寄出。</p>
<ul>
<li><b>諮詢：</b>姓名、電話或 LINE ID、諮詢項目、區域，以及你當時的試算情境摘要。只用於回覆該次諮詢，資料由站方接收，不會直接送交銀行或仲介。</li>
<li><b>行情月報：</b>你的 Email 與追蹤的行政區。只用於寄送月報，隨時可回信退訂。</li>
<li>以上資料不會出售、出租或提供給第三方作行銷用途。如需查詢或刪除你寄出的資料，請寄信到 {MAIL}。</li>
</ul>
<h2>三、第三方服務</h2>
<ul>
<li>網站架設於 GitHub Pages。GitHub 可能為了維護安全，記錄造訪者的網路位址等連線資訊，依 GitHub 隱私權聲明處理。</li>
<li>網頁載入 Google Fonts 字型，你的瀏覽器會連線到 Google 下載字型檔。</li>
<li>本網站目前沒有安裝流量統計或廣告程式。頁面上的「廣告版位預留區」只是版面保留，不會載入廣告。日後如有加入，會先更新本政策。</li>
<li>頁面上的外部連結（例如內政部、國產署、司法院網站）由各網站自行處理隱私。</li>
</ul>
<h2>四、資料安全</h2>
<ul>
<li>網站全程使用 HTTPS 連線。</li>
<li>寄出的信件由你使用的郵件服務傳送，傳送前請確認收件人為 {MAIL}。</li>
</ul>
<h2>五、政策修訂</h2>
<p>本政策如有修訂，會更新於本頁並註明最後更新日期。</p>''')

# ---------------- 服務條款與著作權 ----------------
page('terms/index.html','服務條款與著作權',f'{SITE}的服務條款與著作權聲明。',f'''<h1>服務條款與著作權</h1>
<p class="meta">最後更新：{TODAY}</p>
<p>使用{SITE}（{URL}，以下稱本網站）即表示你已閱讀、了解並同意以下條款。若不同意，請停止使用本網站。</p>
<ul class="toc"><li><a href="#ip">一、著作權聲明</a></li><li><a href="#ban">二、禁止行為</a></li><li><a href="#svc">三、服務內容</a></li><li><a href="#dis">四、免責</a></li><li><a href="#pri">五、隱私權</a></li><li><a href="#contact">六、聯絡與授權</a></li><li><a href="#rev">七、條款修訂</a></li><li><a href="#law">八、準據法與管轄</a></li></ul>
<h2 id="ip">一、著作權聲明</h2>
<p>本網站之整體設計、版面、功能流程、試算模型與呈現方式、資料整理方法、程式碼、文字說明（含使用手冊與專欄文章）與圖表樣式，均為本網站作者原創，受中華民國著作權法及國際著作權公約保護。未經作者書面授權，禁止以任何形式複製、轉載、改作、散布、重製或作為商業用途。違者將依法追究民事及刑事責任。</p>
<p>本網站引用之實價登錄、標售與法拍等資料，其權利屬於各資料提供機關（內政部、財政部國有財產署、司法院等）。實價登錄資料依政府資料開放授權條款第 1 版使用，詳見<a href="../sources/">資料來源與更新時間</a>。</p>
<p>你透過本網站產生的試算摘要與情境代碼，可供本人與家人討論使用。引用本網站內容時，請註明出處「{SITE}」與原始資料來源。</p>
<h2 id="ban">二、禁止行為</h2>
<p>未經作者書面授權，使用者不得：</p>
<ul>
<li>複製、模仿或抄襲本網站的介面設計、功能架構、試算模型或文字內容，建立相同或近似的網站、App 或服務。</li>
<li>將本網站內容、整理後的資料檔或試算結果轉售、出租或用於收費服務。</li>
<li>以程式或爬蟲大量擷取本網站內容，或干擾網站運作。</li>
<li>移除、遮蓋或竄改本網站內容上的著作權或來源標示。</li>
<li>冒用本網站名義招攬貸款、仲介或投資。</li>
</ul>
<h2 id="svc">三、服務內容</h2>
<p>本網站是房貸、租屋與買房決策的試算與資料整理工具，實價資料依季度批次檔整理，不是即時資料。各項功能說明請見<a href="../guide/">使用手冊</a>。作者得視需要調整、暫停或終止部分功能。</p>
<h2 id="dis">四、免責</h2>
<p>本網站所有內容僅供試算與教育參考，不構成投資、貸款或稅務建議，也不是不動產估價。試算結果依你輸入的假設與既定公式計算，資料可能有延遲、遺漏或錯誤。在法律允許的最大範圍內，因使用或無法使用本網站所生之任何損失，作者不負賠償責任。完整內容見<a href="../disclaimer/">免責聲明</a>。</p>
<h2 id="pri">五、隱私權</h2>
<p>試算在你的瀏覽器裡完成，不會上傳。你主動寄出的諮詢與訂閱資料，處理方式見<a href="../privacy/">隱私權政策</a>。</p>
<h2 id="contact">六、聯絡與授權</h2>
<p>如需引用本網站內容、合作或取得授權，請先寄信到 {MAIL} 並取得書面同意。檢舉抄襲、侵權或冒名，也歡迎告知。</p>
<h2 id="rev">七、條款修訂</h2>
<p>條款如有修訂，會更新於本頁並註明最後更新日期。修訂後繼續使用本網站，視為同意修訂後的條款。</p>
<h2 id="law">八、準據法與管轄</h2>
<p>本條款之解釋與適用，以中華民國法律為準據法；因本條款所生之爭議，雙方同意以臺灣臺北地方法院為第一審管轄法院。</p>''')

# ---------------- 免責聲明 ----------------
page('disclaimer/index.html','免責聲明',f'{SITE}的免責聲明。',f'''<h1>免責聲明</h1>
<p class="meta">最後更新：{ART_DATE}</p>
<p>本網站所有內容僅供試算與教育參考，不構成任何投資、貸款或稅務建議，也不是不動產估價。買房、租屋與貸款決定，請依自身狀況獨立判斷並自負風險。</p>
<h2>一、試算</h2>
<ul>
<li>房貸、租買、提前還款、總成本與稅額等試算，依你輸入的數字與既定公式計算，屬一般性估算。</li>
<li>實際利率、成數、寬限期與核貸結果，依銀行審核與擔保品而定，請以銀行正式報價為準。</li>
<li>房價變化、租金成長與資金報酬率是情境假設，本網站不做房價預測。</li>
</ul>
<h2>二、資料</h2>
<ul>
<li>實價登錄資料來自內政部季度批次檔，申報與登記約晚 1 到 3 個月，可能有延遲、遺漏、更正或錯誤。</li>
<li>行政區百分位與同門牌、同路段彙總是成交統計，混合不同屋齡、坪數與車位條件，不具估價效力。</li>
<li>「特殊交易」「瑕疵」「凶宅」等標示依備註文字判定。備註提及不等於定性，可能只是瑕疵擔保除外條款，請讀原文並向屋主、仲介與主管機關查證。</li>
<li>國產署標售為快照資料，停標、更正與開標結果以國產署公告為準；法拍案件以法院公告為準。</li>
</ul>
<h2>三、補助與稅務</h2>
<p>租屋補助自檢與房地合一稅、契稅等試算，依頁面標示的法規版本整理。資格與金額以主管機關審核為準，稅額以稅捐機關核定為準。</p>
<h2>四、責任</h2>
<p>本網站不對任何人依據本網站內容所做的決定及其結果負責。</p>''')

# ---------------- 防詐騙聲明 ----------------
page('anti-fraud/index.html','防詐騙聲明',f'{SITE}的防詐騙聲明：官方管道、本站不會做的事與遇到可疑情況的處理方式。',f'''<h1>防詐騙聲明</h1>
<p class="meta">最後更新：{TODAY}</p>
<p>{SITE}是試算與資料整理工具，不代辦貸款、不保證核貸、不經手任何款項。凡是以本網站名義要求你先匯款、繳交代辦費或提供帳戶密碼的，都是冒名詐騙。</p>
<h2>一、本站絕對不會做的事</h2>
<ul>
<li>不會用電話、LINE、Telegram 或社群私訊，主動邀請你辦理貸款、投資房產或加入群組。</li>
<li>不會要求你先匯款、繳保證金、代辦費或「解凍費」，才能核貸或領取補助。</li>
<li>不會要求你提供網路銀行帳密、提款卡、存摺、身分證正本或證券帳戶密碼。</li>
<li>不會保證核貸、保證利率，或保證房價上漲、物件「一定撿到便宜」。</li>
<li>租屋補助由政府審核發放，申請不需要付費給任何人，本站也不代收補助款。</li>
</ul>
<h2>二、常見的冒名手法</h2>
<ul>
<li><b>假代辦貸款：</b>自稱可「包過件、低利率」，要求先付手續費或提供存摺、提款卡。</li>
<li><b>假補助通知：</b>以「租金補貼加碼」「補助即將失效」為由，傳連結要你輸入帳戶資料。</li>
<li><b>拿本站畫面當證據：</b>截取低估掃描或排行畫面，宣稱是「內部低價物件」要你先付訂金。本站畫面是公開資料的統計，不是任何人推薦或經手的物件。</li>
<li><b>仿冒網址：</b>使用和本站相似的網址，要你輸入個人資料。</li>
</ul>
<h2>三、如何辨認官方</h2>
<ul>
<li>官方網址只有 {URL}（及其底下的頁面）。請自行在瀏覽器輸入網址，不要點來路不明的連結。</li>
<li>官方信箱只有 {MAIL}。本站寄出的信不會要求匯款或索取密碼。</li>
<li>本站沒有任何業務人員，也沒有授權任何人以本站名義招攬貸款、仲介或投資。</li>
</ul>
<h2>四、遇到可疑情況怎麼辦</h2>
<ul>
<li>撥打 165 反詐騙諮詢專線，或到 165 全民防騙網查詢與通報。</li>
<li>已經匯款或交出帳戶資料：立刻撥 165 或 110 報案，並聯絡銀行凍結帳戶。</li>
<li>看到冒用本站名義的帳號、廣告或網站：使用該平台的檢舉功能，也歡迎寄信到 {MAIL} 告知。</li>
</ul>
<p>本站內容僅供試算與教育參考，不構成任何投資建議。詳見<a href="../disclaimer/">免責聲明</a>與<a href="../terms/">服務條款</a>。</p>''')
# ---------------- sitemap／robots／CNAME ----------------
urls=[URL]+SITEMAP
open(os.path.join(ROOT,'sitemap.xml'),'w',encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    +''.join(f'<url><loc>{u}</loc></url>\n' for u in urls)+'</urlset>\n')
open(os.path.join(ROOT,'robots.txt'),'w',encoding='utf-8').write(f'User-agent: *\nAllow: /\nSitemap: {URL}sitemap.xml\n')
open(os.path.join(ROOT,'CNAME'),'w',encoding='utf-8').write(DOMAIN+'\n')
print('ok',len(urls),'urls')
