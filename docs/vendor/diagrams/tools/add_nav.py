# -*- coding: utf-8 -*-
# 구성도 HTML 위쪽에 분류별 탐색 바를 넣는다(이미 있으면 바꾼다). 인자 없이 실행하면 diagrams의 html 전부.
import os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (분류 제목 ko, en), [(파일, 한글 이름, 영어 이름)]
GROUPS = [
    (('onprem-baseline-idc', 'onprem-baseline-idc'), [
        ('dfns-onprem-infra-idc.html', '인프라 구성도', 'Infrastructure'),
        ('dfns-onprem-infra-baseline-idc.html', 'Baseline 인프라 구성도', 'Baseline infrastructure'),
        ('dfns-onprem-signing-idc.html', '서명 영역 상세', 'Signing zone detail'),
    ]),
    (('onprem-baseline', 'onprem-baseline'), [
        ('dfns-onprem-infra-baseline.html', 'Baseline 인프라 구성도', 'Baseline infrastructure'),
    ]),
    (('onprem-aws', 'onprem-aws'), [
        ('dfns-onprem-infra.html', '인프라 구성도', 'Infrastructure'),
        ('dfns-onprem-signing.html', '서명 영역 상세', 'Signing zone detail'),
        ('dfns-onprem-deploy.html', '배포 절차도', 'Deployment procedure'),
    ]),
    (('공통', 'Common'), [
        ('dfns-offline-signer.html', 'Offline Signer 서명 흐름', 'Offline Signer signing flow'),
        ('dfns-address-key.html', '주소 재고에 쓰는 키', 'Keys for the address pool'),
        ('wallet-key-models.html', '지갑과 키 모델', 'Wallet and key models'),
    ]),
]
START, END = '<!-- dnav -->', '<!-- /dnav -->'
CSS = ('<style>.dnav{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0 0 12px;padding:0 240px 8px 0;'
       'border-bottom:1px solid rgba(128,128,128,.35);font-size:12.5px;line-height:1.7}'
       '.dnav .g{display:flex;flex-wrap:wrap;gap:0 10px;align-items:baseline}'
       '.dnav .t{opacity:.6;font-weight:600}.dnav a{color:inherit;text-decoration:none}'
       '.dnav a:hover{text-decoration:underline}.dnav a[aria-current="page"]{font-weight:700;text-decoration:underline}'
       '.dnav .en{opacity:.6;font-size:11px}'
       '@media (max-width:700px){.dnav{padding-right:0}}</style>')


def en_of(f):
    return f[:-5] + '.en.html'


def block(cur):
    en_page = cur.endswith('.en.html')
    groups = []
    for (tko, ten), items in GROUPS:
        links = []
        for f, nko, nen in items:
            has_en = os.path.exists(os.path.join(D, en_of(f)))
            if en_page:
                href = en_of(f) if has_en else f
                name = nen if has_en else nen + ' (KO)'
            else:
                href, name = f, nko
            cur_attr = ' aria-current="page"' if href == cur else ''
            a = f'<a href="{href}"{cur_attr}>{name}</a>'
            if not en_page and has_en:
                ea = ' aria-current="page"' if en_of(f) == cur else ''
                a += f' <a class="en" href="{en_of(f)}"{ea}>EN</a>'
            links.append(f'<span>{a}</span>')
        groups.append(f'<span class="g"><span class="t">{ten if en_page else tko}</span>{"".join(links)}</span>')
    label = 'Diagrams' if en_page else '구성도'
    return f'{START}{CSS}<nav class="dnav" aria-label="{label}">{"".join(groups)}</nav>{END}'


def add(path):
    cur = os.path.basename(path)
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'\n?  ' + re.escape(START) + r'.*?' + re.escape(END), '', s, flags=re.S)
    b = '\n  ' + block(cur)
    m = re.search(r'<main>\n  <div class="sec" role="note">[^<]*</div>', s)
    if m:
        s = s[:m.end()] + b + s[m.end():]
    else:
        assert s.count('<main>') == 1, path
        s = s.replace('<main>', '<main>' + b, 1)
    open(path, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    paths = sys.argv[1:] or sorted(os.path.join(D, f) for f in os.listdir(D) if f.endswith('.html'))
    known = {f for _, it in GROUPS for f, _, _ in it}
    for p in paths:
        b = os.path.basename(p)
        assert b in known or b.endswith('.en.html') and b[:-8] + '.html' in known, '분류에 없는 그림: ' + b
        add(p)
        print(p)
