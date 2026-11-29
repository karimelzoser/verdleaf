"""Replace form drawings with verified-license photographs of the matching commercial form.
An illustration remains explicitly labeled when no trustworthy exact match exists."""
import pathlib,json,re,urllib.parse,io,os,html,concurrent.futures,time
import requests
from bs4 import BeautifulSoup
from PIL import Image,ImageOps
root=pathlib.Path("preview");out=root/"media"/"form-photos";out.mkdir(parents=True,exist_ok=True)
def readjs(path,prefix):
    return json.loads(path.read_text().strip().removeprefix(prefix).removesuffix(";"))
cat=root/"catalogue.js";data=readjs(cat,"window.VERDLEAF_CATALOGUE=")
manifest=readjs(root/"media-manifest.js","window.VERDLEAF_MEDIA=")
# Confirmed filenames from the existing ingredient collection that show a matching material form.
existing={
"black-seeds-nigella":"Whole seeds","caraway":"Whole seeds","fenugreek":"Whole seeds","anise":"Whole seeds","sesame":"Whole seeds","cumin":"Whole seeds","sunflower":"Whole seeds","pumpkin-seeds":"Whole seeds","watermelon-seeds":"Whole seeds",
"frankincense":"Whole / pieces","ginger":"Whole / pieces","liquorice":"Whole / pieces","calendula":"Whole flowers","hibiscus":"Whole calyces","peppermint":"Whole / leaf","stevia":"Whole / leaf","bay-leaves":"Whole / leaf","dried-garlic":"Powder","dried-onion":"Powder","fennel-leaves":"Cut"
}
# Strict terms for ingredient identity and form in the image title.
alias={
"black-seeds-nigella":"nigella|black cumin|black seed",
"chamomile":"matricaria|german chamomile|german camomile",
"calendula":"calendula|pot marigold",
"hibiscus":"roselle|hibiscus sabdariff|hibisci sabdariff|bissap",
"lemongrass":"lemongrass|lemon grass|cymbopogon",
"liquorice":"liquorice|licorice|glycyrrhiza",
"molokhia":"molokhia|molokheya|mulukhiyah|corchorus",
"peppermint":"peppermint|menthae piperitae|mentha piperita",
"spearmint":"spearmint|mentha spicata",
"sage":"salvia officinalis|salviae folium|dried sage",
"coriander-leaves":"coriander leaves|cilantro|coriandrum.*leav",
"fennel-leaves":"fennel leaves|foeniculum.*leav",
"fenugreek-leaves":"fenugreek leaves|kasuri methi",
"lemon-balm":"lemon balm|melissa",
"bay-leaves":"bay leaves|laurus nobilis",
"sunflower":"sunflower seed",
"pumpkin-seeds":"pumpkin seed|pepita",
"watermelon-seeds":"watermelon seed",
"dried-lemon":"dried lime|black lime|dried lemon|loomi|limoo",
"dried-beetroot":"beetroot|beet root|beta vulgaris",
"dried-garlic":"garlic|knoflook",
"dried-onion":"onion|allium cepa",
"tarragon":"tarragon|estragon|artemisia dracunculus",
"savory":"savory|satureja|bohnenkraut"
}
form_terms={
"Whole / leaf":("dried whole leaves","dried|dry|folium|getrocknet"),
"Cut":("dried chopped cut","chopped|cut|sliced|shredded|flakes|crumbled"),
"Powder":("powder","powder|pulver|poeder|ground|milled"),
"Whole flowers":("dried whole flowers","dried|dry|flos"),
"TBC":("tea bag cut dried","tea.bag cut|tbc|fine cut"),
"Cut / TBC":("dried cut","chopped|cut|crushed|shredded"),
"Whole calyces":("dried calyces","dried|dry|calyces|flos"),
"Crushed":("crushed dried","crushed|chopped|broken"),
"Whole seeds":("whole seeds","seed|fruit|semen|pepita"),
"Ground":("ground powder","powder|pulver|poeder|ground|milled"),
"Whole / pieces":("dried pieces","dried|dry|pieces|root|resin"),
"Flakes / granules":("dehydrated flakes","flakes|granules|granulated"),
"Dried yellow lemon":("yellow dried lemon","yellow|light|golden"),
"Dried black lemon":("black dried lime","black lime|black lemon|loomi|limoo"),
"Mechanically dried":("mechanically dried lemon","mechanical|machine.dried|dehydrator")
}
# Direct filenames previously individually identified, matched to one form only.
exact={
("chamomile","Whole flowers"):"Matricariae flos dried.jpg",
("rosemary","Whole / leaf"):"Rosemary leaves.jpg",
("hibiscus","Whole calyces"):"Hibiscus sabdariffa dried.jpg",
("oregano","Whole / leaf"):"Oregano dried.JPG",
}
UA={"User-Agent":"VerdleafCommercialFormCatalogue/1.0 (https://github.com/karimelzoser/verdleaf)"}
def get(url,**kw):
    r=requests.get(url,headers=UA,timeout=18,**kw);r.raise_for_status();return r
def val(md,key):
    return BeautifulSoup(md.get(key,{}).get("value",""),"html.parser").get_text(" ",strip=True)
def candidate(p,v,entry):
    if not entry or not entry.get("path") or not entry.get("source") or not entry.get("license"):return None
    path=root/entry["path"]
    if not path.is_file():return None
    return {**entry,"kind":"photograph","modified":entry.get("modified","Resized and converted to WebP.")}
def retrieve(p,v):
    key=p["key"];form=v["form"];name=p["name"];idx=p["forms"].index(form)+1
    if existing.get(key)==form:
        e=candidate(p,v,manifest["products"].get(key))
        if e:return key,form,e
    identity=alias.get(key,re.escape(name.lower()))
    query,terms=form_terms[form]
    params={"action":"query","format":"json","generator":"search","gsrsearch":name+" "+query+" filetype:bitmap","gsrnamespace":6,"gsrlimit":8,"prop":"imageinfo","iiprop":"url|extmetadata|mime","iiurlwidth":900}
    if (key,form) in exact:params={"action":"query","format":"json","titles":"File:"+exact[key,form],"prop":"imageinfo","iiprop":"url|extmetadata|mime","iiurlwidth":900}
    try:
        pages=get("https://commons.wikimedia.org/w/api.php",params=params).json().get("query",{}).get("pages",{}).values()
        for page in sorted(pages,key=lambda x:x.get("index",999)):
            title=page.get("title","").replace("_"," ")
            if not re.search(identity,title,re.I) or not re.search(terms,title,re.I):continue
            if re.search(r"illustration|drawing|herbarium|diagram|logo|packaging|bottle|label|shop|women|worker|market|recipe|cooking|dish|meal|field|garden|mixed|mix |powdered sugar",title,re.I):continue
            if form.startswith("Whole") and re.search(r"powder|ground|pulver|poeder|chopped|cut|crushed|sliced|flakes",title,re.I):continue
            if form in ("TBC","Cut / TBC") and "tea" in title.lower() and "cup" in title.lower():continue
            inf=page.get("imageinfo",[{}])[0];md=inf.get("extmetadata",{})
            lic=val(md,"LicenseShortName");licurl=val(md,"LicenseUrl");credit=val(md,"Artist");source=inf.get("descriptionurl","")
            if not re.match(r"^(CC BY(?:-SA)? [1-4]\.[0-9]|CC0|Public domain)",lic,re.I):continue
            if not credit and not re.search("public domain|CC0",lic,re.I):continue
            if not licurl and "Public domain" in lic:licurl="https://creativecommons.org/publicdomain/mark/1.0/"
            if not licurl and "CC0" in lic:licurl="https://creativecommons.org/publicdomain/zero/1.0/"
            if not licurl.startswith(("https://creativecommons.org/","http://creativecommons.org/")):continue
            raw=inf.get("thumburl") or inf.get("url","")
            if urllib.parse.urlparse(raw).hostname!="upload.wikimedia.org" or not source.startswith("https://commons.wikimedia.org/"):continue
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(get(raw).content))).convert("RGB")
            if min(im.size)<250:continue
            im.thumbnail((1000,1000));path=out/f"{key}-{idx}.webp";im.save(path,"WEBP",quality=87)
            e={"path":str(path.relative_to(root)),"source":source,"credit":credit or "Public domain","license":licurl.replace("http://","https://"),"kind":"photograph","width":im.width,"height":im.height,"modified":"Resized and converted to WebP."}
            print("PHOTO",key,form,title,flush=True)
            return key,form,e
    except Exception as e:print("UNAVAILABLE",key,form,str(e),flush=True)
    return key,form,None
jobs=[(p,v) for p in data for v in p["variants"]]
def run(x):return retrieve(*x)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(run,jobs))
found={(k,f):e for k,f,e in results if e}
# Never silently use a single source for different forms.
seen=set()
for p in data:
    for v in p["variants"]:
        e=found.get((p["key"],v["form"]))
        if e and e["source"] not in seen:
            seen.add(e["source"])
            v["image"]=e["path"];v["imageKind"]="photograph";v["imageCredit"]=e
        else:v["imageKind"]="illustration"
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
bykey={p["key"]:p for p in data}
for page in root.rglob("index.html"):
    if page.parent.parent.name!="products" or page.parent.name not in bykey:continue
    p=bykey[page.parent.name];soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar"
    cards=soup.select(".form-collection-grid article")
    for card,v in zip(cards,p["variants"]):
        img=card.find("img")
        if img:
            img["src"]=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/")
            if v.get("imageCredit"):
                img["width"]=str(v["imageCredit"]["width"]);img["height"]=str(v["imageCredit"]["height"])
        label=card.find("small")
        if label:label.string=("صورة للشكل التجاري" if ar else "Product-form photograph") if v["imageKind"]=="photograph" else ("تصور للشكل" if ar else "Form illustration")
    page.write_text(str(soup))
js=root/"site.js";s=js.read_text()
s=s.replace("esc(t('Form illustration','تصور للشكل'))+' · '+esc(loc(v,'name'))","esc(v.imageKind==='photograph'?t('Product-form photograph','صورة للشكل التجاري'):t('Form illustration','تصور للشكل'))+' · '+esc(loc(v,'name'))")
js.write_text(s)
page=root/"index.html";page.write_text(page.read_text().replace("catalogue.js?v=23","catalogue.js?v=24").replace("site.js?v=23","site.js?v=24"))
# Licensed sources remain accessible on a separate media-rights page.
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser")
section=soup.new_tag("section");h=soup.new_tag("h2");h.string="Commercial-form photographs";section.append(h)
grid=soup.new_tag("div",attrs={"class":"credit-grid"});section.append(grid)
for p in data:
    for v in p["variants"]:
        e=v.get("imageCredit")
        if not e:continue
        card=soup.new_tag("article");grid.append(card);im=soup.new_tag("img",src=e["path"],alt="",loading="lazy");card.append(im)
        title=soup.new_tag("h3");title.string=p["name"]+" — "+v["name"];card.append(title)
        text=soup.new_tag("p");text.string=e["credit"]+" · "+e["modified"];card.append(text)
        for label,href in [("Source",e["source"]),("License",e["license"])]:
            a=soup.new_tag("a",href=href);a.string=label;card.append(a);card.append(" · ")
soup.find("main").append(section);credits.write_text(str(soup))
photos=sum(v["imageKind"]=="photograph" for p in data for v in p["variants"])
remaining=[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]
assert all((root/v["image"]).is_file() for p in data for v in p["variants"])
report={"products":len(data),"forms":len(jobs),"photographs":photos,"illustrationsRemaining":len(remaining),"remaining":remaining}
(root/"form-photo-coverage.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print("FORM PHOTO COVERAGE",json.dumps({k:v for k,v in report.items() if k!="remaining"}),flush=True)
