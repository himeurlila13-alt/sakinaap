# Prépare les articles validés des Lectures pour la publication automatique.
# Lit les fichiers de la rédactrice (equipe/lectures/*.md) et écrit, dans a-paraitre/ :
#   - <slug>.html : la page complète, au gabarit du blog, avec sa vraie date ;
#   - a-paraitre.json : pour chaque article, sa date, sa fiche lectures.json, sa carte du blog et sa ligne du sitemap.
# a-paraitre/ n'est pas mis en ligne (.vercelignore) : scripts/publier-lectures.mjs y prend chaque mardi ce qui est dû.
# Usage : python scripts/preparer-lectures.py <dossier equipe/lectures> <fichier.md> [<fichier.md> ...]
import html, json, os, re, sys
from datetime import date

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(ICI, 'a-paraitre')
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
SAISONS = {
    'hiver': ('🌙', 'Ton Hiver', 'hiver', 'Lavande et fleurs séchées près d\'une bougie', 'lune'),
    'printemps': ('🌿', 'Ton Printemps', 'printemps', 'Fleurs blanches, eucalyptus et carafe d\'eau', 'pousse'),
    'ete': ('☀️', 'Ton Été', 'ete', 'Roses pêche dans une lumière d\'été', 'soleil'),
    'automne': ('🍂', 'Ton Automne', 'automne', 'Dahlias bordeaux et feuilles d\'automne', 'feuille'),
    'toutes': ('🌿', 'Ton cycle', 'moi', 'Carnet ouvert, stylo plume et fleurs séchées roses', 'pousse'),
}
MOIS_NUM = {m: i + 1 for i, m in enumerate(MOIS)}


def image_lecture(slug, sorte):
    """Nom de l'image dans img/lectures/ : la version -v2 (photos, validées par Lila le 24/12) d'abord. None si absente."""
    for nom in (f'{slug}-{sorte}-v2.jpg', f'{slug}-{sorte}.jpg'):
        if os.path.exists(os.path.join(ICI, 'img', 'lectures', nom)):
            return nom
    return None


def date_fr(d):
    return f'{d.day}{"er" if d.day == 1 else ""} {MOIS[d.month - 1]} {d.year}'


def date_de(texte):
    m = re.search(r'Mise en ligne\s*:\s*\*?\*?\s*(?:mardi\s+)?(\d{1,2})(?:er)?\s+(\w+)\s+(\d{4})', texte)
    if not m:
        m = re.search(r'Publication proposée\s*:\s*\*?\*?\s*(?:mardi\s+)?(\d{1,2})(?:er)?\s+(\w+)\s+(\d{4})', texte)
    return date(int(m.group(3)), MOIS_NUM[m.group(2).lower()], int(m.group(1)))


def section(texte, debut, fin):
    a = re.search(debut, texte, re.M)
    b = re.search(fin, texte[a.end():], re.M)
    return texte[a.end(): a.end() + b.start()] if b else texte[a.end():]


def ancre(t):
    t = t.lower()
    for a, b in (('àâä', 'a'), ('éèêë', 'e'), ('îï', 'i'), ('ôö', 'o'), ('ùûü', 'u'), ('ç', 'c')):
        for c in a:
            t = t.replace(c, b)
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return '-'.join(t.split('-')[:6])


def enligne(t):
    """Gras, italique, liens ; retire les marques internes 🕌 RELIGIEUX."""
    t = re.sub(r'🕌\s*\*\*RELIGIEUX\*\*\s*[—–-]\s*', '', t)
    t = re.sub(r'\s*🕌\s*', ' ', t).strip()
    t = html.escape(t, quote=False)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', lambda m: f'<a href="{lien(m.group(2))}">{m.group(1)}</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    t = re.sub(r'(?<![="\w/])(https?://[^\s<)]+[^\s<).,;])', r'<a href="\1" rel="noopener">\1</a>', t)
    return t


def lien(u):
    return u.replace('https://sakinaap.com', '') or '/'


def blocs(md):
    """Découpe le Markdown en blocs : titre, paragraphe, citation, liste, liste numérotée."""
    lignes = md.strip('\n').split('\n')
    out, i = [], 0
    while i < len(lignes):
        l = lignes[i]
        if not l.strip() or l.strip() == '---':
            i += 1
            continue
        if l.startswith('## '):
            out.append(('h2', l[3:].strip())); i += 1; continue
        if l.startswith('### '):
            out.append(('h3', l[4:].strip())); i += 1; continue
        if l.startswith('>'):
            corps = []
            while i < len(lignes) and lignes[i].startswith('>'):
                corps.append(lignes[i][1:].strip()); i += 1
            out.append(('cite', corps)); continue
        if re.match(r'^\s*- ', l):
            items = []
            while i < len(lignes) and re.match(r'^\s*- ', lignes[i]):
                items.append(re.sub(r'^\s*- ', '', lignes[i])); i += 1
            out.append(('ul', items)); continue
        if re.match(r'^\d+\. ', l):
            items = []
            while i < len(lignes) and re.match(r'^\d+\. ', lignes[i]):
                items.append(re.sub(r'^\d+\. ', '', lignes[i])); i += 1
            out.append(('ol', items)); continue
        par = []
        while i < len(lignes) and lignes[i].strip() and not re.match(r'^(## |### |>|\s*- |\d+\. |---)', lignes[i]):
            par.append(lignes[i]); i += 1
        out.append(('p', par))
    return out


def rendre(bs, saison_classe):
    h = []
    for k, v in bs:
        if k == 'h2':
            h.append(f'<h2 id="{ancre(v)}">{enligne(v)}</h2>')
        elif k == 'h3':
            h.append(f'<h3>{enligne(v)}</h3>')
        elif k == 'ul':
            h.append('<ul>\n' + '\n'.join(f'  <li>{enligne(x)}</li>' for x in v) + '\n</ul>')
        elif k == 'ol':
            h.append('<ol>\n' + '\n'.join(f'  <li>{enligne(x)}</li>' for x in v) + '\n</ol>')
        elif k == 'cite':
            texte = ' '.join(x for x in v if x)
            if texte.startswith('**Avec SakinApp**'):
                corps = re.sub(r'^\*\*Avec SakinApp\*\*\s*:\s*', '', texte)
                corps = re.sub(r'\s*\[Découvrir SakinApp\]\([^)]+\)\s*$', '', corps)
                h.append(f'<div class="encadre {saison_classe}"><span class="titre">Avec SakinApp</span>\n  <p>{enligne(corps)}</p>\n</div>')
                continue
            m = re.match(r'^(«.+»)\s*\(([^()]+(?:\([^()]*\))?[^()]*)\)\s*\.?$', texte)
            if m:
                h.append(f'<blockquote class="source">{enligne(m.group(1))}<cite>{enligne(m.group(2))}</cite></blockquote>')
            else:
                h.append(f'<div class="encadre">\n  <p>{enligne(texte)}</p>\n</div>')
        elif k == 'p':
            texte = ' '.join(x.strip() for x in v)
            if re.fullmatch(r'\*[^*].*\*(\s*🕌\s*\*.*\*)?', texte):
                h.append(f'<p class="douceur">{enligne(texte)}</p>')
            else:
                h.append(f'<p>{enligne(texte)}</p>')
    return '\n'.join(h)


def faq(md):
    """**Question ?** puis la réponse sur la ligne suivante."""
    paires = re.findall(r'\*\*(.+?\?)\*\*\s*\n(.+?)(?=\n\s*\n|\n\*\*|\Z)', md, re.S)
    return [(q.strip(), ' '.join(r.split())) for q, r in paires]


def sources(md):
    h = []
    for k, v in blocs(md):
        if k == 'p':
            t = ' '.join(x.strip() for x in v)
            if t.startswith('**À lire aussi**'):
                continue
            h.append(f'<p>{enligne(t)}</p>')
        elif k == 'ul':
            h.append('<ul>\n' + '\n'.join(f'    <li>{enligne(x)}</li>' for x in v) + '\n  </ul>')
    return '\n  '.join(h)


def a_lire(md):
    m = re.search(r'\*\*À lire aussi\*\*\s*:\s*(.+)', md)
    if not m:
        return []
    return re.findall(r'\[([^\]]+)\]\((https?://[^)]+)\)', m.group(1))


def texte_brut(t):
    t = re.sub(r'🕌\s*\*\*RELIGIEUX\*\*\s*[—–-]\s*', '', t)
    t = re.sub(r'\s*🕌\s*', ' ', t)
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)
    return re.sub(r'\*+', '', t).strip()


def preparer(chemin):
    md = open(chemin, encoding='utf-8').read()
    jour = date_de(md)
    fiche = json.loads(re.search(r'```json\s*(\{.*?\})\s*```', section(md, r'^## 1\.', r'^## 2\.'), re.S).group(1))
    slug = fiche['slug']
    # Couverture (600×800) et pile (1200×800) de la fiche lectures.json, si les images sont dans img/lectures/.
    for sorte in ('couverture', 'pile'):
        nom = image_lecture(slug, sorte)
        if nom:
            fiche[sorte] = f'https://sakinaap.com/img/lectures/{nom}'
    meta = section(md, r'^## 2\.', r'^---')
    titre_meta = re.search(r'\*\*Meta title\*\*[^`]*`([^`]+)`', meta).group(1)
    description = re.search(r'\*\*Meta description\*\*[^`]*`([^`]+)`', meta).group(1)
    surtitre = re.search(r'\*\*Surtitre\*\*\s*:\s*(.+)', meta).group(1).strip()
    article = section(md, r'^## 3\.', r'^## 4\.')
    article = re.sub(r'\n---\s*$', '', article.strip())
    h1 = re.search(r'^# (.+)$', article, re.M).group(1).strip()
    minutes = fiche.get('minutes', 5)
    saison = fiche.get('saison', 'toutes')
    emoji, nom_saison, fond, alt_fond, medaillon = SAISONS[saison]
    classe = {'toutes': 'printemps'}.get(saison, saison)

    # L'essentiel : la première citation qui commence par « L'essentiel ».
    ess = re.search(r"^> \*\*L'essentiel en 30 secondes\*\*\s*\n((?:>.*\n?)+)", article, re.M)
    essentiel = ' '.join(l[1:].strip() for l in ess.group(1).split('\n') if l.strip())
    reste = article[ess.end():]
    # Le sommaire « Dans cet article » est refait à partir des vrais titres.
    reste = re.sub(r"\*\*Dans cet article\*\*\s*\n(?:\d+\..*\n?)+", '', reste)
    corps_md = re.split(r'^## Questions fréquentes\s*$', reste, flags=re.M)
    avant_faq = corps_md[0]
    apres = corps_md[1] if len(corps_md) > 1 else ''
    faq_md, _, src_md = apres.partition('## Sources')
    q = faq(faq_md)
    intro_titres = [v for k, v in blocs(avant_faq) if k == 'h2']

    jsonld = json.loads(re.search(r'```json\s*(\{"@context".*?\})\s*```', section(md, r'^## 4\.', r'^## 5\.|\Z'), re.S).group(1))
    iso = jour.isoformat()
    for n in jsonld['@graph']:
        if n['@type'] == 'Article':
            n['@id'] = f'https://sakinaap.com/blog/{slug}#article'
            n['datePublished'] = f'{iso}T07:00:00+01:00'
            n['dateModified'] = f'{iso}T07:00:00+01:00'
            couverture = image_lecture(slug, 'couverture')
            n['image'] = f'https://sakinaap.com/img/lectures/{couverture}' if couverture else f'https://sakinaap.com/img/fonds/{fond}.jpg'
    image = jsonld['@graph'][0]['image']

    sommaire = '\n'.join(f'    <li><a href="#{ancre(t)}">{enligne(t)}</a></li>' for t in intro_titres if t != 'En bref')
    if q:
        sommaire += '\n    <li><a href="#faq">Questions fréquentes</a></li>'
    faq_html = '\n'.join(f'  <details><summary>{enligne(a)}</summary><p>{enligne(b)}</p></details>' for a, b in q)
    lire = a_lire(src_md)
    lire_html = '\n'.join(f'    <li><a href="{lien(u)}">{html.escape(t, quote=False)}</a></li>' for t, u in lire)
    fil = fiche['titre']

    page = f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titre_meta, quote=False)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="author" content="Lila Himeur">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/img/logo-rose-192.png" type="image/png" sizes="192x192">
<link rel="canonical" href="https://sakinaap.com/blog/{slug}">
<meta property="og:type" content="article">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="SakinApp">
<meta property="og:title" content="{html.escape(h1)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:image" content="{image}">
<meta property="og:url" content="https://sakinaap.com/blog/{slug}">
<meta property="article:published_time" content="{iso}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{json.dumps(jsonld, ensure_ascii=False, separators=(',', ':'))}
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Dancing+Script:wght@700&family=DM+Sans:wght@400;500;600&family=Playfair+Display:ital,wght@0,500;0,600;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/blog/blog.css">
<link rel="stylesheet" href="/menu.css">
<script src="/menu.js" defer></script>
</head>
<body>
<header class="menu-site">
  <div class="menu-int">
    <a class="menu-logo" href="/"><img src="/img/logo-rose-96.png" alt="" width="38" height="38"><span>SakinApp</span></a>
    <nav class="menu-liens" aria-label="Menu principal"><a href="/">Découvrir</a><a href="/#saisons">Ton cycle</a><a href="/blog" aria-current="page">Lectures</a><a href="/fiches">Fiches offertes</a><a href="/#questions">Questions</a><a class="menu-btn" href="/#telecharger">Télécharger</a></nav>
    <details class="menu-tel">
      <summary aria-label="Menu"><span class="ouvrir" aria-hidden="true">☰</span><span class="fermer" aria-hidden="true">✕</span></summary>
      <nav class="menu-panneau" aria-label="Menu principal"><a href="/">Découvrir</a><a href="/#saisons">Ton cycle</a><a href="/blog" aria-current="page">Lectures</a><a href="/fiches">Fiches offertes</a><a href="/#questions">Questions</a><span class="menu-filet"></span><a class="menu-btn" href="/#telecharger">Télécharger SakinApp</a></nav>
    </details>
  </div>
</header>

<main>
<article>
<nav class="ariane" aria-label="Fil d'Ariane"><a href="/">Accueil</a> › <a href="/blog">Blog</a> › {html.escape(fil, quote=False)}</nav>
<span class="surtitre">{html.escape(surtitre, quote=False)}</span>
<h1>{html.escape(h1, quote=False)}</h1>
<p class="meta">Par <a href="#autrice">Lila Himeur</a>, créatrice de SakinApp · Publié le <time datetime="{iso}">{date_fr(jour)}</time> · {minutes} min de lecture</p>

<div class="photo"><img src="/img/fonds/{fond}.jpg" alt="{html.escape(alt_fond)}" width="1200" height="800"></div>

<section class="encadre essentiel" aria-label="L'essentiel">
  <span class="titre">L'essentiel en 30 secondes</span>
  <p>{enligne(essentiel)}</p>
</section>

<nav class="sommaire" aria-label="Dans cet article">
  <strong>Dans cet article</strong>
  <ol>
{sommaire}
  </ol>
</nav>

{rendre(blocs(avant_faq), classe)}

<h2 id="faq">Questions fréquentes</h2>
<div class="faq">
{faq_html}
</div>

<section class="encadre sources" aria-label="Sources">
  <span class="titre" style="color:var(--or)">Sources</span>
  {sources(src_md)}
</section>

<aside class="encadre autrice" id="autrice">
  <span class="titre" style="color:var(--hiver)">À propos de l'autrice</span>
  <p><strong>Lila Himeur</strong> a créé SakinApp pour accompagner les femmes musulmanes dans leur cycle et leur foi. Elle n'est pas médecin : les repères santé de ce blog s'appuient sur des sources médicales reconnues, et chaque verset ou hadith est vérifié dans les recueils avant d'être cité.</p>
</aside>
{'' if not lire else f"""
<section class="encadre" aria-label="À lire aussi">
  <span class="titre" style="color:var(--or)">À lire aussi</span>
  <ul>
{lire_html}
  </ul>
</section>"""}
</article>

<section class="appel">
  <img src="/img/medaillons/pousse.png" alt="">
  <h2>Tu es dans quelle <em>saison</em> aujourd'hui ?</h2>
  <p>SakinApp te dit dans quelle saison tu es, t'aide à repérer tes signes et garde ta prière, ton dhikr et ta lecture du Coran au fil du mois. Gratuite, sans abonnement, et tes données restent sur ton téléphone.</p>
  <a class="bouton" href="/">Découvrir SakinApp</a>
</section>
</main>
'''
    # Le bloc « appel » ci-dessus est repris mot pour mot de blog/4-saisons-du-cycle.html (aucun texte inventé).
    # Le pied de page vient d'un article existant, pour rester identique.
    modele = open(os.path.join(ICI, 'blog', 'spm-naturel.html'), encoding='utf-8').read()
    page += modele[modele.index('</main>') + len('</main>'):].lstrip('\n')

    os.makedirs(SORTIE, exist_ok=True)
    open(os.path.join(SORTIE, f'{slug}.html'), 'w', encoding='utf-8', newline='\n').write(page)
    entree = {
        'date': iso,
        'slug': slug,
        'fiche': fiche,
        'carte': {'surtitre': surtitre, 'titre': h1, 'resume': fiche['resume'], 'image': f'/img/fonds/{fond}-600.jpg', 'alt': alt_fond},
        'blogPost': {'@type': 'BlogPosting', 'headline': h1, 'url': f'https://sakinaap.com/blog/{slug}', 'datePublished': f'{iso}T07:00:00+01:00', 'image': f'https://sakinaap.com/img/fonds/{fond}.jpg', 'author': {'@type': 'Person', 'name': 'Lila Himeur'}},
    }
    return entree, md


if __name__ == '__main__':
    dossier = sys.argv[1]
    entrees = []
    for f in sys.argv[2:]:
        e, _ = preparer(os.path.join(dossier, f))
        entrees.append(e)
        print(e['date'], e['slug'])
    entrees.sort(key=lambda e: e['date'])
    json.dump({'a_paraitre': entrees}, open(os.path.join(SORTIE, 'a-paraitre.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
