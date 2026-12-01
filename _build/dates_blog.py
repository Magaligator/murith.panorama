#!/usr/bin/env python3
"""Dates des articles du blog (affichage dans les cartes + articles, et données structurées Article), 6 langues. Idempotent.
  prévoyance-funeraire-geneve : 10 septembre 2026   |  cout-rapatriement-corps : 10 août 2026
  deces-proche-suisse-10-etapes : 21 mai 2026 (inchangé) | cout-obseques-geneve : 25 novembre 2026 (inchangé)
Usage : python3 _build/dates_blog.py"""
import glob, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LABEL = {  # slug -> langue -> libellé affiché (le jour et le mois ; l'année est dans les données structurées)
 'prevoyance-funeraire-geneve': dict(fr='10 septembre', en='10 September', de='10. September', it='10 settembre', es='10 de septiembre', pt='10 de setembro'),
 'cout-rapatriement-corps':     dict(fr='10 août', en='10 August', de='10. August', it='10 agosto', es='10 de agosto', pt='10 de agosto'),
}
ISO = {'prevoyance-funeraire-geneve': '2026-09-10T09:00:00+02:00', 'cout-rapatriement-corps': '2026-08-10T09:00:00+02:00',
       'cout-obseques-geneve': '2026-11-25T09:00:00+01:00'}
changed = 0
for f in sorted(glob.glob('*.html') + glob.glob('??/*.html') + glob.glob('blog/*.html') + glob.glob('??/blog/*.html')):
    h = open(f, encoding='utf-8').read(); o = h
    lang = f.split('/')[0] if f[2:3] == '/' else 'fr'
    # 1. cartes d'articles (liste du blog, accueil, « À lire aussi »)
    META = r'(<div class="meta">(?:<span class="tag feat-tag">[^<]*</span>)?<span class="tag">[^<]*</span><span>)[^<]*(</span>)'
    def card(m):
        slug = m.group(1)
        if slug not in LABEL: return m.group(0)
        return re.sub(META, lambda x: x.group(1) + LABEL[slug][lang] + x.group(2), m.group(0), count=1)
    h = re.sub(r'<a class="post[^"]*"[^>]*?href="(?:/[a-z]{2})?/blog/([a-z0-9-]+)".*?</a>', card, h, flags=re.S)
    # 2. page d'un article : libellé dans l'en-tête + dates Article du JSON-LD
    m = re.search(r'(?:^|/)blog/([a-z0-9-]+)\.html$', f)
    if m and m.group(1) in ISO:
        slug = m.group(1)
        if slug in LABEL:
            i = h.find('post-hero-sec')
            h = h[:i] + re.sub(r'(<div class="meta"><span class="tag">[^<]*</span><span>)[^<]*(</span>)', lambda x: x.group(1) + LABEL[slug][lang] + x.group(2), h[i:], count=1)
        h = re.sub(r'("datePublished":")[^"]*(")', r'\g<1>' + ISO[slug] + r'\g<2>', h)
        h = re.sub(r'("dateModified":")[^"]*(")', r'\g<1>' + ISO[slug] + r'\g<2>', h)
    if h != o:
        open(f, 'w', encoding='utf-8').write(h); changed += 1
print(changed, 'fichier(s) modifié(s)')


# ───────────── Ordre des cartes : le dernier article écrit toujours en premier ─────────────
# Date de référence = datePublished de l'article (données structurées). S'applique à la liste du blog (6 langues),
# au carrousel de l'accueil (6 langues) et aux « À lire aussi » de chaque article. Dans la liste du blog, la grande
# carte « à la une » est toujours la plus récente. Un article absent du carrousel de l'accueil y est ajouté.
from datetime import datetime
def _pub():
    out = {}
    for f in glob.glob('blog/*.html'):
        m = re.search(r'"datePublished":"([^"]+)"', open(f, encoding='utf-8').read())
        if m: out[os.path.basename(f)[:-5]] = datetime.fromisoformat(m.group(1))
    return out
PUB = _pub()
CARD = re.compile(r'<a class="post[^"]*"[^>]*?href="(?:/[a-z]{2})?/blog/([a-z0-9-]+)".*?</a>', re.S)
FEAT_TAG = re.compile(r'<span class="tag feat-tag">[^<]*</span>')

def _plain(card):          # carte sans « à la une »
    card = FEAT_TAG.sub('', card)
    return card.replace('class="post feat reveal"', 'class="post reveal"', 1)

def _make_feat(card, label):
    card = card.replace('class="post reveal"', 'class="post feat reveal"', 1)
    return re.sub(r'(<div class="meta">)', r'\1<span class="tag feat-tag">' + label + '</span>', card, count=1)

def reorder_lists(h):
    pos = 0
    while True:
        i = h.find('<div class="blog-list', pos)
        if i < 0: return h
        head_end = h.find('>', i) + 1
        is_rel = ' rel' in h[i:head_end]
        m = re.compile(r'(?:<h2 class="sr">[^<]*</h2>)?').match(h, head_end)
        start = m.end(); cards = []; p = start
        while True:
            c = CARD.match(h, p)
            if not c: break
            cards.append(c.group(0)); p = c.end()
        if not cards: pos = head_end; continue
        slugs = [CARD.match(c).group(1) for c in cards]
        if any(s not in PUB for s in slugs): pos = p; continue
        label = (FEAT_TAG.search(''.join(cards)) or re.search(r'()', '')).group(0) if not is_rel else ''
        flabel = re.sub(r'<[^>]+>', '', label)
        order = sorted(range(len(cards)), key=lambda k: PUB[slugs[k]], reverse=True)
        new = []
        for rank, k in enumerate(order):
            c = _plain(cards[k])
            c = re.sub(r'(style="--d:)[^"]*(")', lambda x: x.group(1) + f'{rank * 0.08:.2f}s' + x.group(2), c, count=1)
            if rank == 0 and flabel and not is_rel: c = _make_feat(c, flabel)
            new.append(c)
        h = h[:start] + ''.join(new) + h[p:]
        pos = start + len(''.join(new))

ITEM = re.compile(r'<div class="s-item">(<a class="post"[^>]*?href="(?:/[a-z]{2})?/blog/([a-z0-9-]+)".*?</a>)</div>', re.S)
def reorder_home(h, list_page):
    m = re.search(r'(class="s-track"[^>]*>)((?:<div class="s-item"><a class="post".*?</a></div>)+)(</div><div class="s-ctrl">)', h, re.S)
    if not m: return h
    items = {x.group(2): x.group(1) for x in ITEM.finditer(m.group(2))}
    if any(s not in PUB for s in items): return h
    if os.path.exists(list_page):                       # ajoute les articles absents (copie de la carte de la liste du blog)
        lp = open(list_page, encoding='utf-8').read()
        for c in CARD.finditer(lp):
            slug = c.group(1)
            if slug in PUB and slug not in items:
                card = _plain(c.group(0)); card = re.sub(r' style="--d:[^"]*"', '', card).replace('class="post reveal"', 'class="post"', 1)
                items[slug] = card
    ordered = sorted(items, key=lambda s: PUB[s], reverse=True)
    body = ''.join(f'<div class="s-item">{items[s]}</div>' for s in ordered)
    return h[:m.start(2)] + body + h[m.end(2):]

reordered = 0
for f in sorted(glob.glob('*.html') + glob.glob('??/*.html') + glob.glob('blog/*.html') + glob.glob('??/blog/*.html')):
    h = open(f, encoding='utf-8').read(); o = h
    lang_dir = f.split('/')[0] + '/' if f[2:3] == '/' else ''
    if os.path.basename(f) in ('blog.html', 'index.html') or '/blog/' in f or f.startswith('blog/'):
        h = reorder_lists(h)
    if os.path.basename(f) == 'index.html':
        h = reorder_home(h, lang_dir + 'blog.html')
    if h != o:
        open(f, 'w', encoding='utf-8').write(h); reordered += 1
print(reordered, 'fichier(s) réordonné(s)')
