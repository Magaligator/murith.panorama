// Section « Avis Google » des 6 pages d'accueil (FR EN DE IT ES PT).
//
//   node _build/avis_google.mjs           → régénère le HTML depuis data/avis-google.json
//   node _build/avis_google.mjs --fetch   → interroge d'abord Google Places (variable GOOGLE_PLACES_API_KEY),
//                                           ajoute les NOUVEAUX avis 5 étoiles (traduits par Google dans les 6 langues),
//                                           met à jour la note et le nombre d'avis, puis régénère le HTML.
//
// Lancé chaque jour par .github/workflows/avis-google.yml ; sans clé API, seule la régénération a lieu.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(root, 'data', 'avis-google.json');
const PAGES = { fr: 'index.html', en: 'en/index.html', de: 'de/index.html', it: 'it/index.html', es: 'es/index.html', pt: 'pt/index.html' };
const LANGS = Object.keys(PAGES);
const QUOTES = { fr: ['« ', ' »'], en: ['“', '”'], de: ['«', '»'], it: ['« ', ' »'], es: ['«', '»'], pt: ['«', '»'] };

const data = JSON.parse(fs.readFileSync(DATA, 'utf8'));
const { max = 8, minChars = 20, maxChars = 300 } = data.display || {};

const strip = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

/** « Claire-Esther Pakutu (Chancy) » → « Claire-Esther P. » */
function shortName(displayName = '') {
  const p = displayName.replace(/\(.*?\)/g, '').trim().split(/\s+/).filter(Boolean);
  if (!p.length) return 'Anonyme';
  if (p.length === 1) return cap(p[0]);
  return `${cap(p[0])} ${p[p.length - 1][0].toUpperCase()}.`;
}

/** Nettoie (emojis, espaces) et coupe proprement à maxChars. */
function clean(text = '') {
  let t = text.replace(/[\p{Extended_Pictographic}️‍]/gu, '').replace(/\s+/g, ' ').trim();
  if (t.length > maxChars) {
    t = t.slice(0, maxChars);
    t = t.slice(0, t.lastIndexOf(' ')).replace(/[,;:\s-]+$/, '') + ' …';
  }
  return t;
}

// ───────────────────────── 1. Récupération Google Places (nouveaux avis 5 étoiles) ─────────────────────────
async function places(placeId, lang, key) {
  const r = await fetch(`https://places.googleapis.com/v1/places/${placeId}?languageCode=${lang}`, {
    headers: {
      'X-Goog-Api-Key': key,
      'X-Goog-FieldMask': 'rating,userRatingCount,reviews.name,reviews.rating,reviews.publishTime,reviews.text,reviews.authorAttribution.displayName',
    },
  });
  if (!r.ok) throw new Error(`Google Places ${r.status} : ${(await r.text()).slice(0, 300)}`);
  return r.json();
}

async function resolvePlaceId(key) {
  const r = await fetch('https://places.googleapis.com/v1/places:searchText', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Goog-Api-Key': key, 'X-Goog-FieldMask': 'places.id,places.displayName' },
    body: JSON.stringify({ textQuery: data.searchQuery, languageCode: 'fr' }),
  });
  if (!r.ok) throw new Error(`Recherche du lieu impossible (${r.status}) : ${(await r.text()).slice(0, 300)}`);
  const j = await r.json();
  if (!j.places?.[0]?.id) throw new Error('Aucun lieu trouvé pour « ' + data.searchQuery + ' »');
  return j.places[0].id;
}

async function fetchFromGoogle(key) {
  let placeId = data.placeId;
  let fr;
  try {
    fr = await places(placeId, 'fr', key);
  } catch (e) {
    if (!/ 404 /.test(e.message)) throw e;
    placeId = await resolvePlaceId(key);
    console.log('Place ID corrigé automatiquement :', placeId);
    data.placeId = placeId;
    fr = await places(placeId, 'fr', key);
  }
  if (typeof fr.rating === 'number') data.rating = Math.round(fr.rating * 10) / 10;
  if (fr.userRatingCount) data.count = fr.userRatingCount;

  const known = new Set(data.reviews.map((r) => strip(r.author)));
  const incoming = (fr.reviews || []).filter(
    (r) => r.rating === 5 && clean(r.text?.text).length >= minChars && !known.has(strip(shortName(r.authorAttribution?.displayName))),
  );
  if (!incoming.length) return console.log('Aucun nouvel avis 5 étoiles.');

  const byLang = { fr };
  for (const l of LANGS.filter((l) => l !== 'fr')) byLang[l] = await places(placeId, l, key);
  for (const r of incoming) {
    const text = {};
    for (const l of LANGS) {
      const m = (byLang[l].reviews || []).find((x) => x.name === r.name);
      text[l] = clean(m?.text?.text || r.text.text);
    }
    const author = shortName(r.authorAttribution?.displayName);
    data.reviews.push({ id: r.name, author, rating: 5, date: r.publishTime, text });
    console.log('Nouvel avis 5 étoiles :', author);
  }
  data.reviews.sort((a, b) => b.date.localeCompare(a.date));
  data.reviews = data.reviews.slice(0, 40);
  data.updated = new Date().toISOString().slice(0, 10);
}

if (process.argv.includes('--fetch')) {
  const key = process.env.GOOGLE_PLACES_API_KEY;
  if (!key) console.log('GOOGLE_PLACES_API_KEY absente : pas d’interrogation de Google, régénération seule.');
  else await fetchFromGoogle(key);
  fs.writeFileSync(DATA, JSON.stringify(data, null, 1) + '\n');
}

// ───────────────────────── 2. Régénération de la section dans les 6 pages ─────────────────────────
const hidden = new Set((data.hidden || []).map(strip));
const shown = data.reviews
  .filter((r) => r.rating === 5 && !hidden.has(strip(r.author)) && (r.text.fr || '').length >= minChars)
  .sort((a, b) => b.date.localeCompare(a.date))
  .slice(0, max);
const rating = String(data.rating).replace('.', ',');

let changed = 0;
for (const lang of LANGS) {
  const file = path.join(root, PAGES[lang]);
  const html = fs.readFileSync(file, 'utf8');
  const s = html.indexOf('<section class="section" id="avis">');
  const e = html.indexOf('</section>', s) + '</section>'.length;
  if (s < 0 || e < s) throw new Error(`Section avis introuvable dans ${PAGES[lang]}`);
  let sec = html.slice(s, e);

  const stars = sec.match(/<span aria-label="[^"]*" class="stars" role="img">.*?<\/span>/s)?.[0];
  const label = sec.match(/<div class="rv-by">.*?<small>(.*?)<\/small>/s)?.[1];
  if (!stars || !label) throw new Error(`Modèle d'avis introuvable dans ${PAGES[lang]}`);
  const [qo, qc] = QUOTES[lang];

  const items = shown
    .map((r) => {
      const t = clean(r.text[lang] || r.text.fr);
      return `<div class="s-item"><article class="card rv-card">${stars}<p class="rv-t">${qo}${esc(t)}${qc}</p><div class="rv-by"><span class="rv-av">${esc(r.author[0].toUpperCase())}</span><div><b>${esc(r.author)}</b><small>${label}</small></div></div></article></div>`;
    })
    .join('');

  sec = sec
    .replace(/(<div class="gr-score">.*?<b>)[^<]*(<\/b>)/s, `$1${rating}$2`)
    .replace(/(<div class="gr-score">.*?<\/span><span>)\d+/s, `$1${data.count}`)
    .replace(/(class="btn btn-primary"[^>]*>[^<]*?)\d+/, `$1${data.count}`)
    .replace(/(class="s-track"[^>]*>).*?(<\/div><div class="s-ctrl">)/s, (_, a, b) => a + items + b);

  const out = html.slice(0, s) + sec + html.slice(e);
  if (out !== html) {
    fs.writeFileSync(file, out);
    changed++;
  }
}
console.log(`Avis Google : ${shown.length} avis affichés, note ${rating}, ${data.count} avis — ${changed} page(s) modifiée(s).`);
