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
CSS = ('<style>'
       '.dnav{--dn-bg:#f6f7f9;--dn-b:#dcdfe4;--dn-t:#e8eaee;--dn-tc:#555b66;--dn-p:#fff;--dn-ph:#eef3fb;'
       '--dn-a:#2b5fab;--dn-ac:#fff;--dn-ink:#1f2328;'
       'display:grid;gap:8px;margin:0 240px 16px 0;padding:10px 12px;background:var(--dn-bg);'
       'border:1px solid var(--dn-b);border-radius:8px;font-size:14px;line-height:1.4;color:var(--dn-ink)}'
       '@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .dnav{--dn-bg:#1c1c1f;--dn-b:#3a3a40;--dn-t:#2a2a2e;--dn-tc:#b4b4bb;--dn-p:#232327;--dn-ph:#2e2e33;--dn-a:#8fb3ef;--dn-ac:#111;--dn-ink:#ececef}}'
       ':root[data-theme="dark"] .dnav{--dn-bg:#1c1c1f;--dn-b:#3a3a40;--dn-t:#2a2a2e;--dn-tc:#b4b4bb;--dn-p:#232327;--dn-ph:#2e2e33;--dn-a:#8fb3ef;--dn-ac:#111;--dn-ink:#ececef}'
       '.dnav .g{display:grid;grid-template-columns:11em 1fr;gap:8px;align-items:start}'
       '.dnav .t{justify-self:start;margin-top:3px;padding:2px 8px;border-radius:4px;background:var(--dn-t);'
       'color:var(--dn-tc);font-size:12px;font-weight:700;white-space:nowrap}'
       '.dnav .ls{display:flex;flex-wrap:wrap;gap:6px 8px}'
       '.dnav .p{display:inline-flex;align-items:center;gap:6px;padding:3px 12px;border:1px solid var(--dn-b);'
       'border-radius:999px;background:var(--dn-p)}'
       '.dnav .p:hover{background:var(--dn-ph);border-color:var(--dn-a)}'
       '.dnav a{color:inherit;text-decoration:none}.dnav a:hover{text-decoration:underline}'
       '.dnav .en{padding:0 5px;border:1px solid currentColor;border-radius:4px;font-size:10.5px;font-weight:700;opacity:.7}'
       '.dnav .p.cur{background:var(--dn-a);border-color:var(--dn-a);color:var(--dn-ac);font-weight:700}'
       '.dnav .en[aria-current="page"]{opacity:1;background:var(--dn-a);border-color:var(--dn-a);color:var(--dn-ac)}'
       '@media (max-width:700px){.dnav{margin-right:0}.dnav .g{grid-template-columns:1fr;gap:4px}}'
       '</style>')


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
                a += f'<a class="en" href="{en_of(f)}"{ea}>EN</a>'
            links.append(f'<span class="p{" cur" if cur_attr else ""}">{a}</span>')
        groups.append(f'<span class="g"><span class="t">{ten if en_page else tko}</span><span class="ls">{"".join(links)}</span></span>')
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
