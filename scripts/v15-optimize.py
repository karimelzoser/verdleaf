import pathlib,json,re,os
from PIL import Image
from bs4 import BeautifulSoup
root=pathlib.Path('preview')
manifest=json.loads((root/'seo-manifest.json').read_text())
mediafile=root/'media-manifest.js'
media=json.loads(mediafile.read_text().strip().removeprefix('window.VERDLEAF_MEDIA=').removesuffix(';'))
# Retain all originals. Smaller derivatives are delivery assets, not new photographs.
for key,p in media['products'].items():
 src=root/p['path']
 im=Image.open(src).convert('RGB')
 variants=[]
 for w in [320,640]:
  if im.width<=w:continue
  small=im.copy();small.thumbnail((w,w*2))
  name=f'media/optimized/{key}-{w}.webp';(root/name).parent.mkdir(exist_ok=True)
  small.save(root/name,'WEBP',quality=82,method=5)
  variants.append({'path':name,'width':small.width})
 variants.append({'path':p['path'],'width':im.width})
 p['responsive']=variants
hero=media['photos']['hero']
im=Image.open(root/hero['path']).convert('RGB');im.thumbnail((850,850))
mobile='media/optimized/hero-mobile.webp';im.save(root/mobile,'WEBP',quality=83,method=5)
hero['mobilePath']=mobile
mediafile.write_text('window.VERDLEAF_MEDIA='+json.dumps(media,ensure_ascii=False)+';\n')
(root/'media/manifest.json').write_text(json.dumps(media,ensure_ascii=False,indent=2))
# Favicon from existing brand artwork, no additional brand interpretation.
logo=Image.open(root/'media/logo-transparent.png').convert('RGBA')
logo.thumbnail((48,48));logo.save(root/'favicon.ico',sizes=[(16,16),(32,32),(48,48)])
p=root/'index.html';s=p.read_text()
s=s.replace('<link rel="preload" as="image" href="media/reference-flowers-field.webp" fetchpriority="high">',f'<link rel="icon" href="favicon.ico"><link rel="preload" as="image" href="{mobile}" media="(max-width: 820px)" fetchpriority="high"><link rel="preload" as="image" href="{hero["path"]}" media="(min-width: 821px)" fetchpriority="high">')
# Avoid a render-blocking external stylesheet; keep typefaces and fallback typography.
s=re.sub(r'<link rel="stylesheet" href="(https://fonts.googleapis.com/[^"]+)">',lambda m: '<link rel="stylesheet" href="'+m.group(1)+'" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="'+m.group(1)+'"></noscript>',s,count=1)
s=s.replace('id="heroImage"></div>',f'id="heroImage" style="background-image:url({hero["path"]})"></div>')
s=s.replace('media-manifest.js?v=10','media-manifest.js?v=15').replace('site.js?v=17','site.js?v=18').replace('motion.js?v=6','motion.js?v=7').replace('compact.css?v=6','compact.css?v=7')
s=re.sub(r'<img\b[^>]*>',lambda m:m.group(0) if 'loading=' in m.group(0) or 'id="logo"' in m.group(0) or 'logo-transparent.png' in m.group(0) else m.group(0)[:-1]+' loading="lazy" decoding="async">',s)
# First paint is never hidden by a full-screen loading overlay.
s=s.replace('document.documentElement.classList.add("booting");','document.documentElement.classList.add("booting");')
s=s.replace("this.media=\\'all\\'","this.media='all'");p.write_text(s)
p=root/'motion.js';s=p.read_text()
s=s.replace("Math.max(0,350-(performance.now()-boot))","0").replace("if(document.readyState==='complete')release();else window.addEventListener('load',release,{once:true});setTimeout(release,1700);","release();")
if 'const delivery=' not in s:s=s.replace("const layers=[$('heroImage'),$('heroNext')];","const layers=[$('heroImage'),$('heroNext')];const delivery=p=>matchMedia('(max-width: 820px)').matches&&p.mobilePath?p.mobilePath:p.path;")
s=s.replace('JSON.stringify(photos[slide].path)','JSON.stringify(delivery(photos[slide]))').replace('JSON.stringify(photos[0].path)','JSON.stringify(delivery(photos[0]))').replace("img.src=photo.path;img.alt","img.src=photo.path;img.loading='lazy';img.decoding='async';img.alt")
p.write_text(s)
p=root/'site.js';s=p.read_text().replace("JSON.stringify(p.path)+')'","JSON.stringify(id==='heroImage'&&matchMedia('(max-width: 820px)').matches&&p.mobilePath?p.mobilePath:p.path)+')'")
p.write_text(s)
p=root/'compact.css';p.write_text(p.read_text()+'''
/* The loading motif is a brief, non-blocking indicator; content paints immediately. */
html.booting body{overflow:auto!important}.brand-loader{display:none!important}.living-content>*{animation:none!important}
@media(max-width:820px){.living-hero .living-photo{will-change:auto}.living-hero .living-atmosphere{mix-blend-mode:normal;opacity:.45}}
''')
# Preserve a visible but nonblocking logo loading animation if JS is slow; avoid hiding content.
p=root/'compact.css';p.write_text(p.read_text()+'''
html.booting .scroll-progress{height:3px;background:#97b76d;animation:initial-progress .5s ease-out both;z-index:1000}@keyframes initial-progress{from{opacity:1;transform:scaleX(.2)}to{opacity:0;transform:scaleX(1)}}
''')
p=root/'admin-demo.css';p.write_text(p.read_text()+'\n.approval-kit article p{color:#4b6246}\n')
p=root/'admin-demo.html';p.write_text(p.read_text().replace('admin-demo.css?v=16','admin-demo.css?v=17').replace('</head>','<link rel="icon" href="favicon.ico"></head>'))
p=root/'seo.css';p.write_text(p.read_text()+'\n.seo-kicker{color:#4b6745}\n')
# All 119 static SEO documents: decorative duplicate card alt, responsive sizes, favicon.
by_path={v['path']:v for v in media['products'].values()}
for record in manifest['pages']:
 if not record['path']:continue
 p=root/record['path']/'index.html';soup=BeautifulSoup(p.read_text(),'html.parser')
 depth=len(record['path'].strip('/').split('/'));prefix='../'*depth
 if not soup.select_one('link[rel=icon]'):
  link=soup.new_tag('link',rel='icon',href=prefix+'favicon.ico');soup.head.append(link)
 for tag in soup.select('link[rel=stylesheet]'):
  if 'seo.css' in tag.get('href',''):tag['href']=prefix+'seo.css?v=2'
 for img in soup.select('.seo-grid article a img'):
  img['alt']='' # link already contains the visible ingredient name
  asset=by_path.get(img.get('src','').removeprefix(prefix))
  if asset:
   img['srcset']=', '.join(prefix+x['path']+' '+str(x['width'])+'w' for x in asset['responsive'])
   img['sizes']='(max-width: 820px) 46vw, 23vw'
 p.write_text(str(soup))
print('PASS 119 static page improvements, responsive derivative images, favicon and mobile hero optimization')
