"""Replace legacy company photography with newly sourced licensed reference photography.
Do not claim reference photography represents Verdleaf's actual stock or facilities.
Run from repo root with gh-pages checked out at preview/.
"""
import concurrent.futures, html, io, json, os, pathlib, re, time, urllib.parse
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageOps

root=pathlib.Path("preview")
media=root/"media"/"fresh-v21"
media.mkdir(parents=True,exist_ok=True)
manifest_path=root/"media-manifest.js"
manifest=json.loads(manifest_path.read_text().strip().removeprefix("window.VERDLEAF_MEDIA=").removesuffix(";"))
# Searches are scoped to the relevant plant or commercial ingredient, not the company.
queries={
"basil":("Ocimum basilicum leaves","basil|ocimum basilicum"),
"black-seeds-nigella":("Nigella sativa seeds","nigella|black cumin"),
"calendula":("Calendula officinalis flower","calendula"),
"caraway":("Carum carvi seeds spice","caraway|carum carvi"),
"celery":("Apium graveolens celery leaves","celery|apium graveolens"),
"chamomile":("Matricaria chamomilla dried flowers","chamomile|matricaria|kamille"),
"coriander":("Coriandrum sativum coriander seeds","coriander|coriandrum"),
"dill":("Anethum graveolens dill leaves","dill|anethum"),
"dried-beetroot":("dried beetroot flakes","dried beet|beetroot flakes|beetroot chips"),
"dried-garlic":("dried garlic flakes","dried garlic|garlic flakes|dehydrated garlic"),
"dried-onion":("dried onion flakes","dried onion|onion flakes|dehydrated onion"),
"fennel":("Foeniculum vulgare fennel seeds","fennel|foeniculum"),
"fenugreek":("Trigonella foenum graecum seeds","fenugreek|trigonella"),
"frankincense":("frankincense resin","frankincense|boswellia|olibanum"),
"hibiscus":("Hibiscus sabdariffa dried calyces","hibiscus sabdariffa|roselle|karkade"),
"lemongrass":("Cymbopogon citratus leaves","lemongrass|cymbopogon citratus"),
"liquorice":("Glycyrrhiza glabra dried root","liquorice|licorice|glycyrrhiza"),
"marjoram":("Origanum majorana dried leaves","marjoram|origanum majorana"),
"molokhia":("Corchorus olitorius leaves","molokhia|mulukhiyah|corchorus olitorius|jute mallow"),
"parsley":("Petroselinum crispum leaves","parsley|petroselinum"),
"peppermint":("Mentha piperita leaves","peppermint|mentha.*piperita"),
"rosemary":("Salvia rosmarinus rosemary leaves","rosemary|rosmarinus|rosmarin"),
"sage":("Salvia officinalis leaves","salvia officinalis|common sage"),
"sesame":("Sesamum indicum sesame seeds","sesame|sesamum"),
"spearmint":("Mentha spicata leaves","spearmint|mentha spicata"),
"thyme":("Thymus vulgaris thyme leaves","thyme|thymus vulgaris"),
"moringa":("Moringa oleifera leaves","moringa oleifera"),
"dried-lemon":("dried lime black lime loomi","dried lime|black lime|loomi|limoo"),
"anise":("Pimpinella anisum anise seeds","pimpinella anisum|aniseed|anise seeds"),
}
exact={"calendula":["Calendulae flos dried.jpg","Rillke","by-sa/3.0"],"dill":["Dill herbs.jpg","SA, The Green Ark Bostanie","by/4.0"],"dried-beetroot":["Half dried beetroot.jpg","Rukkyah","by-sa/4.0"],"dried-garlic":["Knoflookpoeder.jpg","Ibu","zero/1.0"],"dried-onion":["Onion Powder, Penzeys Spices, Arlington Heights MA.jpg","John Phelan","by-sa/3.0"],"hibiscus":["Dried roselle.jpg","Fumikas Sagisavas","zero/1.0"],"lemongrass":["Cymbopogon citratus lemongrass plant in garden.jpg","Undeka 11","by-sa/4.0"],"liquorice":["Sections of liquorice root.jpg","Salil Kumar Mukherjee","by-sa/4.0"],"marjoram":["Marjoram Leaves and Buds.jpg","Misterneedlemouse","zero/1.0"],"parsley":["Petroselinum crispum 002.JPG","H. Zell","by-sa/3.0"],"peppermint":["Menthae piperitae folium 008182.jpg","Rillke","by-sa/3.0"],"spearmint":["Mint leaves (Mentha spicata).jpg","Commonists","by-sa/4.0"],"sage":["Salviae folium 095252.jpg","Rillke","by-sa/3.0"],"dried-lemon":["Dried Lime.jpg","Mervat Salman","by-sa/4.0"],"sesame":["Sesame seeds closeup.jpg","국립국어원","by-sa/2.0/kr"]}
queries={key:queries[key] for key in exact}
UA={"User-Agent":"VerdleafCatalogMediaRefresh/1.0 (https://github.com/karimelzoser/verdleaf)"}
def get(url,**kw):
    for attempt in range(3):
        try:
            r=requests.get(url,headers=UA,timeout=30,**kw)
            if r.status_code in (429,503):time.sleep(4*(attempt+1));continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt==2:raise
            time.sleep(2)
    raise RuntimeError("rate limited")
def plain(md,k):
    return BeautifulSoup(md.get(k,{}).get("value",""),"html.parser").get_text(" ",strip=True)
def collect(item):
    import hashlib
    key,_=item
    name,credit,lic=exact[key]
    filename=name.replace(" ","_")
    encoded=urllib.parse.quote(filename,safe="")
    source="https://commons.wikimedia.org/wiki/File:"+encoded
    license="https://creativecommons.org/"+("publicdomain/" if lic.startswith("zero/") else "licenses/")+lic+"/"
    digest=hashlib.md5(filename.encode()).hexdigest()
    # Wikimedia's canonical file storage path is derived from the normalized filename.
    raw="https://upload.wikimedia.org/wikipedia/commons/"+digest[0]+"/"+digest[:2]+"/"+encoded
    urls=[raw,"https://commons.wikimedia.org/wiki/Special:FilePath/"+encoded+"?width=1000"]
    for url in urls:
        try:
            response=get(url)
            if urllib.parse.urlparse(response.url).hostname!="upload.wikimedia.org":continue
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(response.content))).convert("RGB")
            if min(im.size)<250:continue
            im.thumbnail((1000,1000))
            path=media/(key+".webp");im.save(path,"WEBP",quality=85)
            small=im.copy();small.thumbnail((360,360));thumb=media/(key+"-360.webp");small.save(thumb,"WEBP",quality=82)
            entry={"path":str(path.relative_to(root)),"source":source,"credit":credit,"license":license,"kind":"botanical reference","width":im.width,"height":im.height,"modified":"Resized and converted to WebP.","responsive":[{"path":str(thumb.relative_to(root)),"width":small.width},{"path":str(path.relative_to(root)),"width":im.width}]}
            print("FOUND",key,source,license,flush=True)
            return key,entry
        except Exception as e:print("DOWNLOAD ERROR",key,str(e),flush=True)
    print("NO SUITABLE LICENSED IMAGE",key,flush=True)
    return key,None

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    found=dict(pool.map(collect,queries.items()))
found={k:v for k,v in found.items() if v}
manifest["products"].update(found)
# Mechanical drying is a process, not a botanical identity; don't misrepresent an unverified process photo.
legacy=set(queries)|{"dried-lemon-mechanical"}
for k in legacy:
    if k not in found and k in {"sage","dried-lemon","sesame","dried-lemon-mechanical"}:manifest["products"].pop(k,None)
manifest_path.write_text("window.VERDLEAF_MEDIA="+json.dumps(manifest,ensure_ascii=False)+";\n")
# Rewrite all public static pages, including responsive sources, Open Graph and JSON-LD.
def old_key(url):
    path=urllib.parse.urlparse(url or "").path
    m=re.search(r"(?:^|/)media/(?:optimized/|fresh/|fresh-v20/|fresh-v21/)?([^/]+)\.webp$",path)
    if not m:return None
    k=re.sub(r"-(?:320|360)$","",m.group(1))
    return k if k in legacy else None
def local(path, page):return os.path.relpath(root/path,page.parent).replace(os.sep,"/")
def set_image(img,entry,page):
    img["src"]=local(entry["path"],page)
    img["width"]=str(entry["width"]);img["height"]=str(entry["height"])
    if img.has_attr("srcset"):img["srcset"]=", ".join(local(x["path"],page)+" "+str(x["width"])+"w" for x in entry["responsive"])
def absolute(entry):return "https://karimelzoser.github.io/verdleaf/"+entry["path"]
def rewrite_data(v):
    if isinstance(v,dict):
        for k in list(v):
            x=v[k]
            if k=="image" and isinstance(x,str) and old_key(x):
                e=manifest["products"].get(old_key(x))
                if e:v[k]=absolute(e)
                else:del v[k]
            else:rewrite_data(x)
    elif isinstance(v,list):
        for x in v:rewrite_data(x)
pages=0
for page in sorted(root.rglob("index.html")):
    if page==root/"index.html" or "approval" in page.parts or ".git" in page.parts:continue
    soup=BeautifulSoup(page.read_text(),"html.parser")
    ar=soup.html.get("lang")=="ar" if soup.html else False
    for img in soup.find_all("img"):
        k=old_key(img.get("src"))
        if not k:continue
        entry=manifest["products"].get(k);figure=img.find_parent("figure")
        if not entry:
            if figure:figure.decompose()
            else:img.decompose()
            continue
        set_image(img,entry,page)
        if figure:
            caption=figure.find("figcaption") or soup.new_tag("figcaption")
            caption.clear()
            caption.append("صورة نباتية مرجعية · " if ar else "Botanical reference photograph · ")
            for href,label in [(entry["source"],entry["credit"]),(entry["license"],"License" if not ar else "الترخيص")]:
                a=soup.new_tag("a",href=href);a.string=label;caption.append(a);caption.append(" · ")
            caption.append("Resized / WebP" if not ar else "تم تغيير الحجم والصيغة")
            if not caption.parent:figure.append(caption)
    for tag in soup.find_all("meta",attrs={"property":"og:image"}):
        k=old_key(tag.get("content"))
        if k:tag["content"]=absolute(manifest["products"][k]) if k in manifest["products"] else "https://karimelzoser.github.io/verdleaf/media/brand-lockup.svg"
    for tag in soup.find_all("script",type="application/ld+json"):
        try:
            d=json.loads(tag.string);rewrite_data(d);tag.string=json.dumps(d,ensure_ascii=False).replace("</","<\\/")
        except (ValueError,TypeError):pass
    for grid in soup.select(".seo-product"):
        if not grid.find("figure"):grid["class"]=grid.get("class",[])+["no-image"]
    # Restore missing image elements using the actual product slug.
    for a in soup.select(".seo-grid article a"):
        if a.find("img") or not a.find("h2"):continue
        href=a.get("href","")
        match=re.search(r"(?:^|/)products/([^/]+)/$",href)
        if not match or match.group(1) not in manifest["products"]:continue
        e=manifest["products"][match.group(1)]
        img=soup.new_tag("img",alt="",loading="lazy",decoding="async")
        set_image(img,e,page);a.insert(0,img)
    for grid in soup.select(".seo-product.no-image"):
        e=manifest["products"].get(page.parent.name)
        if not e:continue
        figure=soup.new_tag("figure")
        img=soup.new_tag("img",alt=page.parent.name.replace("-"," "),fetchpriority="high")
        set_image(img,e,page);figure.append(img)
        caption=soup.new_tag("figcaption");caption.append("صورة نباتية مرجعية · " if ar else "Botanical reference photograph · ")
        for href,label in [(e["source"],e["credit"]),(e["license"],"الترخيص" if ar else "License")]:
            a=soup.new_tag("a",href=href);a.string=label;caption.append(a);caption.append(" · ")
        caption.append("تم تغيير الحجم والصيغة" if ar else "Resized / WebP")
        figure.append(caption);grid.insert(0,figure);grid["class"]=[c for c in grid.get("class",[]) if c!="no-image"]
        meta=soup.find("meta",attrs={"property":"og:image"})
        if meta:meta["content"]=absolute(e)
        for tag in soup.find_all("script",type="application/ld+json"):
            try:
                data=json.loads(tag.string)
                for obj in data.get("@graph",[]):
                    if obj.get("@type")=="Product":obj["image"]=absolute(e)
                tag.string=json.dumps(data,ensure_ascii=False).replace("</","<\\/")
            except (ValueError,TypeError):pass
    # Remove footer photography and duplicate internal links, retaining contact and copyright.
    for footer in soup.find_all("footer"):
        for a in footer.find_all("a"):
            if not a.get("href","").startswith("mailto:"):a.decompose()
        box=footer.find("div")
        if box and not box.find("span"):
            span=soup.new_tag("span");span.string="© فيردليف جلوبال" if ar else "© Verdleaf Global";box.insert(0,span)
    page.write_text(str(soup));pages+=1
# Add new images to the interactive page using existing named application cards.
page=root/"index.html";s=page.read_text()
for key,title in [("chamomile","Herbal infusions"),("fennel","Food manufacturing"),("hibiscus","Beverages")]:
    if key not in found:continue
    e=found[key];pattern=r'(<article>)(<h2[^>]*>[^<]*'+re.escape(title)+r'[^<]*</h2>)'
    tag='<img src="'+html.escape(e["path"])+'" alt="'+key+'" width="'+str(e["width"])+'" height="'+str(e["height"])+'" loading="lazy" decoding="async">'
    s=re.sub(pattern,lambda m:m.group(1)+tag+m.group(2),s,count=1)
s=s.replace("media-manifest.js?v=20","media-manifest.js?v=21")
page.write_text(s)
css=root/"seo.css";css.write_text(css.read_text()+"\n.seo-product.no-image{display:block;max-width:850px}.seo-footer{justify-content:space-between}\n")
# Public credit register: retain current licensed editorial references and newly sourced product references.
entries={}
for k,e in list(manifest["products"].items())+list(manifest.get("references",{}).items()):
    if e.get("path") and e.get("source") and e.get("license"):entries[e["path"]]=e
credit_cards=[]
for path,e in sorted(entries.items()):
    esc=html.escape
    credit_cards.append('<article><img src="'+esc(path)+'" alt="" loading="lazy" width="360"><h2>'+esc(pathlib.Path(path).stem.replace("-"," "))+'</h2><p>'+esc(e.get("credit",""))+'</p><p><a href="'+esc(e["source"])+'">Source</a> · <a href="'+esc(e["license"])+'">License</a></p><p>'+esc(e.get("modified",""))+'</p></article>')
(root/"photography.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Photography credits | Verdleaf</title><link rel="stylesheet" href="site.css"><style>.credit-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px}.credit-grid img{width:100%;height:180px;object-fit:cover}.credit-grid article{padding:12px}</style></head><body><main class="shell"><a href="./">Return to Verdleaf</a><h1>Photography credits</h1><p>Reference imagery illustrates ingredients and agricultural context, not Verdleaf-owned facilities or commercial lots.</p><div class="credit-grid">'+''.join(credit_cards)+'</div></main></body></html>')
report={"newLicensedPhotos":len(found),"requestedReplacements":len(queries),"missing":sorted((set(queries)|{"dried-lemon-mechanical"})-set(manifest["products"])),"staticPagesUpdated":pages,"totalProductReferencePhotos":len(manifest["products"]),"sources":found}
(root/"media-refresh-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps({k:v for k,v in report.items() if k!="sources"},ensure_ascii=False),flush=True)
