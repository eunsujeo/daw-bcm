"""설계 정본(tables_data.SOURCES)의 칼럼 표와 docs/design/tables.html의 칼럼이 같은지 대조한다.
실행: python3 docs/design/tools/check_tables.py (다르면 종료 코드 1)"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tables_data import EDGES, MD as md, ROOT as root  # noqa: E402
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
h=open(f"{root}/docs/design/tables.html",encoding="utf-8").read()
import json
js=h[h.index("const T=")+8:]
T,_=json.JSONDecoder().raw_decode(js)
hc={t["id"]:[c["n"] for c in t["cols"]] for t in T}
mc=mdcols(); ok=True
for t in sorted(set(mc)|set(hc)):
    a,b=mc.get(t),hc.get(t)
    same=a==b; ok&=same
    print(("같음 " if same else "다름 ")+t, len(a or []), "칼럼" + ("" if same else f" md={a} html={b}"))
# 관계 행 수: account.md 5절 관계도(erDiagram)와 tables.html 선 끝 숫자가 같은지
L={"||":"1","|o":"0..1","}o":"0..N","}|":"N"}; Rr={"||":"1","o|":"0..1","o{":"0..N","|{":"N"}
er={}
full=open(f"{root}/docs/design/sequences/account.md",encoding="utf-8").read()
for m in re.finditer(r"^  (bcm_[a-z_]+) (\|\||\|o|\}o|\}\|)--(\|\||o\||o\{|\|\{) (bcm_[a-z_]+) :",full,re.M):
    er[(m.group(1),m.group(4))]=(L[m.group(2)],Rr[m.group(3)])
nrel=0
for c_,p_,_cols,_o,_l,pc,cc,_w in EDGES:
    got=er.get((p_,c_)) or (er.get((c_,p_))[::-1] if er.get((c_,p_)) else None)
    same=got==(pc,cc); ok&=same; nrel+=1
    if not same: print("다름 관계", p_, "—", c_, "erDiagram", got, "tables.html", (pc,cc))
# 벤더가 준 id·참조 칼럼 이름은 vndr_로 — 표식은 칼럼 뜻 앞머리 "벤더가 준"(account.md 5절 머리)
# 표식("벤더가 준")도 vndr_도 없는 벤더 id 칼럼은 못 잡는다 — 표 설계 때 사람이 본다
for line in md.split("\n"):
    mm=re.match(r"^\| `([a-z_]+)` \| [^|]+ \| [^|]+ \| (.+) \|$",line)
    if mm and (mm.group(1).startswith("vndr_")!=mm.group(2).startswith("벤더가 준")):
        ok=False; print("다름 vndr_ 규칙", mm.group(1), "— 이름이 vndr_로 시작하면 뜻은 '벤더가 준'으로, 그 반대도")
from tables_data import SEQS  # noqa: E402
HS,_=json.JSONDecoder().raw_decode(h[h.index(", S=")+4:])  # 시퀀스 — account.md 5절 머리 표와 대조
mseq=[(q["id"],q["cols"]) for q in SEQS]; hseq=[(q["id"],q["cols"]) for q in HS]
if mseq!=hseq: ok=False; print("다름 시퀀스 account.md", mseq, "tables.html", hseq)
print("결과:", "모두 같음" if ok else "다름 있음", f"(표 {len(mc)}·{len(hc)}, 칼럼 {sum(map(len,mc.values()))}·{sum(map(len,hc.values()))}, 관계 {nrel}, 시퀀스 {len(mseq)})")
sys.exit(0 if ok else 1)
