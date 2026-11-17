# 글자 대조: 두 폴더의 같은 이름 html에서 h1과 <main> 안 글자(그림 SVG 글자 포함)를 비교. 쓰기: python3 textcmp.py <전 폴더> <후 폴더>
import re, sys, glob, os
a, b = sys.argv[1], sys.argv[2]
def text(p):
    s = open(p).read()
    h1 = re.search(r"<h1>(.*?)</h1>", s, re.S).group(1)
    m = re.search(r"<main>(.*?)</main>", s, re.S).group(1)
    t = re.sub(r"<[^>]+>", " ", h1 + " " + m)
    return t.split()
bad = 0
for f in sorted(glob.glob(a + "/*.html")):
    n = os.path.basename(f)
    if n == "index.html":
        continue
    x, y = text(f), text(b + "/" + n)
    same = x == y
    bad += not same
    print(n, "같음" if same else "다름", len(x), len(y))
sys.exit(bad)
