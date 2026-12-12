#!/usr/bin/env python3
"""Idempotent SEO pass for Thynk Unlimited static site."""
import glob, html, json, os, re
ROOT=os.path.dirname(os.path.abspath(__file__)); BASE='https://thynkunlimitednews.com'
SOCIAL=['https://www.instagram.com/thynkunlimitednews/','https://x.com/thynkultnews','https://www.linkedin.com/company/thynkunlimitednews/','https://thynkunlimited.substack.com/']
def trunc(t,limit=155):
    t=html.unescape(t).strip()
    if len(t)<=limit: return t
    cut=t[:limit]
    # prefer sentence end, else word boundary
    m=list(re.finditer(r'[.!?](?=\s|$)',cut))
    if m and m[-1].end()>90: return cut[:m[-1].end()].strip()
    return cut.rsplit(' ',1)[0].rstrip(' ,;:—-')+'…'
def esc(t): return html.escape(t,quote=True)
changed=0
for path in glob.glob(ROOT+'/**/*.html',recursive=True):
    s=open(path).read(); orig=s; rel=os.path.relpath(path,ROOT)
    # truncate long descriptions everywhere (meta/og/twitter)
    def repl_desc(m):
        return m.group(1)+esc(trunc(m.group(2)))+m.group(3)
    s=re.sub(r'((?:name="description"|property="og:description"|name="twitter:description") content=")([^"]*)(")',repl_desc,s)
    if 'name="robots"' not in s:
        s=s.replace('<meta name="description"','<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />\n<meta name="description"',1)
    # enrich story JSON-LD
    if rel.startswith('stories/'):
        def enrich(m):
            try: d=json.loads(m.group(1))
            except Exception: return m.group(0)
            d.setdefault('inLanguage','en-CA'); d.setdefault('isAccessibleForFree',True)
            d.setdefault('dateModified',d.get('datePublished'))
            pub=d.setdefault('publisher',{}); pub.setdefault('url',BASE+'/'); pub.setdefault('sameAs',SOCIAL)
            if 'description' in d: d['description']=trunc(d['description'],200)
            return '<script type="application/ld+json">'+json.dumps(d,ensure_ascii=False)+'</script>'
        s=re.sub(r'<script type="application/ld\+json">(.*?)</script>',enrich,s,flags=re.S)
    # schema + h1 for non-story pages
    if 'application/ld+json' not in s:
        title=re.search(r'<title>(.*?)</title>',s,re.S); title=html.unescape(title.group(1)).strip() if title else 'Thynk Unlimited News'
        desc=re.search(r'name="description" content="([^"]*)"',s); desc=html.unescape(desc.group(1)) if desc else ''
        url=BASE+'/'+('' if rel=='index.html' else rel)
        if rel=='index.html':
            d={'@context':'https://schema.org','@graph':[
              {'@type':'NewsMediaOrganization','@id':BASE+'/#org','name':'Thynk Unlimited News','url':BASE+'/','logo':{'@type':'ImageObject','url':BASE+'/assets/thynk-logo.png'},'sameAs':SOCIAL,'slogan':'No Noise Inked News'},
              {'@type':'WebSite','@id':BASE+'/#site','url':BASE+'/','name':'Thynk Unlimited News','publisher':{'@id':BASE+'/#org'},'inLanguage':'en-CA'}]}
            h1='Thynk Unlimited News — Global, U.S. and Canadian News'
        elif rel.startswith('categories/'):
            name=title.split('|')[0].strip()
            d={'@context':'https://schema.org','@type':'CollectionPage','name':title,'description':desc,'url':url,'isPartOf':{'@type':'WebSite','name':'Thynk Unlimited News','url':BASE+'/'},'inLanguage':'en-CA'}
            h1=name+' News'
        else:
            typ='AboutPage' if rel=='about.html' else 'ContactPage' if rel=='contact.html' else 'WebPage'
            d={'@context':'https://schema.org','@type':typ,'name':title,'description':desc,'url':url,'isPartOf':{'@type':'WebSite','name':'Thynk Unlimited News','url':BASE+'/'},'inLanguage':'en-CA'}
            h1=None
        s=s.replace('</head>','<script type="application/ld+json">'+json.dumps(d,ensure_ascii=False)+'</script>\n</head>',1)
        if h1 and not re.search(r'<h1[\s>]',s):
            s=re.sub(r'(<body[^>]*>)',r'\1\n<h1 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap">'+esc(h1)+'</h1>',s,count=1)
    if s!=orig:
        open(path,'w').write(s); changed+=1
# sitemap lastmod for all + news sitemap (last 48h stories: 2026-12-11/12)
sm=open(ROOT+'/sitemap.xml').read()
def add_lastmod(m):
    url=m.group(1)
    if '<lastmod>' in m.group(0): return m.group(0)
    date='2026-12-12'
    return f'<url><loc>{url}</loc><lastmod>{date}</lastmod></url>'
sm=re.sub(r'<url><loc>([^<]+)</loc>(?:<lastmod>[^<]+</lastmod>)?</url>',add_lastmod,sm)
open(ROOT+'/sitemap.xml','w').write(sm)
items=[]
for path in sorted(glob.glob(ROOT+'/stories/*.html')):
    s=open(path).read(); m=re.search(r'application/ld\+json">(.*?)</script>',s,re.S)
    if not m: continue
    d=json.loads(m.group(1))
    if d.get('datePublished','')>='2026-12-11':
        items.append((d['datePublished'],os.path.basename(path),d.get('headline','')))
items.sort(reverse=True)
news=['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
for date,fn,head in items:
    news.append(f'  <url><loc>{BASE}/stories/{fn}</loc><news:news><news:publication><news:name>Thynk Unlimited News</news:name><news:language>en</news:language></news:publication><news:publication_date>{date}</news:publication_date><news:title>{esc(head)}</news:title></news:news></url>')
news.append('</urlset>')
open(ROOT+'/news-sitemap.xml','w').write('\n'.join(news)+'\n')
robots=open(ROOT+'/robots.txt').read()
if 'news-sitemap' not in robots:
    robots=robots.rstrip()+'\nSitemap: '+BASE+'/news-sitemap.xml\n'; open(ROOT+'/robots.txt','w').write(robots)
print('changed html',changed,'news items',len(items))
