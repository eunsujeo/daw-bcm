# -*- coding: utf-8 -*-
# Confluence용 산출물: 라이트 색 2배 해상도 PNG(그림+범례) + 붙여 넣을 표(HTML·MD)
import re, html, subprocess, os, shutil, tempfile, atexit
from PIL import Image, ImageChops
SP=os.path.dirname(os.path.abspath(__file__))
D=os.environ.get('DIAGRAMS_DIR', os.path.dirname(SP)); OUT=D+'/confluence'
CH=os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
HIDE='<style>h1,.sub,.theme,h2,table,main>p,.sec,.dnav{display:none!important} main{padding:8px!important} .wrap{border:none!important}</style></head>'
from PIL import ImageDraw, ImageFont
LABEL={True:'대외비 · 사내 한정 · Dfns NDA 자료 기반', False:'CONFIDENTIAL · Internal use only · Based on Dfns materials under NDA'}
def mark(im, ko):
    # 위·아래에 띠를 더하고 보안 표시를 넣는다 (위: 오른쪽 정렬, 아래: 가운데)
    band=64; W,H=im.size
    out=Image.new('RGB',(W,H+2*band),(255,255,255)); out.paste(im,(0,band))
    d=ImageDraw.Draw(out); f=ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc',30,index=6)
    t=LABEL[ko]; red=(176,32,32)
    tw=d.textlength(t,font=f)
    d.rectangle([0,0,W,5],fill=red); d.rectangle([0,H+2*band-6,W,H+2*band],fill=red)
    d.text((W-tw-40,band/2-16),t,font=f,fill=red)
    d.text(((W-tw)/2,H+band+band/2-18),t,font=f,fill=red)
    return out
tables=[]
STAGE=tempfile.mkdtemp(prefix='confluence-export-')  # 이번 실행 산출물을 여기 모은 뒤, 모두 성공하면 OUT으로 옮긴다
atexit.register(shutil.rmtree, STAGE, True)  # 실패해도 임시 폴더를 남기지 않는다
for name in ['dfns-onprem-infra','dfns-onprem-infra.en','dfns-onprem-signing','dfns-onprem-signing.en','dfns-onprem-deploy','dfns-onprem-deploy.en','dfns-offline-signer','dfns-offline-signer.en','dfns-onprem-infra.en@vendor','dfns-onprem-signing.en@vendor','dfns-onprem-deploy.en@vendor']:
    src, _, variant = name.partition('@')
    s=open(f'{D}/{src}.html').read()
    if variant == 'vendor':  # 벤더에게 보낼 판: 보이는 글자에서 내부 근거 ID를 뺀다
        s=re.sub(r',\s*(DFNS|FB)-[A-Z]+-\d+','',s); s=re.sub(r'\s*\((DFNS|FB)-[A-Z]+-\d+\)','',s)
        name = src.replace('.en','') + '.vendor.en'
    r=s.replace('apply(saved);','apply("light");').replace('</head>',HIDE,1).replace('요소에 마우스를 올리면 역할이 보인다','').replace('Hover over an element to see its role','').replace('요소에 마우스를 올리면 역할과 근거가 보인다.','').replace('Hover over an element to see its role and source.','')
    tmp=f'{STAGE}/_render-{name}.html'; open(tmp,'w').write(r)
    png=f'{STAGE}/{name}.png'
    # 캡처가 실패하면 바로 멈춘다(옛 PNG를 결과로 쓰지 않도록 이번 실행 전용 파일에만 캡처한다)
    subprocess.run([CH,'--headless=new','--disable-gpu','--hide-scrollbars','--force-device-scale-factor=2','--window-size=1680,2200',f'--screenshot={png}',f'file://{tmp}'],capture_output=True,check=True,timeout=120)
    if not os.path.isfile(png) or os.path.getsize(png)==0: raise SystemExit(f'캡처 실패: {name}')
    im=Image.open(png).convert('RGB'); bg=Image.new('RGB',im.size,im.getpixel((2,2)))
    box=ImageChops.difference(im,bg).getbbox(); pad=24
    if box is None: raise SystemExit(f'빈 캡처: {name}')
    im=im.crop((max(0,box[0]-pad),max(0,box[1]-pad),min(im.width,box[2]+pad),min(im.height,box[3]+pad)))
    im=mark(im, '.en' not in name)
    im.save(png)
    os.remove(tmp)
    title=re.search(r'<h1>(.*?)</h1>',s).group(1)
    sub=re.findall(r'<p class="sub"[^>]*>(.*?)</p>',s)
    t=s[s.index('<table>'):s.index('</table>')+8]
    ntab=len(re.findall(r'<table\b',s))
    if ntab == 1:  # 표가 하나: 머리말(모든 설명 줄), 표, 표 아래 설명 줄
        notes=re.findall(r'<p class="sub"[^>]*>(.*?)</p>',s[s.index('</table>')+8:s.index('</main>')])
        more=[]
    else:  # 표가 여럿: 머리말은 첫 h2 앞 설명 줄만, 표마다 h2 소제목·표·뒤따르는 설명 줄
        body=s[:s.index('</main>')]
        sub=re.findall(r'<p class="sub"[^>]*>(.*?)</p>',body[:body.index('<h2>')])
        more=[(h2,tb,re.findall(r'<p class="sub"[^>]*>(.*?)</p>',after)) for h2,tb,after in re.findall(r'<h2>([^<]*)</h2>\s*(<table>.*?</table>)(.*?)(?=<h2>|$)',body,re.S)]
        if len(more) != ntab: raise SystemExit(f'표 추출 수가 원본과 다름: {name} — 표가 여럿이면 표마다 속성 없는 <h2>제목</h2> 바로 뒤 속성 없는 <table>이어야 한다')
        t=None; notes=[]
    if variant != 'vendor': tables.append((name,title,sub,t,notes,more))
# 표: HTML(복사용)·MD
css='body{font:14px -apple-system,"Apple SD Gothic Neo",sans-serif;max-width:1100px;margin:24px auto;color:#1d1d1f} table{border-collapse:collapse;width:100%;margin:8px 0 28px} th,td{border:1px solid #c8c8cc;padding:6px 8px;text-align:left;vertical-align:top} th{background:#f2f2f4} h2{margin-top:32px}'
h=['<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Confluence 붙여넣기용 표</title><style>'+css+'</style></head><body>']
md=[]
def md_table(t):
    out=[]
    rows=re.findall(r'<tr>(.*?)</tr>',t,re.S)
    for i,row in enumerate(rows):
        cells=[html.unescape(re.sub('<[^>]+>','',re.sub('<br>',' ',c))).replace('|','\\|').strip() for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>',row,re.S)]
        out.append('| '+' | '.join(cells)+' |')
        if i==0: out.append('|'+'---|'*len(cells))
    return out
for name,title,sub,t,notes,more in tables:
    h.append(f'<h2>{title} — <code>{name}.png</code></h2>')
    for p in sub: h.append(f'<p>{p}</p>')
    if t: h.append(t)
    for p in notes: h.append(f'<p>{p}</p>')
    md.append(f'## {html.unescape(title)} ({name}.png)\n')
    for p in sub: md.append(html.unescape(re.sub('<[^>]+>','',p))+'\n')
    if t: md+=md_table(t); md.append('')
    for p in notes: md.append(html.unescape(re.sub('<[^>]+>','',p))+'\n')
    for h2,tb,ns in more:
        h.append(f'<h3>{h2}</h3>'); h.append(tb)
        for p in ns: h.append(f'<p>{p}</p>')
        md.append(f'### {html.unescape(h2)}\n'); md+=md_table(tb); md.append('')
        for p in ns: md.append(html.unescape(re.sub('<[^>]+>','',p))+'\n')
h.append('</body></html>')
open(f'{STAGE}/tables.html','w').write('\n'.join(h)); open(f'{STAGE}/tables.md','w').write('\n'.join(md))
# 모두 성공했을 때만 게시한다
os.makedirs(OUT, exist_ok=True)
for f in sorted(os.listdir(STAGE)): shutil.move(f'{STAGE}/{f}', f'{OUT}/{f}')
os.rmdir(STAGE)
print('\n'.join(sorted(os.listdir(OUT))))
