"""account.md 5절 칼럼 표와 docs/design/f1-tables.html의 칼럼이 같은지 대조한다.
실행: python3 docs/design/tools/check_f1_tables.py (다르면 종료 코드 1)"""
import os
import re
import sys

root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
md=open(f"{root}/docs/design/sequences/account.md",encoding="utf-8").read()
md=md[md.index("### 5.1 "):md.index("### 5.11 ")]
def mdcols():
    out={};cur=None;lines=md.split("\n");i=0
    while i<len(lines):
        l=lines[i]
        m=re.match(r"^### 5\.\d+ .*?`(bcm_[a-z_]+)`",l) or re.match(r"^`(bcm_[a-z_]+)`",l)
        if m: cur=m.group(1)
        if l.startswith("| 칼럼 | 타입"):
            i+=2;cols=[]
            while i<len(lines) and lines[i].startswith("|"):
                cols+=re.findall(r"`([a-z_]+)`",lines[i].split(" | ")[0]); i+=1
            out[cur]=cols; continue
        i+=1
    return out
h=open(f"{root}/docs/design/f1-tables.html",encoding="utf-8").read()
import json
js=h[h.index("const T=")+8:]
T,_=json.JSONDecoder().raw_decode(js)
hc={t["id"]:[c["n"] for c in t["cols"]] for t in T}
mc=mdcols(); ok=True
for t in sorted(set(mc)|set(hc)):
    a,b=mc.get(t),hc.get(t)
    same=a==b; ok&=same
    print(("같음 " if same else "다름 ")+t, len(a or []), "칼럼" + ("" if same else f" md={a} html={b}"))
print("결과:", "모두 같음" if ok else "다름 있음", f"(표 {len(mc)}·{len(hc)}, 칼럼 {sum(map(len,mc.values()))}·{sum(map(len,hc.values()))})")
sys.exit(0 if ok else 1)
