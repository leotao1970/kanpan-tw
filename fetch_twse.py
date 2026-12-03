#!/usr/bin/env python3
# 台股全市场行情：上市(TWSE mis 分批) + 上柜(TPEx OpenAPI) + 4 指数 → data.json（stocks 数组）
# 代码清单：tse_codes.json → /tmp 缓存 → TWSE OpenAPI → 扫 mis
import json, os, sys, urllib.request, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://mis.twse.com.tw/stock/index.jsp'}
IDX = [('t00', 'tse', '加权'), ('o00', 'otc', '柜买'), ('t13', 'tse', '电子类'), ('t17', 'tse', '金融保险')]


def fetch(url, timeout=25, headers=None):
    req = urllib.request.Request(url, headers=headers or UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'ignore')


def num(x):
    try:
        return float(x)
    except Exception:
        return None


def mis(chans):
    url = 'https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=' + '|'.join(chans) + '&json=1&delay=0'
    try:
        return json.loads(fetch(url)).get('msgArray', [])
    except Exception:
        return []


def load_codes():
    for p in (os.path.join(HERE, 'tse_codes.json'), '/tmp/tse_codes.json'):
        if os.path.exists(p):
            try:
                d = json.load(open(p, encoding='utf-8'))
                if len(d) > 500:
                    return [(c, n) for c, n in d.items()]
            except Exception:
                pass
    out = {}
    try:
        raw = json.loads(fetch('https://openapi.twse.com.tw/v1/opendata/t187ap03_L', timeout=15,
                               headers={'User-Agent': 'Mozilla/5.0'}))
        for r in raw:
            c = str(r.get('公司代號') or '').strip()
            n = str(r.get('公司簡稱') or '').strip()
            if len(c) == 4 and c.isdigit() and n:
                out[c] = n
        print('openapi codes', len(out), flush=True)
    except Exception as e:
        print('openapi codes fail', str(e)[:50], flush=True)
    if len(out) > 500:
        try:
            json.dump(out, open('/tmp/tse_codes.json', 'w', encoding='utf-8'), ensure_ascii=False)
        except Exception:
            pass
        return [(c, n) for c, n in out.items()]
    codes = [str(i) for i in range(1101, 9999)]
    for i in range(0, len(codes), 60):
        part = codes[i:i + 60]
        if i % 600 == 0:
            print('scan', i, len(out), flush=True)
        for m in mis(['tse_%s.tw' % c for c in part]):
            c, n = m.get('c'), m.get('n')
            if c and n and len(c) == 4 and c.isdigit():
                out[c] = n
    try:
        json.dump(out, open('/tmp/tse_codes.json', 'w', encoding='utf-8'), ensure_ascii=False)
    except Exception:
        pass
    return [(c, n) for c, n in out.items()]


def main(out):
    errors = []
    stocks = []
    codes = load_codes()
    for i in range(0, len(codes), 50):
        part = codes[i:i + 50]
        for m in mis(['tse_%s.tw' % c for c, _ in part]):
            c = m.get('c')
            z = num(m.get('z')) or num(m.get('pz'))
            y = num(m.get('y'))
            if not c or z is None or not y:
                continue
            v = num(m.get('v')) or 0
            h, l = num(m.get('h')), num(m.get('l'))
            stocks.append({
                'c': c, 'n': m.get('n') or dict(part).get(c, ''), 'z': z, 'y': y, 'o': num(m.get('o')),
                'v': int(v), 'amt': round(v * z * 1000 / 1e8, 3),
                'chg': round((z / y - 1) * 100, 2),
                'amp': round((h - l) / y * 100, 2) if (h and l) else None,
                'mkt': 'TSE',
            })
    try:
        raw = json.loads(fetch('https://www.tpex.org.tw/openapi/v1/tpex_mainboard_quotes', timeout=30,
                               headers={'User-Agent': 'Mozilla/5.0'}))
        n0 = len(stocks)
        for r in raw:
            c = (r.get('SecuritiesCompanyCode') or '').strip()
            z = num(r.get('Close'))
            chgv = num(str(r.get('Change')).replace(',', ''))
            if not c or z is None:
                continue
            v = num(r.get('TradingShares')) or 0
            amt = num(r.get('TransactionAmount')) or 0
            prev = z - chgv if chgv is not None else None
            stocks.append({
                'c': c, 'n': (r.get('CompanyName') or '').strip(), 'z': z,
                'y': round(prev, 2) if prev else None,
                'o': num(r.get('Open')), 'v': int(v / 1000),
                'amt': round(amt / 1e8, 3),
                'chg': round(chgv / prev * 100, 2) if (chgv is not None and prev) else None,
                'amp': round((num(r.get('High')) - num(r.get('Low'))) / prev * 100, 2) if (prev and num(r.get('High')) and num(r.get('Low'))) else None,
                'mkt': 'OTC',
            })
        if len(stocks) == n0:
            errors.append('otc_empty')
    except Exception as e:
        errors.append('otc_fail:' + str(e)[:60])
    idx = {}
    for m in mis(['%s_%s.tw' % (ex, c) for c, ex, _ in IDX]):
        c, z, y = m.get('c'), num(m.get('z')), num(m.get('y'))
        if c and z and y:
            idx[c] = {'n': m.get('n'), 'z': z, 'y': y, 'o': num(m.get('o')), 'h': num(m.get('h')), 'l': num(m.get('l'))}
    tw = datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    tse = sum(1 for s in stocks if s['mkt'] == 'TSE')
    data = {'generated_at': tw.strftime('%Y-%m-%d %H:%M:%S'), 'tz': 'Asia/Taipei',
            'source': 'TWSE mis + TPEx OpenAPI', 'indices': idx, 'stocks': stocks,
            'counts': {'tse': tse, 'otc': len(stocks) - tse, 'total': len(stocks)}, 'errors': errors}
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print('total', len(stocks), 'tse', tse, 'otc', len(stocks) - tse, 'idx', len(idx), 'err', errors, 'at', data['generated_at'])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'data.json'))
