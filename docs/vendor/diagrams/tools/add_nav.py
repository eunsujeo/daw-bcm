# -*- coding: utf-8 -*-
# 구성도 HTML 맨 위(body 첫 요소)에 분류별 탐색 바를 넣는다(이미 있으면 바꾼다). 인자 없이 실행하면 diagrams의 html 전부.
import os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 업체 줄: (업체 이름, 배지 색 클래스), [((묶음 이름 ko, en, 코드 이름(툴팁), 점 색 변수), [(파일, 한글 이름, 영어 이름)])]
VENDORS = [
    (('Dfns', 'vd'), [
        (('은행 IDC', 'Bank IDC', 'onprem-idc', 'idc'), [
            ('dfns-onprem-infra-idc.html', '인프라 구성도', 'Infra'),
            ('dfns-onprem-infra-idc-hsm.html', '인프라 구성도 (HSM 전용)', 'Infra (HSM only)'),
            ('dfns-onprem-signing-idc.html', '서명 영역 상세', 'Signing zone'),
        ]),
        (('AWS', 'AWS', 'onprem-aws', 'aws'), [
            ('dfns-onprem-infra.html', '인프라 구성도', 'Infra'),
            ('dfns-onprem-infra-baseline.html', '인프라 구성도 (Vault)', 'Infra (Vault)'),
            ('dfns-onprem-signing.html', '서명 영역 상세', 'Signing zone'),
            ('dfns-onprem-deploy.html', '배포 절차도', 'Deployment'),
        ]),
        (('공통', 'Common', '', 'com'), [
            ('dfns-offline-signer.html', 'Offline Signer 서명 흐름', 'Offline Signer flow'),
        ]),
    ]),
    (('Fireblocks', 'vf'), [
        (('BYOC', 'BYOC', '', 'fb'), [
            ('fireblocks-byoc.html', '인프라 구성도', 'Infra'),
        ]),
    ]),
]
GROUPS = [grp for _, gs in VENDORS for grp in gs]
START, END = '<!-- dnav -->', '<!-- /dnav -->'
CSS = ('<style>'
       '.dnav{--dn-bg:rgba(255,255,255,.92);--dn-b:#dcdfe4;--dn-ink:#1f2328;--dn-mut:#59606b;--dn-sh:rgba(0,0,0,.06);'
       '--dn-idc:#2f855a;--dn-aws:#c05621;--dn-com:#2b6cb0;--dn-fb:#6b46c1;'
       'position:sticky;top:0;z-index:20;margin:0;background:var(--dn-bg);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);'
       'border-bottom:1px solid var(--dn-b);box-shadow:0 2px 6px var(--dn-sh);font-size:14px;line-height:1.3;color:var(--dn-ink)}'
       '.dnav .in{overflow:hidden;padding:0 180px 0 16px}'
       '.dnav .v{display:flex;flex-wrap:wrap;align-items:center;row-gap:2px}.dnav .v+.v{border-top:1px solid var(--dn-b)}'
       '.dnav .vn{display:inline-block;min-width:76px;margin:6px 10px 6px 0;padding:3px 10px;border-radius:5px;font-size:13px;font-weight:800;text-align:center;color:#fff;background:var(--vc)}'
       '.dnav .vd{--vc:#2b6cb0}.dnav .vf{--vc:#6b46c1}'
       ':root .theme{position:fixed;top:5px;right:16px;margin:0;z-index:21;font-size:0}:root .theme button{font-size:13px}'
       '@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .dnav{--dn-bg:rgba(22,22,24,.92);--dn-b:#3a3a40;--dn-ink:#ececef;--dn-mut:#a4a4ab;--dn-sh:rgba(0,0,0,.5);--dn-idc:#6fc28f;--dn-aws:#f0a35e;--dn-com:#8fb3ef;--dn-fb:#b69cf0}}'
       ':root[data-theme="dark"] .dnav{--dn-bg:rgba(22,22,24,.92);--dn-b:#3a3a40;--dn-ink:#ececef;--dn-mut:#a4a4ab;--dn-sh:rgba(0,0,0,.5);--dn-idc:#6fc28f;--dn-aws:#f0a35e;--dn-com:#8fb3ef;--dn-fb:#b69cf0}'
       '.dnav .g{display:flex;flex-wrap:wrap;align-items:center;column-gap:12px;padding:0 12px;margin-left:-1px;border-left:1px solid var(--dn-b)}'
       '.dnav .t{color:var(--dn-mut);font-size:12.5px;font-weight:700;white-space:nowrap}'
       '.dnav .t::before{content:"\\25CF";margin-right:5px;color:var(--c)}'
       '.dnav .idc{--c:var(--dn-idc)}.dnav .aws{--c:var(--dn-aws)}.dnav .com{--c:var(--dn-com)}.dnav .fb{--c:var(--dn-fb)}'
       '.dnav .i{white-space:nowrap}'
       '.dnav a{color:inherit;text-decoration:none}'
       '.dnav .i>a:first-child{display:inline-flex;flex-direction:column;padding:9px 0 7px;border-bottom:2px solid transparent}'
       '.dnav .i>a:first-child::after{content:attr(data-t);display:block;height:0;overflow:hidden;visibility:hidden;font-weight:700}'
       '.dnav .i>a:first-child:hover{border-bottom-color:var(--dn-b)}'
       '.dnav .i>a[aria-current="page"]:first-child{font-weight:700;border-bottom-color:var(--c)}'
       '.dnav sup{margin-left:2px;font-size:10px;font-weight:700}.dnav sup.ko{color:var(--dn-mut);font-weight:600}.dnav sup a{color:var(--dn-mut)}'
       '.dnav sup a:hover{text-decoration:underline}.dnav sup a[aria-current="page"]{color:var(--c);text-decoration:underline}'
       '@media (max-width:700px){.dnav .in{padding:0 8px}.dnav .g{flex-basis:100%;margin:-1px 0 0;padding:0;border-left:0;'
       'border-top:1px solid var(--dn-b)}:root .theme{position:static;margin:0 0 8px;font-size:13px}}'
       '@media print{.dnav{display:none}}'
       '</style>')


def en_of(f):
    return f[:-5] + '.en.html'


def block(cur):
    en_page = cur.endswith('.en.html')
    rows = []
    for (vname, vcls), vgroups in VENDORS:
        rows.append(f'<div class="v {vcls}"><span class="vn">{vname}</span>{"".join(group(g, cur, en_page) for g in vgroups)}</div>')
    label = 'Diagrams' if en_page else '구성도'
    return f'{START}{CSS}<nav class="dnav" aria-label="{label}"><div class="in">{"".join(rows)}</div></nav>{END}'


def group(grp, cur, en_page):
    (tko, ten, code, color), items = grp
    links = []
    for f, nko, nen in items:
        has_en = os.path.exists(os.path.join(D, en_of(f)))
        if en_page:
            href = en_of(f) if has_en else f
            name = nen
        else:
            href, name = f, nko
        cur_attr = ' aria-current="page"' if href == cur else ''
        a = f'<a href="{href}" data-t="{name}"{cur_attr}>{name}</a>'
        if en_page and not has_en:
            a += '<sup class="ko" title="Korean only">KO</sup>'
        if not en_page and has_en:
            ea = ' aria-current="page"' if en_of(f) == cur else ''
            a += f'<sup><a class="en" href="{en_of(f)}"{ea}>EN</a></sup>'
        links.append(f'<span class="i">{a}</span>')
    tip = f' title="{code}"' if code else ''
    return f'<span class="g {color}"><span class="t"{tip}>{ten if en_page else tko}</span>{"".join(links)}</span>'


def add(path):
    cur = os.path.basename(path)
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'\n?  ' + re.escape(START) + r'.*?' + re.escape(END), '', s, flags=re.S)
    # 본문 상자 밖, body 첫 요소로 둔다(페이지마다 본문 폭이 달라도 막대 자리는 같게)
    assert s.count('<body>\n') == 1, path
    s = s.replace('<body>\n', '<body>\n  ' + block(cur) + '\n', 1)
    open(path, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    paths = sys.argv[1:] or sorted(os.path.join(D, f) for f in os.listdir(D) if f.endswith('.html'))
    known = {f for _, it in GROUPS for f, _, _ in it}
    for p in paths:
        b = os.path.basename(p)
        assert b in known or b.endswith('.en.html') and b[:-8] + '.html' in known, '분류에 없는 그림: ' + b
        add(p)
        print(p)
