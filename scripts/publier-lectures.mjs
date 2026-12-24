// Publication automatique des Lectures (décision de Lila du 23/12/2026 : un article le mardi matin, sans action de sa part).
// Lancé par .github/workflows/publier-lectures.yml. Pour chaque article de a-paraitre/a-paraitre.json dont la date
// (heure de Paris) est arrivée :
//   1. a-paraitre/<slug>.html devient blog/<slug>.html ;
//   2. sa fiche entre en tête de blog/lectures.json (c'est ce que lit SakinApp) ;
//   3. sa carte entre en tête de blog/index.html, et son entrée dans le JSON-LD « blogPost » ;
//   4. sa ligne entre dans sitemap.xml.
// Sans article dû, il ne change rien. Il ne publie jamais un article deux fois.
// Essai sans rien écrire : node scripts/publier-lectures.mjs --essai [AAAA-MM-JJ]
import { existsSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ICI = join(dirname(fileURLToPath(import.meta.url)), '..');
const essai = process.argv.includes('--essai');
const dateForcee = process.argv.find((a) => /^\d{4}-\d{2}-\d{2}$/.test(a));
const aujourdhui = dateForcee ?? new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' }).format(new Date());

const lire = (f) => readFileSync(join(ICI, f), 'utf8');
const ecrire = (f, t) => (essai ? null : writeFileSync(join(ICI, f), t));
const echapper = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const fileAttente = JSON.parse(lire('a-paraitre/a-paraitre.json'));
const lectures = JSON.parse(lire('blog/lectures.json'));
const dus = fileAttente.a_paraitre.filter((a) => a.date <= aujourdhui && existsSync(join(ICI, 'a-paraitre', `${a.slug}.html`)));

if (!dus.length) {
  console.log(`${aujourdhui} : aucun article à publier.`);
  process.exit(0);
}

let index = lire('blog/index.html');
let sitemap = lire('sitemap.xml');

for (const a of dus) {
  if (existsSync(join(ICI, 'blog', `${a.slug}.html`))) throw new Error(`blog/${a.slug}.html existe déjà : rien n'est écrasé.`);

  // 1. La page (déplacée à la fin, une fois tout le reste prêt)

  // 2. La fiche pour SakinApp (couverture et pile seulement si leurs images existent)
  const fiche = { ...a.fiche };
  // La préparation a déjà mis les adresses (version -v2 d'abord) ; sinon on cherche l'image ici.
  for (const sorte of ['couverture', 'pile']) {
    if (fiche[sorte]) continue;
    const img = [`img/lectures/${a.slug}-${sorte}-v2.jpg`, `img/lectures/${a.slug}-${sorte}.jpg`].find((f) => existsSync(join(ICI, f)));
    if (img) fiche[sorte] = `https://sakinaap.com/${img}`;
  }
  lectures.lectures = [fiche, ...lectures.lectures.filter((l) => l.slug !== a.slug)];

  // 3. La carte du blog et le JSON-LD
  const fin = index.includes('\r\n') ? '\r\n' : '\n';
  const carte = `  <a class="carte" href="/blog/${a.slug}">
    <img src="${a.carte.image}" alt="${echapper(a.carte.alt)}" width="600" height="400">
    <div>
      <span class="surtitre">${echapper(a.carte.surtitre)}</span>
      <h2>${echapper(a.carte.titre)}</h2>
      <p>${echapper(a.carte.resume)}</p>
    </div>
  </a>
`;
  if (!index.includes(`<div class="cartes">${fin}`)) throw new Error('blog/index.html : <div class="cartes"> introuvable.');
  index = index.replace(`<div class="cartes">${fin}`, `<div class="cartes">${fin}${carte.replace(/\n/g, fin)}`);
  if (!index.includes('"blogPost":[')) throw new Error('blog/index.html : « blogPost » introuvable.');
  index = index.replace('"blogPost":[', `"blogPost":[${JSON.stringify(a.blogPost)},`);

  // 4. Le sitemap
  const finS = sitemap.includes('\r\n') ? '\r\n' : '\n';
  const ligne = `  <url><loc>https://sakinaap.com/blog/${a.slug}</loc><lastmod>${a.date}</lastmod><priority>0.7</priority></url>${finS}`;
  sitemap = sitemap.replace(/(<url><loc>https:\/\/sakinaap\.com\/blog<\/loc><lastmod>)[^<]*/, `$1${a.date}`);
  sitemap = sitemap.replace('</urlset>', `${ligne}</urlset>`);

  console.log(`${aujourdhui} : publié ${a.slug} (prévu le ${a.date}).`);
}

if (!essai) for (const a of dus) renameSync(join(ICI, 'a-paraitre', `${a.slug}.html`), join(ICI, 'blog', `${a.slug}.html`));
fileAttente.a_paraitre = fileAttente.a_paraitre.filter((a) => !dus.includes(a));
ecrire('a-paraitre/a-paraitre.json', JSON.stringify(fileAttente, null, 2) + '\n');
ecrire('blog/lectures.json', JSON.stringify(lectures, null, 2) + '\n');
ecrire('blog/index.html', index);
ecrire('sitemap.xml', sitemap);
if (essai) console.log('(essai : rien n\'a été écrit)');
