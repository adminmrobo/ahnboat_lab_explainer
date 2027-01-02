#!/usr/bin/env python3
"""등장인물 소개 접기 (cast_fold) v1.0

시리즈의 첫 페이지에만 등장인물 소개를 펼쳐 두고, 나머지 페이지는
'등장인물 소개 보기' 배너(<details>)로 접는다. 글은 바꾸지 않고 자리만 옮긴다.

접는 것   : 식구 카드(.cast), 미공개 식구 버튼(.hiddenrow), 방청석 카드(.xrole)와 바로 앞 소제목
그대로 둠 : 별명 카드(.nick), 읽는 법·비유, 30분 코스, 오늘의 순서 등 그 밖의 모든 것

사용법: python3 tools/cast_fold.py [--check] 페이지.html ...
  - 첫 페이지와, .cast가 그 편의 대화·배역인 페이지(예: 모델 채용 위원회)는 넣지 않는다.
  - 언어는 파일 이름(이름.en.html)으로 정한다. 이미 접힌 페이지는 건너뛴다.
"""
import html as H
import re
import sys

LABEL = {  # (접혔을 때, 펼쳤을 때)
    'ko': ('등장인물 소개 보기', '등장인물 소개 접기'),
    'en': ('Meet the characters', 'Hide the character intro'),
    'zh': ('查看登场人物介绍', '收起登场人物介绍'),
    'ja': ('登場人物の紹介を見る', '登場人物の紹介を閉じる'),
    'uz': ('Qahramonlar bilan tanishish', 'Qahramonlar tanishuvini yopish'),
    'ru': ('Познакомиться с персонажами', 'Скрыть персонажей'),
    'vi': ('Xem giới thiệu nhân vật', 'Thu gọn giới thiệu nhân vật'),
}
CSS = ('<style>/* cast-fold */'
       '.castfold{margin:12px 0 18px;border:1px solid var(--rule,#d5d8e2);border-radius:14px;background:var(--panel,#fff)}'
       '.castfold>summary{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:10px 16px;min-height:44px;cursor:pointer;list-style:none;font-size:16px;font-weight:700;color:inherit}'
       '.castfold>summary::-webkit-details-marker{display:none}'
       '.castfold>summary:focus-visible{outline:3px solid var(--info,#2f6fde);outline-offset:2px;border-radius:14px}'
       '.castfold .cf-faces{display:inline-flex;gap:2px}'
       '.castfold .cf-faces img{width:36px;height:36px;object-fit:contain;margin:0;transform:none}'
       '.castfold .cf-arrow{margin-left:auto;transition:transform .15s}'
       '.castfold[open] .cf-arrow{transform:rotate(180deg)}'
       '.castfold .cf-hide,.castfold[open] .cf-show{display:none}.castfold[open] .cf-hide{display:inline}'
       '.castfold>.cf-body{padding:4px 16px 16px}'
       '@media (prefers-reduced-motion:reduce){.castfold .cf-arrow{transition:none}}'
       '</style>')
JS = ("<script>/* cast-fold */(function(){var d=document.querySelector('details.castfold');if(!d)return;"
      "var s=d.closest('section');var h=s&&s.id?'#'+s.id:'';if(!h)return;"
      "function go(){if(location.hash===h)d.open=true;}"
      "document.addEventListener('click',function(e){var a=e.target.closest?e.target.closest('a[href]'):null;"
      "if(a){if(a.getAttribute('href')===h)d.open=true;}});"
      "window.addEventListener('hashchange',go);go();})();</script>")


def lang_of(path):
    m = re.search(r'\.(en|zh|ja|uz|ru|vi)\.html$', path)
    return m.group(1) if m else 'ko'


def div_end(t, s):
    """t[s]에서 시작하는 <div>가 닫히는 자리."""
    depth = 0
    for m in re.finditer(r'<div\b|</div\s*>', t[s:]):
        depth += 1 if m.group(0).startswith('<div') else -1
        if depth == 0:
            return s + m.end()
    raise ValueError('닫히지 않은 div')


def fold(t, lang='ko'):
    """(새 HTML, 상태)를 돌려준다."""
    if 'class="castfold"' in t:
        return t, 'already'
    first = re.search(r'<div class="cast(?: [^"]*)?"', t)
    if not first:
        return t, 'no-cast'
    s = t.rfind('<section', 0, first.start())
    e = t.find('</section>', first.start())
    if s < 0 or e < 0 or t.find('</section>', s, first.start()) >= 0:
        raise ValueError('등장인물 구역을 찾지 못함')
    sec = t[s:e]
    spans = []
    for m in re.finditer(r'<div class="(cast|hiddenrow|xrole)(?: [^"]*)?"', sec):
        a = m.start()
        if spans and a < spans[-1][1]:
            continue
        b = div_end(sec, a)
        h = re.search(r'<h3[^>]*>(?:(?!</h3>).)*</h3>\s*$', sec[:a], re.S)
        if h:
            a = h.start()
        spans.append((a, b))
    body = '\n'.join(sec[a:b] for a, b in spans)
    faces, seen = [], set()
    for a, b in spans:
        for im in re.findall(r'<img\b[^>]*>', sec[a:b]):
            w = re.search(r'data-(?:who|lx)="(\w+)"', im)
            if w and w.group(1) not in seen and not w.group(1).startswith('x') and 'src=' not in im:
                seen.add(w.group(1))
                faces.append(im)
    show, hide = LABEL[lang]
    det = ('<!-- cast-fold --><details class="castfold"><summary><span class="cf-faces" aria-hidden="true">%s</span>'
           '<span class="cf-show">%s</span><span class="cf-hide">%s</span><span class="cf-arrow" aria-hidden="true">▾</span></summary>'
           '<div class="cf-body">%s</div></details><!-- /cast-fold -->') % (''.join(faces), H.escape(show), H.escape(hide), body)
    out, pos = [], 0
    for i, (a, b) in enumerate(spans):
        out.append(sec[pos:a])
        if i == 0:
            out.append(det)
        pos = b
    out.append(sec[pos:])
    t = t[:s] + ''.join(out) + t[e:]
    hd = t.index('</head>')
    t = t[:hd] + CSS + t[hd:]
    bd = t.rindex('</body>')
    return t[:bd] + JS + t[bd:], 'folded'


def main(argv):
    check = '--check' in argv
    bad = 0
    for p in [a for a in argv if not a.startswith('--')]:
        with open(p, encoding='utf-8', newline='') as f:
            t = f.read()
        try:
            n, st = fold(t, lang_of(p))
        except ValueError as x:
            n, st = t, '오류: %s' % x
            bad = 1
        if n != t and not check:
            with open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(n)
        print('%-10s %s' % (st, p))
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
