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
