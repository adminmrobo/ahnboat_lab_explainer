#!/usr/bin/env python3
"""등장인물 소개 접기 (cast_fold) v1.1

시리즈의 첫 페이지에만 등장인물 소개를 펼쳐 두고, 나머지 페이지는
'등장인물 소개 보기' 배너(<details>)로 접는다. 글은 바꾸지 않고 자리만 옮긴다.

접는 것   : 식구 카드(.cast · .crew · .cast-grid · .cast-row · .lc-castwrap), 미공개 식구 버튼과 카드
            (.hiddenrow · .secret · .hiddencast · .xroster), 방청석 카드(.xrole)와 바로 앞 소제목
그대로 둠 : 별명 카드(.nick), 읽는 법·비유, 30분 코스, 오늘의 순서 등 그 밖의 모든 것

사용법: python3 tools/cast_fold.py [--check] [--langs] 페이지.html ...
  - --langs: 한국어 페이지만 적으면 같은 이름의 번역판(이름.en.html, en/이름.html)도 함께 접는다.
    번역판의 자리는 한국어판에서 찾은 순서를 그대로 쓴다.
  - 첫 페이지와, .cast가 그 편의 대화·배역인 페이지(예: 모델 채용 위원회)는 넣지 않는다.
  - 언어는 파일 이름(이름.en.html)으로 정한다. 이미 접힌 페이지는 건너뛴다.
"""
import html as H
import os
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
       '.castfold{display:block;margin:12px 0 18px;padding:0;border:1px solid var(--rule,#d5d8e2);border-radius:14px;background:var(--panel,transparent)}'
       '.castfold>summary{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:0;padding:10px 16px;min-height:44px;cursor:pointer;list-style:none;font-size:16px;font-weight:700;color:inherit;background:none;border:0}'
       '.castfold>summary::-webkit-details-marker{display:none}.castfold>summary::before,.castfold>summary::after{content:none!important}'
       '.castfold>summary:focus-visible{outline:3px solid var(--info,#2f6fde);outline-offset:2px;border-radius:14px}'
       '.castfold .cf-faces{display:inline-flex;gap:2px}.castfold .cf-faces:empty{display:none}'
       '.castfold .cf-faces img{width:36px!important;height:36px!important;min-width:0;max-width:none;object-fit:contain;margin:0!important;padding:0;border:0;border-radius:0;background:none;transform:none;animation:none;position:static}'
       '.castfold .cf-faces .av{width:36px!important;height:36px!important;margin:0;border:0}'
       '.castfold .cf-arrow{margin-left:auto;transition:transform .15s}'
       '.castfold[open] .cf-arrow{transform:rotate(180deg)}'
       '.castfold .cf-hide,.castfold[open] .cf-show{display:none}.castfold[open] .cf-hide{display:inline}'
       '.castfold>.cf-body{padding:4px 16px 16px}'
       '@media (prefers-reduced-motion:reduce){.castfold .cf-arrow{transition:none}}'
       '</style>')
JS = ("<script>/* cast-fold */(function(){var d=document.querySelector('details.castfold');if(!d)return;"
      "function hit(h){if(!h||h.charAt(0)!=='#'||h.length<2)return;var t=document.getElementById(decodeURIComponent(h.slice(1)));if(!t)return;"
      "var s=d.closest('section')||d.parentNode;if(t===s||d.contains(t)||(s.contains(t)&&(t.contains(d)||/^H[1-6]$/.test(t.tagName))))d.open=true;}"
      "document.addEventListener('click',function(e){var a=e.target.closest?e.target.closest('a[href]'):null;if(a)hit(a.getAttribute('href'));});"
      "window.addEventListener('hashchange',function(){hit(location.hash);});hit(location.hash);"
      "var f=d.querySelector('.cf-faces');function fill(){if(f.children.length)return;var n=0;"
      "Array.prototype.forEach.call(d.querySelectorAll('.cf-body img'),function(i){if(n>5)return;var u=i.currentSrc||i.src;if(!u)return;if(i.closest('[hidden],.hiddencast,.hiddenrow,.secret,.xroster,.xrole'))return;"
      "var c=new Image();c.alt='';c.src=u;f.appendChild(c);n++;});}"
      "if(document.readyState==='complete')setTimeout(fill,300);else window.addEventListener('load',function(){setTimeout(fill,300);});})();</script>")

MAIN = r'(?:lc-castwrap|cast(?:-grid|-row)?|crew)'
SIDE = r'(?:hiddenrow|secret|hiddencast|xrole)'
BOX = re.compile(r'<(div|ul|section)\b[^>]*\bclass=["\'](?:%s|%s)(?: [^"\']*)?["\'][^>]*>' % (MAIN, SIDE))
HEAD = re.compile(r'등장인물|식구|사람들|캐릭터|연구원')


def lang_of(path):
    m = re.search(r'\.(en|zh|ja|uz|ru|vi)\.html$|(?:^|/)(en|zh|ja|uz|ru|vi)/', path)
    return (m.group(1) or m.group(2)) if m else 'ko'


def mask(t):
    """스크립트·스타일·주석을 같은 길이의 공백으로 가린다(자리는 그대로)."""
    return re.sub(r'<(script|style|template)\b.*?</\1\s*>|<!--.*?-->', lambda m: ' ' * len(m.group(0)), t, flags=re.S | re.I)


def tag_end(m0, s, tag):
    depth = 0
    for m in re.finditer(r'<%s\b|</%s\s*>' % (tag, tag), m0[s:]):
        depth += -1 if m.group(0)[1] == '/' else 1
        if depth == 0:
            return s + m.end()
    raise ValueError('닫히지 않은 ' + tag)


def boxes(t):
    """[(시작, 끝, 여는 태그, 가장 가까운 앞 제목)]"""
    m0, out, last = mask(t), [], -1
    for m in BOX.finditer(m0):
        if m.start() < last:
            continue
        last = tag_end(m0, m.start(), m.group(1))
        hs = re.findall(r'<h[1-4]\b[^>]*>(.*?)</h[1-4]>', m0[max(0, m.start() - 4000):m.start()], re.S)
        out.append((m.start(), last, m.group(0), re.sub('<[^>]+>', '', hs[-1]).strip() if hs else ''))
    return m0, out


def find(t):
    """소개로 쓴 첫 상자의 번호. 없으면 None."""
    m0, bx = boxes(t)
    for i, (a, b, tag, h) in enumerate(bx):
        if 'aria-hidden="true"' in tag or re.search(r'class=["\'](?:%s|[^"\']*\bterms\b)' % SIDE, tag):
            continue
        if HEAD.search(h) and m0.count('<details', 0, a) == m0.count('</details', 0, a):   # 이미 접힌 곳은 그대로
            return i
    return None


def fold(t, lang='ko', index=None):
    """(새 HTML, 상태). index: 접을 첫 상자의 번호(번역판은 한국어판에서 찾은 번호를 넘긴다)."""
    if 'class="castfold"' in t:
        return t, 'already'
    m0, bx = boxes(t)
    k = find(t) if index is None else index
    if k is None or k >= len(bx):
        return t, 'no-cast'
    s = bx[k][0]
    e = m0.find('</section>', bx[k][1])
    e = e if e > 0 else bx[k][1]
    nh = re.search(r'<h[12]\b', m0[bx[k][1]:e])   # 다음 큰 제목부터는 다른 이야기
    if nh:
        e = bx[k][1] + nh.start()
    spans = []
    for a, b, tag, h in bx[k:]:
        if a >= e:
            break
        if 'terms' in tag:
            continue
        if spans:
            x = re.search(r'<h[34]\b[^>]*>(?:(?!</h[34]>).)*</h[34]>\s*$', m0[spans[-1][1]:a], re.S)
            y = re.search(r'(?:<p\b[^>]*>\s*<button\b(?:(?!</button>).)*</button>\s*</p>|<button\b(?:(?!</button>).)*</button>)\s*$', m0[spans[-1][1]:a], re.S)
            if x or y:
                a = spans[-1][1] + (x or y).start()
        spans.append((a, b))
    body = '\n'.join(t[a:b] for a, b in spans)
    faces, seen = [], set()
    for a, b in spans:
        for im in re.findall(r'<img\b[^>]*>', t[a:b]):
            w = re.search(r'data-(?:who|lx|lc|spr|sprite)="([a-z]+)', im)
            if w and w.group(1) not in seen and not w.group(1).startswith('x') and not re.search(r'\ssrc=', im):
                seen.add(w.group(1))
                faces.append(re.sub(r'\s(?:id|data-big)(?:="[^"]*")?(?=[\s>])', '', re.sub(r'\salt="[^"]*"', ' alt=""', im)))
        if not faces:   # 그림 태그 대신 배경 그림으로 얼굴을 넣는 페이지
            faces = [re.sub(r'\srole="img"|\saria-label="[^"]*"', '', x) for x in re.findall(r'<span class="av [^>]*></span>', t[a:b])]
    show, hide = LABEL[lang]
    det = ('<!-- cast-fold --><details class="castfold"><summary><span class="cf-faces" aria-hidden="true">%s</span>'
           '<span class="cf-show">%s</span><span class="cf-hide">%s</span><span class="cf-arrow" aria-hidden="true">▾</span></summary>'
           '<div class="cf-body">%s</div></details><!-- /cast-fold -->') % (''.join(faces[:6]), H.escape(show), H.escape(hide), body)
    out, pos = [t[:s], det], spans[0][1]
    for a, b in spans[1:]:
        out.append(t[pos:a])
        pos = b
    out.append(t[pos:])
    t = ''.join(out)
    m0 = mask(t)
    hd, bd = m0.find('</head>'), m0.rfind('</body>')
    if hd < 0 or bd < 0:
        raise ValueError('head 또는 body 닫는 태그가 없음')
    return t[:hd] + CSS + t[hd:bd] + JS + t[bd:], 'folded'


def siblings(path):
    d, f = os.path.split(path)
    for g in ('en', 'zh', 'ja', 'uz', 'ru', 'vi'):
        parts = path.split('/')
        c = [os.path.join(d, f[:-5] + '.%s.html' % g)] + ['/'.join(parts[:i] + [g] + parts[i:]) for i in range(len(parts))]
        for x in c:
            if os.path.exists(x):
                yield x


def read(p):
    with open(p, encoding='utf-8', newline='') as f:
        return f.read()


def main(argv):
    check, langs, bad = '--check' in argv, '--langs' in argv, 0
    for p in [a for a in argv if not a.startswith('--')]:
        ko = read(p)
        k = find(ko) if 'class="castfold"' not in ko else None
        sig = [re.search(r'class=["\']([^"\']*)', b[2]).group(1) for b in boxes(ko)[1]]
        for q in [p] + (list(siblings(p)) if langs else []):
            t = ko if q == p else read(q)
            try:
                if q != p and [re.search(r'class=["\']([^"\']*)', b[2]).group(1) for b in boxes(t)[1]] != sig:
                    n, st = t, '확인필요'
                    bad = 1
                else:
                    n, st = fold(t, lang_of(q), k)
            except ValueError as x:
                n, st, bad = t, '오류: %s' % x, 1
            if n != t and not check:
                with open(q, 'w', encoding='utf-8', newline='') as f:
                    f.write(n)
            print('%-10s %s' % (st, q))
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
