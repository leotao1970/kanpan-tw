#!/usr/bin/env python3
# 台股实时行情：TWSE mis -> data.json
import json, sys, datetime, urllib.request

CODES = [('2330','tse'),('2454','tse'),('2303','tse'),('3711','tse'),('5347','otc'),('3034','tse'),
         ('2317','tse'),('2382','tse'),('3231','tse'),('2357','tse'),('2356','tse'),('2324','tse'),
         ('2881','tse'),('2882','tse'),('2891','tse'),('2886','tse'),('2884','tse'),('2892','tse'),
         ('2603','tse'),('2609','tse'),('2615','tse'),('2610','tse'),('2618','tse'),
         ('1301','tse'),('1303','tse'),('1326','tse'),('6505','tse'),
         ('2412','tse'),('3045','tse'),('4904','tse'),
         ('1216','tse'),('1210','tse'),('2912','tse'),('1227','tse'),
         ('2002','tse'),('2027','tse'),('2015','tse')]
IDX = ['tse_t00','otc_o00','tse_t13','tse_t17']
URL = 'https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=%s&json=1&delay=0'

def q(chans):
    req = urllib.request.Request(URL % '|'.join(chans),
        headers={'User-Agent':'Mozilla/5.0','Referer':'https://mis.twse.com.tw/stock/index.jsp'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8','ignore')).get('msgArray', [])

def num(x):
    try: return float(x)
    except Exception: return None

def main(out):
    stocks = {}
    for i in range(0, len(CODES), 20):
        for m in q(['%s_%s.tw' % (ex, c) for c, ex in CODES[i:i+20]]):
            c, z, y = m.get('c'), num(m.get('z')) or num(m.get('pz')), num(m.get('y'))
            if not c or z is None or not y: continue
            v = num(m.get('v'))
            stocks[c] = {'c':c,'n':m.get('n'),'z':z,'y':y,'o':num(m.get('o')),'h':num(m.get('h')),
                         'l':num(m.get('l')),'v':v,'amt':round(v*z*1000/1e8,2) if v else None,
                         't':m.get('%') or m.get('t')}
    idx = {}
    for m in q(['%s.tw' % x for x in IDX]):
        c, z, y = m.get('c'), num(m.get('z')), num(m.get('y'))
        if c and z and y:
            idx[c] = {'n':m.get('n'),'z':z,'y':y,'o':num(m.get('o')),'h':num(m.get('h')),'l':num(m.get('l'))}
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)
    data = {'generated_at': now.strftime('%Y-%m-%d %H:%M:%S'), 'tz':'Asia/Taipei',
            'source':'TWSE mis', 'stocks':stocks, 'indices':idx}
    with open(out,'w',encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',',':'))
    print('stocks', len(stocks), 'indices', len(idx), data['generated_at'])

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'data.json')
