#!/usr/bin/env python3
"""Kymera site builder. Run from the repository root:  python3 tools/build.py

Writes into the HTML files, between <!--name--> and <!--/name--> markers:
  nav, footer             the menu and footer on every page (edit them here)
  stock-*                 stock cards, counts and filters, read from the machine-*.html pages
Also refreshes the stock list in llms.txt and the page list in sitemap.xml.

To add a machine:    copy a machine-*.html page, change its data and photos, run this script.
To remove a machine: delete its page, add a redirect line in _redirects, run this script.
Photos need two sizes: name-1.webp (1200 px) and name-1-s.webp (640 px).
"""
import datetime, glob, html, json, re
from urllib.parse import quote

SITE = 'https://www.kymeragroup.it'
RENAME = {'vaccumdryer': 'vacuum-dryer', 'index': ''}
FEATURED = ['splitting-machine-mosconi-super-zenit-3000-lime', 'shaving-machine-r-3200-poletto', 'wb-press-bauce-bluestar-2400',
            'shaving-machine-rizzi-lw7-3300', 'staking-machine-baggio-new-evolution-3-3200mm', 'splitting-machine-mosconi-sirio-1800mm']
GROUPS = [('splitting', 'Splitting'), ('shaving', 'Shaving'), ('buffing', 'Buffing'), ('staking', 'Staking'),
          ('finishing', 'Coating and spraying'), ('drying', 'Drying and toggling'), ('other', 'Pressing, polishing, measuring, cutting')]

MENU = [
    ('Machines', '/machinery', [('All machinery', '/machinery'), ('Machines in stock', '/machines-available'), ('Reconditioning and service', '/reconditioning'),
        ('How to check a used machine', '/guide-used-tannery-machines'), ('Sell your machine', '/sell'), ('Lab machines', '/labequipment'), ('Lab drums', '/lab-drums'), ('The Balloon', '/the-balloon'), ('Wastewater filters', '/filters')]),
    ('Parts and consumables', '/consumables', [('All parts, by machine', '/consumables'), ('Band knives', '/band-knives-leather-splitting'), ('Felts', '/felts'),
        ('Toggle clips', '/tannery-toggle-clips'), ('Buffing paper', '/buffing-paper-itas-abrasivi'), ('Transfer films and foils', '/leather-decoration')]),
    ('Tools and gauges', '/innovative', [('All tools', '/innovative'), ('Pneumatic hand shears', '/pneumatic-hand-shears'), ('Calati thickness gauges', '/calati-thickness-gauges'),
        ('Softness tester ST300', '/softness-tester-st300'), ('Moisture meter', '/moisture-meter'), ('Measuring equipment', '/measuring')]),
    ('About', '/about', []), ('Blog', '/blog', []),
]

def nav():
    items = []
    for label, url, subs in MENU:
        sub = ''
        if subs:
            sub = '<div class="nav-dropdown">' + ''.join(f'<a href="{u}">{t}</a>' for t, u in subs) + '</div>'
        items.append(f'<li><a href="{url}"{" aria-haspopup=true" if subs else ""}>{label}</a>{sub}</li>')
    return ('\n<a class="skip" href="#content">Skip to content</a>\n<nav aria-label="Main">\n<a href="/" class="nav-logo"><img src="/logo-kymera.webp" width="250" height="230" alt="Kymera Group home" '
            'style="width:auto;display:block;filter:brightness(0) invert(1)"></a>\n'
            '<button class="nav-burger" type="button" aria-label="Menu" aria-expanded="false"><span></span><span></span><span></span></button>\n<ul class="nav-links">\n'
            + '\n'.join(items) + '\n<li><a href="/contact" class="nav-cta-mobile" style="background:var(--orange);margin:20px 24px 0;padding:16px!important;text-align:center">Contact us</a></li>\n'
            '</ul>\n<a href="/contact" class="nav-cta">Contact us</a>\n</nav>\n<span id="content"></span>\n')

def footer():
    col = lambda t, ls: f'<div class="footer-col"><p class="fh">{t}</p><ul>' + ''.join(f'<li><a href="{u}">{n}</a></li>' for n, u in ls) + '</ul></div>\n'
    year = datetime.date.today().year
    return ('\n<footer>\n<div class="footer-top">\n<div class="footer-brand"><a href="/"><img src="/logo-kymera-footer.webp" width="250" height="230" alt="Kymera Group" loading="lazy" style="height:92px;width:auto;display:block;margin-bottom:16px"></a>\n'
            '<p>Tannery machines, spare parts and consumables, shipped from Zanè, Vicenza, to 70+ countries. Member of <a href="https://www.assomac.it" target="_blank" rel="noopener">Assomac</a>.</p>\n'
            '<address class="footer-contact"><a href="tel:+3904451922315">+39 0445 192 2315</a><a href="https://wa.me/393205731618" target="_blank" rel="noopener">WhatsApp +39 320 573 1618</a><a href="mailto:info@kymeragroup.it">info@kymeragroup.it</a></address></div>\n'
            + col('Machines', MENU[0][2][1:]) + col('Parts and tools', MENU[1][2] + MENU[2][2][1:])
            + col('Company', [('About Kymera', '/about'), ('Reconditioning and service', '/reconditioning'), ('Blog', '/blog'), ('Contact', '/contact')])
            + f'</div>\n<div class="footer-bottom"><p>© {year} Kymera Srl, P.IVA 03973550241. Via G. Leopardi 51/52, 36010 Zanè (VI), Italy</p>\n'
            '<div class="footer-legal"><a href="https://www.iubenda.com/privacy-policy/88731423" target="_blank" rel="noopener">Privacy Policy</a><a href="https://www.iubenda.com/privacy-policy/88731423/cookie-policy" target="_blank" rel="noopener">Cookie Policy</a></div>\n'
            '<div class="footer-socials"><a href="https://www.facebook.com/tannery.industry" class="social-btn" aria-label="Facebook">f</a><a href="https://www.linkedin.com/company/kymera-group" class="social-btn" aria-label="LinkedIn">in</a>'
            '<a href="https://www.instagram.com/kymeragroup/" class="social-btn" aria-label="Instagram">ig</a><a href="https://www.youtube.com/user/alexburlando" class="social-btn" aria-label="YouTube">yt</a></div></div>\n</footer>\n')

def group(t):
    t = t.lower()
    for key, words in (('splitting', 'splitting'), ('shaving', 'shaving'), ('buffing', 'buffing'), ('staking', 'staking'), ('finishing', 'roller coater|spray'), ('drying', 'drying|toggling')):
        if re.search(words, t): return key
    return 'other'

def machines():
    out = []
    for f in sorted(glob.glob('machine-*.html')):
        s = open(f, encoding='utf8').read()
        sp = {k: html.unescape(v) for k, v in re.findall(r'<tr><th>(.*?)</th><td>(.*?)</td>', s)}
        st = re.search(r'mp-status ([\w ]+)">', s)[1]
        slug = f[8:-5]
        w = re.match(r'(\d+)', sp.get('Working width', ''))
        out.append(dict(slug=slug, url='/' + f[:-5], name=html.unescape(re.search(r'<h1>(.*?)</h1>', s)[1]), type=sp.get('Type', ''), brand=sp.get('Brand', ''), model=sp.get('Model', ''),
                        width=sp.get('Working width', ''), w=int(w[1]) if w else 0, note=sp.get('Notes', ''), recon=st == 'reconditioned', group=group(sp.get('Type', ''))))
    order = {s: i for i, s in enumerate(FEATURED)}
    return sorted(out, key=lambda m: (not m['recon'], order.get(m['slug'], 99), m['name']))

e = html.escape
def card(m, lazy=True):
    title = f"{m['brand']} {m['model']}".strip() if m['brand'] else m['model'] or m['name']
    cond = 'Reconditioned, 6&#8209;month warranty' if m['recon'] else 'Used, reconditioning on request'
    search = ' '.join([m['name'], m['type'], m['brand'], m['model'], m['width'], m['note']]).lower()
    meta = m['type'] + (f", {m['width'].replace(' mm', '&nbsp;mm')}" if m['width'] else '')
    return (f'<a class="mcard" href="{m["url"]}" data-group="{m["group"]}" data-w="{m["w"]}" data-cond="{"recon" if m["recon"] else "used"}" data-s="{e(search)}">'
            f'<img src="/media/machines/{m["slug"]}-1-s.webp" width="640" height="480" alt="{e(m["name"])}"{" loading=lazy" if lazy else ""} decoding="async">'
            f'<span class="mcard-b"><strong>{e(title)}</strong><span>{meta}</span><span class="cond{" recon" if m["recon"] else ""}">{cond}</span></span></a>')

CHECKS = json.load(open('tools/checks.json', encoding='utf8'))
KEYS = [('splitting', 'splitting'), ('shaving', 'shaving'), ('buffing', 'buffing'), ('spreading', 'spreader'), ('coating', 'roller coater'), ('spraying', 'spray'), ('tunnel', 'tunnel'),
        ('toggling', 'toggling'), ('press', 'press'), ('polishing', 'polishing'), ('measuring', 'measuring'), ('staking', 'staking')]

def kind(t):
    t = t.lower()
    if 'cutting' in t: return 'cutting'
    return next((k for k, w in KEYS if w in t), None)

def points(rows, tag):
    return '<div class="chk">' + ''.join(f'<div><{tag}>{e(a)}</{tag}><p>{e(b)}</p></div>' for a, b in rows) + '</div>'

def machine_checks(m):
    k = kind(m['type'])
    if not k: return ''
    c = CHECKS['types'][k]
    return (f'\n<section class="chk-sec"><h2>What to check on a used {c["what"]}</h2><p>Ask us for photos or a video of any of these points on this machine.</p>{points(c["checks"], "h3")}'
            f'<p><a href="/guide-used-tannery-machines#{k}">Read the full buying guide</a></p></section>\n')

def guide(ms):
    out = ''
    for k, c in CHECKS['types'].items():
        n = [m for m in ms if kind(m['type']) == k]
        links = ', '.join(f'<a class="t" href="{m["url"]}">{e((m["brand"] + " " + m["model"]).strip() or m["name"])}</a>' for m in n)
        out += (f'\n<section class="g-type" id="{k}"><h2>{c["title"]}</h2>{points(c["checks"], "h3")}<p class="note">Wear parts: <a class="t" href="{c["parts"][0]}">{c["parts"][1]}</a>.'
                + (f' In stock now: {links}.' if n else '') + '</p></section>')
    return out + '\n'

def outline(s):
    """Give headings that skip a level the right level for screen readers and AI agents, without touching their look."""
    i = s.find('<!--/nav-->')
    if i < 0: return s
    prev = [0]
    def fix(m):
        lv, at = int(m[1]), re.sub(r' aria-level="\d"', '', m[2])
        use = min(lv, prev[0] + 1); prev[0] = use
        return f'<h{lv}{at}' + (f' aria-level="{use}"' if use != lv else '') + '>'
    parts = re.split(r'(<script.*?</script>)', s[i:], flags=re.S)
    return s[:i] + ''.join(p if p.startswith('<script') else re.sub(r'<h([1-6])((?:\s[^>]*)?)>', fix, p) for p in parts)

def as_text(f):
    """Plain text of a page, for llms-full.txt."""
    s = open(f, encoding='utf8').read()
    b = s[s.find('<!--/nav-->'):s.find('<!--footer-->')]
    b = re.sub(r'<(script|style|form|svg|noscript|button)\b.*?</\1>', '', b, flags=re.S)
    b = re.sub(r'<h1[^>]*>(.*?)</h1>', '', b, flags=re.S)
    b = re.sub(r'<h2[^>]*>(.*?)</h2>', r'\n\n### \1\n', b, flags=re.S)
    b = re.sub(r'<h[3-6][^>]*>(.*?)</h[3-6]>', r'\n\n#### \1\n', b, flags=re.S)
    b = re.sub(r'</t[hd]>\s*<td[^>]*>', ': ', b)
    b = re.sub(r'</(a|strong|span|b)>', r'</\1> ', b)
    b = re.sub(r'<li[^>]*>', '\n- ', b)
    b = re.sub(r'</(p|tr|ul|ol|div|section|table)>', '\n', b)
    b = html.unescape(re.sub(r'<br\s*/?>', ' ', b)); b = re.sub(r'<!--.*?-->|<[^>]+>', '', b, flags=re.S)
    b = re.sub(r' +([,.;:!?])', r'\1', b); return re.sub(r'\n{3,}', '\n\n', '\n'.join(re.sub(r'[ \t]+', ' ', l).strip() for l in b.split('\n'))).strip()

def put(s, name, body):
    return re.sub(rf'(<!--{re.escape(name)}-->).*?(<!--/{re.escape(name)}-->)', lambda m: m[1] + body + m[2], s, flags=re.S)

def main():
    ms = machines()
    count = {g: sum(m['group'] == g for m in ms) for g, _ in GROUPS}
    bysl = {m['slug']: m for m in ms}
    blocks = {'nav': nav(), 'footer': footer(), 'stock-count': str(len(ms)),
        'stock-cards': '\n' + '\n'.join(card(m, i > 3) for i, m in enumerate(ms)) + '\n',
        'stock-strip': '\n' + '\n'.join(card(bysl[s]) for s in FEATURED if s in bysl) + '\n',
        'stock-types': ''.join(f'<option value="{g}">{t} ({count[g]})</option>' for g, t in GROUPS if count[g]),
        'stock-links': ''.join(f'<a href="/machines-available?type={g}">{t} <b>{count[g]}</b></a>' for g, t in GROUPS[:6] if count[g]),
        'stock-schema': '\n<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Used and reconditioned tannery machines in stock',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': SITE + m['url'], 'name': m['name']} for i, m in enumerate(ms)]}, ensure_ascii=False) + '</script>\n'}
    for g in count:
        n = count[g]
        blocks['stock:' + g] = f'<a class="inst" href="/machines-available?type={g}">{n} in stock</a>' if n else ''
    for w in ('toggling', 'roller coater', 'spray', 'polishing', 'measuring'):
        n = sum(w in m['type'].lower() for m in ms)
        blocks['find:' + w] = f'<a class="inst" href="/machines-available?q={quote(w)}">{n} in stock</a>' if n else ''
    blocks['guide-types'] = guide(ms)
    blocks['guide-general'] = points(CHECKS['general'], 'h3')
    byfile = {m['url'][1:] + '.html': m for m in ms}
    for f in glob.glob('*.html'):
        s = old = open(f, encoding='utf8').read()
        for k, v in blocks.items():
            if f'<!--{k}-->' in s: s = put(s, k, v)
        if f in byfile: s = put(s, 'check', machine_checks(byfile[f]))
        s = outline(s)
        if s != old: open(f, 'w', encoding='utf8').write(s)

    s = open('llms.txt', encoding='utf8').read()
    lines = '\n'.join(f"- [{m['name']}]({SITE}{m['url']}): {m['type']}{', ' + m['width'] if m['width'] else ''}, {'reconditioned, 6-month warranty' if m['recon'] else 'used'}" for m in ms)
    s = re.sub(r'(## Machines currently in stock\n)(?:- .*\n?)*', lambda m: m[1] + lines + '\n', s)
    open('llms.txt', 'w', encoding='utf8').write(s)

    full = ['# Kymera Group: full text of kymeragroup.it', '', 'Generated from the public pages. Short version: ' + SITE + '/llms.txt', '']
    for f in sorted(glob.glob('*.html'), key=lambda f: (f != 'index.html', f)):
        if f == '404.html': continue
        s = open(f, encoding='utf8').read()
        full += ['', '## ' + html.unescape(re.search(r'<title>(.*?)</title>', s, re.S)[1]), 'URL: ' + SITE + '/' + RENAME.get(f[:-5], f[:-5]), '', as_text(f)]
    open('llms-full.txt', 'w', encoding='utf8').write('\n'.join(full) + '\n')

    x = open('sitemap.xml', encoding='utf8').read()
    want = {RENAME.get(f[:-5], f[:-5]) for f in glob.glob('*.html') if f != '404.html'}
    have = set(re.findall(r'<loc>' + SITE + r'/([^<]*)</loc>', x))
    for gone in have - want: x = re.sub(rf'<url><loc>{SITE}/{re.escape(gone)}</loc>.*?</url>\n?', '', x)
    today = datetime.date.today().isoformat()
    x = x.replace('</urlset>', ''.join(f'<url><loc>{SITE}/{n}</loc><lastmod>{today}</lastmod><priority>0.8</priority></url>\n' for n in sorted(want - have)) + '</urlset>')
    open('sitemap.xml', 'w', encoding='utf8').write(x)
    print(len(ms), 'machines', count)

main()
