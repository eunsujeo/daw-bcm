# 설명만 있는 문서(aa.html·tx-signing.html): 머리 + "설명" 묶음.
# 쓰기: python3 genexplain.py <문서.html> <조각.html> <h1> <out.html>
import os, sys
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/seqlib.py").read())
doc, frag, title, out = sys.argv[1:5]
PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="page">
  <header>
    <p><a href="index.html">목차</a></p>
    <h1>{title}</h1>
  </header>
  <main>
  </main>
</div>
</body>
</html>
"""
open(out, "w").write(add_nav(PAGE, doc, frag))
