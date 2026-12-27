#!/usr/bin/env python3
"""內政部「房價負擔能力統計」季報 PDF → assets/moi-afford.json

用法：python3 scripts/build_moi_affordability.py data/moi assets --downloaded 2026-12-27

- 讀 data/moi/E1050/*.pdf（以 pdftotext -layout 解析第 2 頁統計表），只取官方原值。
- 107Q3-4 一份含兩季（表1＝107Q3、表2＝107Q4）。
- 檢查：PDF 的 SHA-256 等於 manifest.json；每季全國與六都都有值；
  官方「季變動值」等於本季減上季（容許 0.015 的進位誤差）。任何一項不符就中止。
"""
import argparse, hashlib, json, os, re, subprocess, sys

SIX = ['全國', '臺北市', '新北市', '桃園市', '臺中市', '臺南市', '高雄市']
ROW = re.compile(r'^\s*(全國|[\u4e00-\u9fff]{2}[市縣])(\*?)\s+'
                 r'(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+'
                 r'(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s*$', re.M)
FIELDS = ['burden', 'burden_qoq', 'burden_yoy', 'pir', 'pir_qoq', 'pir_yoy']


def parse(path):
    text = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True,
                          text=True, check=True).stdout
    rows = ROW.findall(text)
    return [(r[0], r[1] == '*', [float(x) for x in r[2:]]) for r in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('moi_dir')
    ap.add_argument('out_dir')
    ap.add_argument('--downloaded', required=True)
    a = ap.parse_args()

    src = os.path.join(a.moi_dir, 'E1050')
    manifest = json.load(open(os.path.join(a.moi_dir, 'manifest.json'), encoding='utf-8'))
    sha = {os.path.basename(f['file']): f['sha256'] for f in manifest['files'] if 'E1050' in f['file']}
    names = sorted(n for n in os.listdir(src) if n.endswith('.pdf'))
    if not names:
        sys.exit('找不到 PDF')

    quarters = {}
    for n in names:
        p = os.path.join(src, n)
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if sha.get(n) != h:
            sys.exit(f'雜湊與 manifest 不符：{n}')
        tag = n.split('_')[0]
        rows = parse(p)
        if tag == '107Q3-4':
            k = len(rows) // 2
            parts = [('107Q3', rows[:k]), ('107Q4', rows[k:])]
        else:
            parts = [(tag, rows)]
        for q, rs in parts:
            if not re.fullmatch(r'\d{3}Q[1-4]', q):
                sys.exit(f'無法辨識期別：{n}')
            d = {c: (star, v) for c, star, v in rs}
            missing = [c for c in SIX if c not in d]
            if missing:
                sys.exit(f'{q} 缺 {missing}（{n}）')
            if len(d) != len(rs):
                sys.exit(f'{q} 有重複縣市（{n}）')
            quarters[q] = d

    periods = sorted(quarters, key=lambda q: (int(q[:3]), int(q[4])))
    # 期別必須連續
    for x, y in zip(periods, periods[1:]):
        yx, qx = int(x[:3]), int(x[4])
        exp = f'{yx:03d}Q{qx + 1}' if qx < 4 else f'{yx + 1:03d}Q1'
        if y != exp:
            sys.exit(f'期別不連續：{x} → {y}')
    # 季變動值與前季差值一致
    for x, y in zip(periods, periods[1:]):
        for c in SIX:
            for i, j in ((0, 1), (3, 4)):
                diff = round(quarters[y][c][1][i] - quarters[x][c][1][i], 2)
                if abs(diff - quarters[y][c][1][j]) > 0.015:
                    sys.exit(f'{y} {c} {FIELDS[j]} 官方 {quarters[y][c][1][j]}，差值 {diff}')

    latest = periods[-1]
    out = {
        'source': '內政部不動產資訊平台「房價負擔能力統計」季報',
        'url': 'https://pip.moi.gov.tw/Publicize/Info/E1050',
        'downloaded': a.downloaded,
        'method': '房貸負擔率＝中位數住宅價格貸款月攤還額 ÷ 中位數月家戶可支配所得（20 年期本利均等攤還、貸款七成、五大銀行新承做購屋貸款利率）；房價所得比＝中位數住宅價格 ÷ 中位數家戶年可支配所得。108Q4 以前報告稱「貸款負擔率」。',
        'periods': periods,
        'series': {
            'burden': {c: [quarters[q][c][1][0] for q in periods] for c in SIX},
            'pir': {c: [quarters[q][c][1][3] for q in periods] for c in SIX},
        },
        'change': {c: dict(zip(FIELDS[1:3] + FIELDS[4:], [quarters[latest][c][1][i] for i in (1, 2, 4, 5)])) for c in SIX},
        'latest_all': [dict(city=c, small_sample=s, **dict(zip(FIELDS, v)))
                       for c, (s, v) in quarters[latest].items()],
    }
    os.makedirs(a.out_dir, exist_ok=True)
    dst = os.path.join(a.out_dir, 'moi-afford.json')
    with open(dst, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'periods {periods[0]}–{latest} ({len(periods)})，{latest} 共 {len(out["latest_all"])} 縣市，'
          f'{os.path.getsize(dst):,} bytes')


if __name__ == '__main__':
    main()
