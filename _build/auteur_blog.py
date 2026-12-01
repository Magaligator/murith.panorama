#!/usr/bin/env python3
"""Signe tous les articles de blog (6 langues) : Jean-Marc Murith, spécialiste funéraire (brevet en pompes funèbres).
Ajoute (ou rafraîchit) : « Par … » dans la ligne d'infos du haut, un encadré auteur en bas, l'auteur (Person) dans le JSON-LD Article.
Idempotent : relançable sans doubler la signature. Usage : python3 _build/auteur_blog.py"""
import glob, html, re, sys, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

NAME = 'Jean-Marc Murith'
PERSON_ID = 'https://www.murith.ch/conseillers#jean-marc-murith'
PHOTO = '/img/conseiller-jean-marc-murith-v2-480.webp'
T = {  # par, label, role, bio, alt, jobTitle, description (JSON-LD), prefixe de langue
 'fr': dict(by='Par', label='Article rédigé par', role='Spécialiste funéraire avec brevet fédéral',
            bio='Maison Murith, pompes funèbres à Genève depuis 1888. Formateur officiel au sein de l’Association Suisse des Services Funéraires (ASSF).',
            alt='Jean-Marc Murith, spécialiste funéraire – Maison Murith, Genève', job='Spécialiste funéraire',
            desc='Spécialiste funéraire avec brevet fédéral, Maison Murith, Genève.', pre=''),
 'en': dict(by='By', label='Article written by', role='Funeral specialist with Swiss federal professional certificate (brevet fédéral)',
            bio='Maison Murith, funeral directors in Geneva since 1888. Official trainer at the Swiss Association of Funeral Services (ASSF).',
            alt='Jean-Marc Murith, funeral specialist – Maison Murith, Geneva', job='Funeral specialist',
            desc='Funeral specialist with Swiss federal professional certificate (brevet fédéral), Maison Murith, Geneva.', pre='/en'),
 'de': dict(by='Von', label='Verfasst von', role='Bestattungsspezialist mit eidgenössischem Fachausweis',
            bio='Maison Murith, Bestattungsinstitut in Genf seit 1888. Offizieller Ausbilder beim Schweizerischen Verband der Bestattungsdienste (ASSF).',
            alt='Jean-Marc Murith, Bestattungsspezialist – Maison Murith, Genf', job='Bestattungsspezialist',
            desc='Bestattungsspezialist mit eidgenössischem Fachausweis, Maison Murith, Genf.', pre='/de'),
 'it': dict(by='Di', label='Articolo scritto da', role='Specialista funerario con brevetto federale',
            bio='Maison Murith, pompe funebri a Ginevra dal 1888. Formatore ufficiale presso l\'Associazione Svizzera dei Servizi Funerari (ASSF).',
            alt='Jean-Marc Murith, specialista funerario – Maison Murith, Ginevra', job='Specialista funerario',
            desc='Specialista funerario con brevetto federale, Maison Murith, Ginevra.', pre='/it'),
 'es': dict(by='Por', label='Artículo redactado por', role='Especialista funerario con certificado profesional federal suizo (brevet fédéral)',
            bio='Maison Murith, servicios funerarios en Ginebra desde 1888. Formador oficial de la Asociación Suiza de Servicios Funerarios (ASSF).',
            alt='Jean-Marc Murith, especialista funerario – Maison Murith, Ginebra', job='Especialista funerario',
            desc='Especialista funerario con certificado profesional federal suizo (brevet fédéral), Maison Murith, Ginebra.', pre='/es'),
 'pt': dict(by='Por', label='Artigo redigido por', role='Especialista funerário com certificado profissional federal suíço (brevet fédéral)',
            bio='Maison Murith, serviços funerários em Genebra desde 1888. Formador oficial da Associação Suíça dos Serviços Funerários (ASSF).',
            alt='Jean-Marc Murith, especialista funerário – Maison Murith, Genebra', job='Especialista funerário',
            desc='Especialista funerário com certificado profissional federal suíço (brevet fédéral), Maison Murith, Genebra.', pre='/pt'),
}
e = html.escape
n = 0
for f in sorted(glob.glob('blog/*.html') + glob.glob('??/blog/*.html')):
    lang = f.split('/')[0] if f[2] == '/' else 'fr'
    t = T[lang]
    h = open(f, encoding='utf-8').read()
    orig = h
    url = f"https://www.murith.ch{t['pre']}/conseillers"
    # 0. rafraîchit le texte si déjà signé (rôle, description)
    if 'class="post-author"' in h:
        h = re.sub(r'(<p class="pa-role">).*?(</p>)', lambda m: m.group(1) + e(t['role']) + m.group(2), h, count=1)
        h = re.sub(r'("@id":"%s","name":"%s","jobTitle":"[^"]*","description":")[^"]*(")' % (re.escape(PERSON_ID), NAME),
                   lambda m: m.group(1) + t['desc'] + m.group(2), h, count=1)
    # 1. ligne d'infos du hero : « Par … » (ajoutée seulement si absente)
    if '<span class="by">' not in h:
        i = h.find('post-hero-sec')
        m = re.search(r'<div class="meta">(.*?)</div>', h[i:])
        assert m, f
        new_meta = f'<div class="meta">{m.group(1)}<span class="by">{e(t["by"])} {NAME}</span></div>'
        h = h[:i + m.start()] + new_meta + h[i + m.end():]
    # 2. encadré auteur avant le bouton « Tous les articles » (seulement s'il manque)
    if 'class="post-author"' not in h:
        box = (f'<aside aria-label="{e(t["label"])}" class="post-author"><a class="pa-photo" href="{t["pre"]}/conseillers" tabindex="-1" aria-hidden="true">'
               f'<img alt="{e(t["alt"])}" decoding="async" height="96" loading="lazy" src="{PHOTO}" width="96"/></a>'
               f'<div><p class="pa-by">{e(t["label"])}</p><p class="pa-name"><a href="{t["pre"]}/conseillers">{NAME}</a></p>'
               f'<p class="pa-role">{e(t["role"])}</p><p class="pa-bio">{e(t["bio"])}</p></div></aside>')
        marker = '<div class="btns" style="margin-top:2.6rem">'
        assert h.count(marker) == 1, f
        h = h.replace(marker, box + marker)
    # 3. JSON-LD : auteur = Person (seulement si l'auteur est encore l'entreprise)
    old = '"author":{"@id":"https://www.murith.ch/#entreprise"}'
    if old in h:
        assert h.count(old) == 1, f
        person = ('"author":{"@type":"Person","@id":"%s","name":"%s","jobTitle":"%s","description":"%s","url":"%s",'
                  '"image":"https://www.murith.ch%s","worksFor":{"@id":"https://www.murith.ch/#entreprise"}}'
                  % (PERSON_ID, NAME, t['job'], t['desc'], url, PHOTO))
        h = h.replace(old, person)
    if h != orig:
        open(f, 'w', encoding='utf-8').write(h)
        n += 1
print(n, 'article(s) signé(s) ou mis à jour')
