# -*- coding: utf-8 -*-
# HTML 구성도에 보안 표시(위·아래 띠)를 넣는다. 이미 있으면 건너뛴다.
import sys
LABEL={'ko':'대외비 · 사내 한정 · Dfns NDA 자료 기반','en':'CONFIDENTIAL · Internal use only · Based on Dfns materials under NDA'}
CSS='  .sec { color:#c62828; font-size:12.5px; font-weight:700; letter-spacing:.02em; border-top:3px solid #c62828; padding:6px 0 0; margin:0 0 10px; padding-right:240px; text-align:left; }\n  .sec.bottom { border-top:none; border-bottom:3px solid #c62828; padding:0 0 6px; padding-right:0; margin:18px 0 0; text-align:center; }\n  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) .sec { color:#ff7b7b; border-color:#ff7b7b; } }\n  :root[data-theme="dark"] .sec { color:#ff7b7b; border-color:#ff7b7b; }\n'
def mark(path):
    s=open(path).read()
    if 'class="sec"' in s: return False
    lang='en' if path.endswith('.en.html') else 'ko'
    t=LABEL[lang]
    assert s.count('</style>')==1 and s.count('<main>')==1 and s.count('</main>')==1
    s=s.replace('</style>',CSS+'</style>',1)
    s=s.replace('<main>',f'<main>\n  <div class="sec" role="note">{t}</div>',1)
    s=s.replace('</main>',f'  <div class="sec bottom" role="note">{t}</div>\n</main>',1)
    open(path,'w').write(s); return True
if __name__=='__main__':
    for p in sys.argv[1:]: print(p, mark(p))
