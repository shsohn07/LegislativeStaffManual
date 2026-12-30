#!/usr/bin/env python3
"""보좌진 채용 알림 자료(data/recruit.json)를 새로 만든다.

국회 누리집 「의원실채용」 게시판의 첫 30건을 한 번 읽어서
[번호, 제목, 접수 시작일, 접수 마감일, 담당부서, 작성일, 글 번호(nttId)] 줄로 적는다.
읽지 못했거나 줄이 너무 적으면 파일을 건드리지 않고 실패로 끝낸다.
"""
import html, json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

URL = 'https://www.assembly.go.kr/portal/bbs/B0000038/list.do?menuNo=600097&pageUnit=30&pageIndex=1'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'recruit.json')
KEEP = 20          # 화면에 싣는 건수
STALE_HOURS = 3    # 목록이 그대로여도 이 시간이 지나면 확인 시각을 새로 적는다


def fetch(url):
    last = None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
                'Accept-Language': 'ko-KR,ko;q=0.9'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:      # 잠깐 쉬었다가 다시
            last = e
            time.sleep(5 * (i + 1))
    raise SystemExit('게시판을 읽지 못했습니다: %r' % (last,))


def text(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def parse(page):
    rows = []
    for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', page, flags=re.S | re.I):
        tds = re.findall(r'<td\b[^>]*>(.*?)</td>', tr, flags=re.S | re.I)
        if len(tds) < 6:
            continue
        no = text(tds[0])
        per = re.search(r'(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})', text(tds[3]))
        ntt = re.search(r'nttId=(\d+)', tds[2])
        a = re.search(r'<a\b[^>]*>(.*?)</a>', tds[2], flags=re.S | re.I)
        day = re.search(r'\d{4}-\d{2}-\d{2}', text(tds[5]))
        if not (no.isdigit() and per and ntt and a and day):
            continue
        title = text(a.group(1))
        if not title:
            continue
        rows.append([int(no), title, per.group(1), per.group(2), text(tds[4]), day.group(0), ntt.group(1)])
    rows.sort(key=lambda r: -r[0])
    return rows


def main():
    rows = parse(fetch(URL))
    if len(rows) < 10:
        raise SystemExit('읽은 공고가 %d건뿐이라 파일을 바꾸지 않습니다(게시판 모양이 바뀌었을 수 있습니다).' % len(rows))
    now = datetime.now(timezone(timedelta(hours=9)))
    new = {'asof': now.strftime('%Y-%m-%d %H:%M'), 'total': rows[0][0], 'rows': rows[:KEEP]}
    try:
        old = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        old = {}
    same = old.get('rows') == new['rows'] and old.get('total') == new['total']
    if same:
        try:
            age = now - datetime.strptime(old['asof'], '%Y-%m-%d %H:%M').replace(tzinfo=now.tzinfo)
        except Exception:
            age = timedelta(days=1)
        if age < timedelta(hours=STALE_HOURS):
            print('바뀐 공고 없음, 확인 시각도 아직 새것(%s)' % old.get('asof'))
            return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, separators=(',', ':'))
    print('%s 기준 %d건 저장(%s)' % (new['asof'], len(new['rows']), '공고는 그대로' if same else '공고 바뀜'))


if __name__ == '__main__':
    main()
