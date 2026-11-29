# Murith — site de production (design Panorama)

Racine du site : ce dossier (FR) + `en/`, `de/`, `es/`, `pt/`. Hébergement prévu : Vercel (`vercel.json`, URLs propres sans `.html`).

- Tester en local (imite Vercel) : `node dev-server.mjs 3000`
- Contrôle SEO automatique : `node check-seo.mjs` (échoue en cas d'erreur bloquante)
- CSS / JS : éditer `_src/style.css` et `_src/app.js`, puis `node _build/minify.mjs` (génère `style.css` et `app.js`)
- Non déployés (`.vercelignore`) : `_archive-wix/`, `_build/`, `_img-src/` (originaux), documents de suivi SEO

Suivi : `PLAN-SEO-MURITH.md`, `CHANGELOG-SEO.md`, `QUESTIONS-MURITH.md`, `INVENTAIRE-URLS.csv`.
Réalisé par Magali Tshikudi - Websituation · © www.websituation.ch

## Dépôt de référence et publication (GitHub Pages)

- Ce dépôt (`main`) est la source de référence du site Murith Panorama.
- GitHub Pages sert la branche `gh-pages`, générée depuis `main` : `node _build/pages.mjs <dossier>` corrige les chemins (`/murith.panorama/…`) et force `noindex`. Pousser le contenu du dossier généré sur `gh-pages`, puis lancer un build Pages.
- Mise en ligne définitive (Vercel ou domaine propre) : déployer `main` tel quel (chemins à la racine, balises SEO d'origine).

## Langues (ordre : FR, EN, DE, IT, ES, PT)

- L'italien (`it/`) est généré depuis les pages françaises : `_build/it/build_it.py` (dictionnaire de traduction `_build/it/it_dict.json`). Après toute modification d'un texte français, ajouter sa traduction dans le dictionnaire puis relancer le script (Python avec `beautifulsoup4`).
- PDF de la check-list : `docs/checklist-formalites-deces-<langue>.pdf`.

## Avis Google (section « Ils nous ont fait confiance » de l'accueil)

- Données : `data/avis-google.json` (note, nombre d'avis, avis 5 étoiles avec leur texte dans les 6 langues).
- Régénération du HTML des 6 pages d'accueil : `node _build/avis_google.mjs` (à relancer après toute modification du JSON).
- **Mise à jour automatique** : `.github/workflows/avis-google.yml` tourne chaque jour à 05:00 UTC (et à la demande via l'onglet *Actions → Avis Google → Run workflow*).
  Il interroge Google Places (API « Places API (New) »), ajoute les nouveaux avis **5 étoiles** (texte traduit par Google en FR/EN/DE/IT/ES/PT), met à jour la note et le nombre d'avis, puis pousse sur `main` (Vercel redéploie).
- Prérequis : secret GitHub `GOOGLE_PLACES_API_KEY` (clé Google Cloud avec « Places API (New) » activée). Sans clé, le workflow ne fait rien.
- Limite : Google Places ne renvoie que 5 avis par appel (les plus pertinents). Les avis déjà vus restent mémorisés dans le JSON.
- Masquer un avis : ajouter son nom affiché (ex. `"Lee G."`) dans `"hidden"` du JSON puis relancer le script.
- Affichage : 8 avis max, 20 caractères min, texte coupé à 300 caractères (réglable dans `"display"`).
