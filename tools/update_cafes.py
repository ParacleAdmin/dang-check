#!/usr/bin/env python3
"""당류 체크: 카페 5곳 공식 영양정보를 다시 모아 products.json을 만든다.

사용법: python3 update_cafes.py <기존 products.json> <새 products.json>
- 브랜드별로 새로 모은 개수가 기존의 절반보다 적으면(사이트 오류 의심) 그 브랜드는 기존 값을 유지한다.
- 마지막 줄에 JSON 요약을 출력한다.
"""
import html, json, re, subprocess, sys, time, datetime, collections

TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d')


def curl(url, data=None, tries=4):
    for _ in range(tries):
        cmd = ['curl', '-s', '-m', '30', url]
        if data:
            cmd += ['--data', data]
        out = subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'replace')
        if out.strip():
            return out
        time.sleep(2)
    return ''


def f(v):
    if v is None or v == '':
        return None
    try:
        x = float(str(v).replace(',', ''))
    except ValueError:
        return None
    return int(x) if x == int(x) else round(x, 1)


def rec(b, k, n, s, sg, cb, kc, cf, pr, ft, sat, na, src):
    if f(sg) is None:
        return None
    return {'b': b, 'k': k, 'n': n.strip(), 's': s, 'sg': f(sg), 'cb': f(cb), 'kc': f(kc),
            'cf': f(cf) if k == 'd' else None, 'pr': f(pr), 'ft': f(ft), 'sat': f(sat), 'na': f(na),
            'src': src, 'vd': TODAY}


def starbucks():
    out, seen = [], set()
    drink = ['W0000003', 'W0000004', 'W0000005', 'W0000053', 'W0000060', 'W0000061', 'W0000062',
             'W0000075', 'W0000171', 'W0000422']
    food = ['W0000013', 'W0000032', 'W0000033', 'W0000055', 'W0000056', 'W0000064']
    for code in drink + food + ['W0000347']:
        try:
            lst = json.loads(curl(f'https://www.starbucks.co.kr/upload/json/menu/{code}.js'))['list']
        except Exception:
            continue
        for x in lst:
            if x['product_CD'] in seen:
                continue
            seen.add(x['product_CD'])
            k = 'f' if code in food else 'd'
            if code == 'W0000347':
                k = 'd' if (f(x['caffeine']) or 0) > 0 or re.search(r'라떼|티|음료|커피|블렌디드|프라푸치노|주스|에이드|브루', x['product_NM']) else 'f'
            size = '1개' if k == 'f' else ('1병' if code == 'W0000062' else 'Tall 355ml')
            r = rec('sb', k, x['product_NM'], size, x['sugars'], x['chabo'], x['kcal'], x['caffeine'], x['protein'],
                    x['fat'], x['sat_FAT'], x['sodium'], '스타벅스 코리아 공식 홈페이지 영양정보')
            if r:
                out.append(r)
    return out


def num(pat, t):
    m = re.search(pat, t)
    return m.group(1) if m else None


def mega():
    out, seen = [], set()
    for c in (1, 2, 3):
        for p in range(1, 60):
            s = curl(f'https://www.mega-mgccoffee.com/menu/menu.php?page={p}&menu_category1={c}&menu_category2={c}&category=&list_checkbox_all=all')
            lis = s.split('<a class="inner_modal_open">')[1:]
            new = 0
            for li in lis:
                nm = re.search(r'inner_modal_title">\s*<div class="cont_text_inner cont_text_title">\s*<b>(.*?)</b>', li, re.S)
                if not nm:
                    continue
                name = html.unescape(nm.group(1).strip())
                lab = re.search(r'cont_gallery_list_label2">\s*([^<]+?)\s*<', li)
                temp = lab.group(1).strip() if lab else ''
                if (name, temp) in seen:
                    continue
                seen.add((name, temp))
                new += 1
                t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', li)))
                k = 'f' if c == 2 else 'd'
                size = num(r'컵용량\s*:\s*([0-9.,]+\s*\w+)', t) or ('1개' if k == 'f' else '1잔')
                r = rec('mg', k, name + (f' ({temp})' if temp else ''), size, num(r'당류\s*([0-9.]+)', t), num(r'탄수화물\s*([0-9.]+)', t),
                        num(r'1회 제공량\s*([0-9.]+)\s*kcal', t), num(r'카페인\s*([0-9.]+)', t), num(r'단백질\s*([0-9.]+)', t),
                        num(r'(?<!포화)지방\s*([0-9.]+)', t), num(r'포화지방\s*([0-9.]+)', t), num(r'나트륨\s*([0-9.]+)', t), '메가MGC커피 공식 홈페이지 메뉴 영양정보')
                if r:
                    out.append(r)
            if new == 0:
                break
    return out


def ediya():
    out, seen = [], set()
    for c, kind in [(7, 'd'), (8, 'f'), (9, 'm')]:
        for p in range(1, 80):
            s = curl(f'https://www.ediya.com/inc/ajax_brand.php?gubun=menu_more&product_cate={c}&chked_val=&skeyword=&page={p}')
            items = re.findall(r'<li><div class="pro_detail".*?</li>', s, re.S)
            new = 0
            for li in items:
                nm = re.search(r'<h2>(.*?)<span', li, re.S)
                if not nm:
                    continue
                name = html.unescape(re.sub(r'<[^>]+>', '', nm.group(1))).strip()
                if name in seen:
                    continue
                seen.add(name)
                new += 1
                nu = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', (re.search(r'pro_comp.*', li, re.S) or [''])[0])))
                cf = num(r'카페인\s*\(([0-9.]+)', nu)
                k = kind if kind != 'm' else ('d' if cf is not None else 'f')
                size = num(r'컵용량\s*:\s*([0-9.]+\s*\w+)', nu) or ('1개' if k == 'f' else '1잔')
                r = rec('ed', k, name, size, num(r'당류\s*\(([0-9.]+)', nu), num(r'탄수화물\s*\(([0-9.]+)', nu),
                        num(r'칼로리\s*\(([0-9.]+)', nu), cf, num(r'단백질\s*\(([0-9.]+)', nu), None,
                        num(r'포화지방\s*\(([0-9.]+)', nu), num(r'나트륨\s*\(([0-9.]+)', nu), '이디야커피 공식 홈페이지 메뉴 영양정보')
                if r:
                    out.append(r)
            if new == 0:
                break
    return out


def paik():
    def pn(lbl, t):
        m = re.search(r'<div>' + lbl + r'[^<]*</div>\s*<div>\s*([0-9.]+)', t)
        return m.group(1) if m else None
    out, seen = [], set()
    for page, k in [('menu_coffee', 'd'), ('menu_drink', 'd'), ('menu_ccino', 'd'), ('menu_dessert', 'f'), ('menu_new', None)]:
        s = curl(f'https://paikdabang.com/menu/{page}/')
        for b in s.split('<div class="hover">')[1:]:
            t = b[:6000]
            nm = re.search(r'<h3[^>]*>(.*?)</h3>', t, re.S)
            if not nm:
                continue
            name = html.unescape(re.sub(r'<[^>]+>', '', nm.group(1))).strip()
            if name in seen:
                continue
            kc = pn('열량', t) or pn('칼로리', t)
            if kc is None:
                continue
            seen.add(name)
            kk = k or ('d' if pn('카페인', t) is not None else 'f')
            size = num(r'컵용량\s*:\s*([0-9.]+\s*\w+)', t) or ('1개' if kk == 'f' else '1잔')
            r = rec('pd', kk, name, size, pn('당류', t), pn('탄수화물', t), kc, pn('카페인', t), pn('단백질', t), None,
                    pn('포화지방', t), pn('나트륨', t), '빽다방 공식 홈페이지 메뉴 영양정보')
            if r:
                out.append(r)
    return out


def coffeebean():
    def cn(lbl, t):
        m = re.search(r'<dt>\s*([0-9.]+)\s*</dt>\s*<dd>\s*' + lbl, t)
        return m.group(1) if m else None
    out, seen = [], set()
    cats = {1: 'd', 2: 'd', 11: 'd', 12: 'd', 13: 'd', 14: 'd', 17: 'd', 18: 'd', 24: 'd', 26: 'd', 32: 'd',
            4: 'f', 5: 'f', 6: 'f', 7: 'f', 8: 'f'}
    for c, kind in cats.items():
        for p in range(1, 30):
            s = ''
            for _ in range(5):
                s = curl(f'https://www.coffeebeankorea.com/menu/list.asp?category={c}&page={p}')
                if 'menu_list' in s:
                    break
                time.sleep(3)
            new = 0
            for li in s.split('<li style="height')[1:]:
                nm = re.search(r'class="kor">(.*?)</span>', li, re.S)
                if not nm:
                    continue
                name = html.unescape(nm.group(1)).strip()
                if name in seen or cn('열량', li) is None:
                    continue
                seen.add(name)
                new += 1
                r = rec('cb', kind, name, '1잔' if kind == 'd' else '1개', cn('당', li), cn('탄수화물', li), cn('열량', li),
                        cn('카페인', li), cn('단백질', li), None, cn('포화지방', li), cn('나트륨', li), '커피빈 코리아 공식 홈페이지 메뉴 영양정보')
                if r:
                    out.append(r)
            if new == 0:
                break
            time.sleep(0.7)
    return out


def flag_odd(r):
    why = []
    if r['sg'] is not None and r['kc'] is not None and r['sg'] * 4 > r['kc'] * 1.1 + 8:
        why.append('당류에서 나오는 열량이 전체 열량보다 많아요')
    if r['sg'] is not None and r['cb'] is not None and r['sg'] > r['cb'] + 0.5:
        why.append('당류가 탄수화물보다 많아요')
    if why:
        r['odd'] = ' · '.join(why)
    return r


def main():
    old_path, new_path = sys.argv[1], sys.argv[2]
    old = json.load(open(old_path, encoding='utf-8'))
    old_by = collections.defaultdict(list)
    for r in old:
        old_by[r['b']].append(r)
    result, summary = [], {}
    for b, fn in [('sb', starbucks), ('mg', mega), ('ed', ediya), ('pd', paik), ('cb', coffeebean)]:
        try:
            new = fn()
        except Exception as e:  # 사이트 구조가 바뀐 경우
            new, err = [], str(e)
        else:
            err = ''
        uniq = {}
        for r in new:
            uniq.setdefault(r['n'], flag_odd(r))
        new = list(uniq.values())
        oldn = {r['n'] for r in old_by[b]}
        if len(new) < 0.5 * max(1, len(old_by[b])):
            result += old_by[b]
            summary[b] = {'status': 'kept_old', 'old': len(old_by[b]), 'fetched': len(new), 'error': err}
        else:
            result += new
            newn = {r['n'] for r in new}
            summary[b] = {'status': 'updated', 'old': len(old_by[b]), 'new': len(new),
                          'added': sorted(newn - oldn)[:30], 'added_count': len(newn - oldn),
                          'removed': sorted(oldn - newn)[:30], 'removed_count': len(oldn - newn)}
    with open(new_path, 'w', encoding='utf-8') as fp:
        fp.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in result) + '\n]\n')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
