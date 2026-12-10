# 화면 모양: 머리에 넣을 글꼴·테마 스크립트, 본문 끝에 넣을 그림 보기 도구·맨 위로 스크립트.
UI_HEAD = '''<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600&amp;family=IBM+Plex+Mono:wght@400;500&amp;display=swap">
<script>
(function () {
  // 테마: 기본 라이트, 고른 것은 이 브라우저에 기억(localStorage "dg-theme")
  var t = null;
  try { t = localStorage.getItem("dg-theme"); } catch (e) {}
  document.documentElement.setAttribute("data-theme", t === "dark" ? "dark" : "light");
})();
</script>'''

UI_BODY = '''<script>
(function () {
  var PAD = 16, MAX = 6, STEP = 1.25;
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function btn(label, title, fn) { var b = el("button", null, label); b.type = "button"; b.title = title; b.setAttribute("aria-label", title); b.addEventListener("click", fn); return b; }
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

  // 테마 토글: 머리 .tools 끝에 붙인다
  function theme() {
    var tools = document.querySelector(".tools");
    if (!tools) return;
    var box = el("div", "theme-toggle");
    box.setAttribute("role", "group"); box.setAttribute("aria-label", "화면 테마");
    var cur = function () { return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light"; };
    [["light", "라이트"], ["dark", "다크"]].forEach(function (p) {
      var b = btn(p[1], p[1] + " 화면", function () {
        document.documentElement.setAttribute("data-theme", p[0]);
        try { localStorage.setItem("dg-theme", p[0]); } catch (e) {}
        box.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      });
      b.setAttribute("aria-pressed", String(cur() === p[0]));
      box.appendChild(b);
    });
    tools.appendChild(box);
  }

  // 그림 보기: 폭 맞춤 뷰포트 안에서 끌기·확대, 전체 화면은 창 맞춤
  function Viewer(vp, mode) {
    this.vp = vp; this.mode = mode; this.canvas = el("div", "dg-canvas"); vp.appendChild(this.canvas);
    this.scale = 1; this.x = 0; this.y = 0; this.size = { w: 1, h: 1 }; this.atFit = true; this.onChange = null; this.bind();
  }
  Viewer.prototype.setSvg = function (svg, size, kind) {
    this.svg = svg; this.size = size; this.kind = kind;
    this.canvas.className = "dg-canvas " + kind; // 그림 스타일(.seq·.diagram 아래 규칙)이 모달에서도 먹게
    svg.style.width = size.w + "px"; svg.style.height = size.h + "px";
    this.canvas.appendChild(svg);
  };
  Viewer.prototype.fitScale = function () {
    var vw = Math.max(1, this.vp.clientWidth - PAD * 2), vh = Math.max(1, this.vp.clientHeight - PAD * 2);
    var s = vw / this.size.w;
    s = this.mode === "contain" ? Math.min(s, vh / this.size.h) : Math.min(s, 1);
    return clamp(s, 0.05, MAX);
  };
  Viewer.prototype.fit = function () {
    var s = this.fitScale();
    this.scale = s;
    this.x = Math.round((this.vp.clientWidth - this.size.w * s) / 2);
    this.y = this.mode === "contain" ? Math.round((this.vp.clientHeight - this.size.h * s) / 2) : PAD;
    this.atFit = true; this.apply();
  };
  Viewer.prototype.apply = function () {
    this.canvas.style.transform = "translate(" + this.x + "px, " + this.y + "px) scale(" + this.scale + ")";
    if (this.onChange) this.onChange(this.scale);
  };
  Viewer.prototype.constrain = function () {
    var vw = this.vp.clientWidth, vh = this.vp.clientHeight, cw = this.size.w * this.scale, ch = this.size.h * this.scale, m = 80;
    this.x = clamp(this.x, m - cw, vw - m); this.y = clamp(this.y, m - ch, vh - m);
  };
  Viewer.prototype.zoomTo = function (s, cx, cy) {
    s = clamp(s, Math.min(this.fitScale(), 1) * 0.5, MAX);
    if (cx == null) { cx = this.vp.clientWidth / 2; cy = this.vp.clientHeight / 2; }
    var k = s / this.scale;
    this.x = cx - (cx - this.x) * k; this.y = cy - (cy - this.y) * k; this.scale = s;
    this.atFit = false; this.constrain(); this.apply();
  };
  Viewer.prototype.zoomBy = function (k, cx, cy) { this.zoomTo(this.scale * k, cx, cy); };
  Viewer.prototype.refresh = function () { if (this.atFit) this.fit(); else { this.constrain(); this.apply(); } };
  Viewer.prototype.bind = function () {
    var self = this, vp = this.vp, drag = null;
    var local = function (e) { var r = vp.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    vp.addEventListener("wheel", function (e) {
      if (self.mode !== "contain" && !e.ctrlKey && !e.metaKey) return; // 본문에선 Ctrl/⌘+휠만 확대(페이지 스크롤 보존)
      e.preventDefault();
      var p = local(e); self.zoomBy(Math.exp(-e.deltaY * (e.ctrlKey ? 0.005 : 0.0015)), p.x, p.y);
    }, { passive: false });
    vp.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      drag = { id: e.pointerId, px: e.clientX, py: e.clientY, x: self.x, y: self.y };
      vp.setPointerCapture(e.pointerId); vp.classList.add("is-dragging");
    });
    vp.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      self.x = drag.x + (e.clientX - drag.px); self.y = drag.y + (e.clientY - drag.py);
      self.atFit = false; self.constrain(); self.apply();
    });
    var end = function (e) { if (drag && e.pointerId === drag.id) { drag = null; vp.classList.remove("is-dragging"); } };
    vp.addEventListener("pointerup", end); vp.addEventListener("pointercancel", end);
    vp.addEventListener("dblclick", function (e) { var p = local(e); self.zoomBy(1.5, p.x, p.y); });
    vp.addEventListener("keydown", function (e) {
      var k = e.key, done = true;
      if (k === "+" || k === "=") self.zoomBy(STEP); else if (k === "-" || k === "_") self.zoomBy(1 / STEP);
      else if (k === "0") self.fit(); else done = false;
      if (done) e.preventDefault();
    });
  };
  function toolbar(v, hint, extra) {
    var bar = el("div", "dg-toolbar");
    bar.appendChild(el("span", "dg-hint", hint));
    bar.appendChild(btn("−", "축소", function () { v.zoomBy(1 / STEP); }));
    var lv = el("span", "dg-zoom", "100%"); lv.setAttribute("aria-live", "polite"); bar.appendChild(lv);
    bar.appendChild(btn("+", "확대", function () { v.zoomBy(STEP); }));
    bar.appendChild(btn("맞춤", "화면에 맞추기", function () { v.fit(); }));
    bar.appendChild(el("span", "dg-sep"));
    extra.forEach(function (b) { bar.appendChild(b); });
    v.onChange = function (s) { lv.textContent = Math.round(s * 100) + "%"; };
    return bar;
  }
  function modal() {
    var root = el("div", "dg-modal"); root.hidden = true; root.setAttribute("role", "dialog"); root.setAttribute("aria-modal", "true");
    var head = el("div", "dg-modal-head"), title = el("p", "dg-modal-title"), vp = el("div", "dg-viewport");
    vp.tabIndex = 0; vp.setAttribute("aria-label", "그림 전체 화면. 끌어서 이동, 휠로 확대, Esc로 닫기");
    var v = new Viewer(vp, "contain"), st = null;
    function close() {
      if (!st) return;
      st.src.setSvg(st.svg, st.size, st.src.kind); st.src.apply();
      root.hidden = true; document.body.classList.remove("dg-modal-open");
      if (st.focus && st.focus.focus) st.focus.focus(); st = null;
    }
    function open(src, t) {
      if (st) close();
      st = { src: src, svg: src.svg, size: src.size, focus: document.activeElement };
      title.textContent = t; root.hidden = false; document.body.classList.add("dg-modal-open");
      v.setSvg(src.svg, src.size, src.kind); v.fit(); vp.focus();
    }
    head.appendChild(title);
    head.appendChild(toolbar(v, "끌어서 이동 · 휠 확대 · Esc 닫기", [btn("닫기", "전체 화면 닫기 (Esc)", close)]));
    root.appendChild(head); root.appendChild(vp); document.body.appendChild(root);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && st) { e.preventDefault(); close(); } });
    window.addEventListener("resize", function () { if (st) v.refresh(); });
    return { open: open };
  }
  function figures() {
    var m = null, list = [];
    document.querySelectorAll(".seq, .diagram").forEach(function (box) {
      var svg = box.querySelector("svg"), vb = svg && svg.viewBox && svg.viewBox.baseVal;
      if (!vb || !vb.width) return;
      if (!m) m = modal();
      var size = { w: vb.width, h: vb.height };
      box.classList.add("panel");
      var vp = el("div", "dg-viewport"); vp.tabIndex = 0;
      vp.setAttribute("aria-label", "그림. 끌어서 이동, Ctrl 또는 ⌘와 휠로 확대, 두 번 눌러 확대");
      box.appendChild(vp);
      var v = new Viewer(vp, "width"); v.setSvg(svg, size, box.classList.contains("seq") ? "seq" : "diagram");
      v.layout = function () {
        var s = Math.min(1, Math.max(1, vp.clientWidth - PAD * 2) / size.w);
        vp.style.height = Math.round(size.h * s + PAD * 2) + "px"; this.refresh();
      };
      var sec = box.closest("section"), h = sec && sec.querySelector("h2");
      var t = (h ? h.textContent : document.title).trim();
      box.insertBefore(toolbar(v, "끌어서 이동 · Ctrl/⌘+휠 확대", [btn("전체 화면", "전체 화면으로 보기", function () { m.open(v, t); })]), vp);
      v.layout(); list.push(v);
    });
    relayout = function () { list.forEach(function (v) { if (v.vp.offsetParent) v.layout(); }); };
    window.addEventListener("resize", relayout);
    document.addEventListener("toggle", function () { relayout(); }, true); // 접힌 곳 안 그림은 펼칠 때 다시 잰다
  }
  var relayout = function () {};
  // 탭: 한 번에 한 묶음, 주소 hash로 기억(#묶음 이름 또는 절 id), 처음은 첫 탭
  function tabs() {
    var bar = document.querySelector(".tabs"), page = document.querySelector(".page");
    var go = function (id) { var g = id && document.getElementById(id); if (g) g.scrollIntoView(); };
    if (!bar) { if (location.hash) go(location.hash.slice(1)); return; }
    var btns = Array.prototype.slice.call(bar.querySelectorAll('[role="tab"]'));
    function select(part, focus) {
      page.setAttribute("data-tab", part);
      btns.forEach(function (b) {
        var on = b.getAttribute("aria-controls") === part;
        b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1;
        if (on && focus) b.focus();
      });
      relayout(); spy();
    }
    function fromHash() {
      var h = location.hash.slice(1), part = btns[0].getAttribute("aria-controls"), target = null;
      if (h && document.getElementById("part-" + h)) part = "part-" + h;
      else if (h) {
        target = document.getElementById(h);
        var p = target && target.closest(".part");
        if (p) part = p.id;
      }
      select(part, false);
      if (target) target.scrollIntoView();
      spy();
    }
    page.classList.add("has-tabs");
    btns.forEach(function (b, i) {
      b.addEventListener("click", function () {
        var part = b.getAttribute("aria-controls");
        select(part, false);
        history.replaceState(null, "", "#" + part.slice(5));
      });
      b.addEventListener("keydown", function (e) {
        var j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: btns.length - 1 }[e.key];
        if (j == null) return;
        e.preventDefault();
        var n = btns[(j + btns.length) % btns.length];
        select(n.getAttribute("aria-controls"), true);
        history.replaceState(null, "", "#" + n.getAttribute("aria-controls").slice(5));
      });
    });
    window.addEventListener("hashchange", fromHash);
    fromHash();
  }
  // 사이드바: 지금 읽는 절 표시(스크롤 위치 기준), 누른 항목은 바로 표시
  var spy = function () {};
  function sideSpy() {
    var side = document.querySelector(".side");
    if (!side) return;
    var links = Array.prototype.slice.call(side.querySelectorAll('a[href^="#"]'));
    var mark = function (a) {
      links.forEach(function (x) { x.classList.toggle("is-current", x === a); if (x === a) x.setAttribute("aria-current", "true"); else x.removeAttribute("aria-current"); });
      if (!a || side.scrollHeight <= side.clientHeight) return;
      var r = a.getBoundingClientRect(), b = side.getBoundingClientRect();
      if (r.top < b.top + 8) side.scrollTop -= b.top + 8 - r.top;
      else if (r.bottom > b.bottom - 8) side.scrollTop += r.bottom - (b.bottom - 8);
    };
    spy = function () {
      var cur = null;
      links.forEach(function (a) {
        if (!a.offsetParent) return;
        var t = document.getElementById(a.getAttribute("href").slice(1));
        if (t && t.offsetParent && t.getBoundingClientRect().top <= 120) cur = a;
      });
      var shown = links.filter(function (a) { return a.offsetParent; });
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2 && shown.length) cur = shown[shown.length - 1]; // 끝까지 내리면 마지막 절
      if (!cur) cur = shown[0] || null;
      mark(cur);
    };
    links.forEach(function (a) { a.addEventListener("click", function () { mark(a); }); });
    var tick = false;
    window.addEventListener("scroll", function () {
      if (tick) return; tick = true;
      requestAnimationFrame(function () { tick = false; spy(); });
    }, { passive: true });
    spy();
  }
  function toTop() {
    var b = el("button", "to-top", "TOP"); b.type = "button"; b.setAttribute("aria-label", "맨 위로");
    b.addEventListener("click", function () {
      var smooth = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
      window.scrollTo({ top: 0, behavior: smooth ? "smooth" : "auto" });
    });
    document.body.appendChild(b);
    var up = function () { b.classList.toggle("is-visible", window.scrollY > window.innerHeight * 0.8); };
    window.addEventListener("scroll", up, { passive: true }); up();
  }
  function setup() { theme(); figures(); sideSpy(); tabs(); toTop(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", setup); else setup();
})();
</script>'''
