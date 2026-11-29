"""Prepare verified-photo assets and a portable CMS media bundle; do not publish commercial claims."""
import pathlib,json,hashlib,urllib.parse,io,os,re,shutil
import requests
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
root=pathlib.Path("preview");cat=root/"catalogue.js";data=json.loads(cat.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
manifest=json.loads((root/"media-manifest.js").read_text().strip().removeprefix("window.VERDLEAF_MEDIA=").removesuffix(";"))
products={p["key"]:p for p in data};out=root/"media/form-photos";out.mkdir(exist_ok=True)
# Original source descriptions explicitly identify dried ginger slices and coarsely grated liquorice root.
targets=[("ginger","Cut","Dried ginger slices.jpg","Fumikas Sagisavas","https://creativecommons.org/publicdomain/zero/1.0/"),("liquorice","Cut","Liquiritiae radix suessholzwurzel.jpg","Alcibiades","https://creativecommons.org/publicdomain/mark/1.0/")]
new=0
for key,form,file,author,license in targets:
    p=products[key];v=next(x for x in p["variants"] if x["form"]==form)
    if v["imageKind"]=="photograph":continue
    name=file.replace(" ","_");md5=hashlib.md5(name.encode()).hexdigest();encoded=urllib.parse.quote(name,safe="")
    url=f"https://upload.wikimedia.org/wikipedia/commons/{md5[0]}/{md5[:2]}/{encoded}"
    try:
        response=requests.get(url,headers={"User-Agent":"VerdleafCatalogue/1.0 (https://github.com/karimelzoser/verdleaf)"},timeout=25);response.raise_for_status()
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(response.content))).convert("RGB");im.thumbnail((1100,1100));dest=out/f"{key}-cut-v30.webp";im.save(dest,"WEBP",quality=87)
        v.update(image=str(dest.relative_to(root)),imageKind="photograph",imageCredit={"path":str(dest.relative_to(root)),"source":"https://commons.wikimedia.org/wiki/File:"+encoded,"credit":author,"license":license,"width":im.width,"height":im.height,"modified":"Resized and converted to WebP.","kind":"photograph"});new+=1
    except Exception as e:print("Unavailable",key,form,str(e))
# Use the licensed exact-form photograph as the ingredient image for tarragon.
terr=products["tarragon"];tv=next(v for v in terr["variants"] if v["form"]=="Whole / leaf")
if tv["imageKind"]=="photograph":
    previous=manifest["products"]["tarragon"]["path"]
    manifest["products"]["tarragon"]={**tv["imageCredit"],"kind":"product reference"}
    for v in terr["variants"]:
        if v["imageKind"]!="photograph":v["image"]=tv["image"]
    (root/"media-manifest.js").write_text("window.VERDLEAF_MEDIA="+json.dumps(manifest,ensure_ascii=False,separators=(",",":"))+";\n")
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
for page in root.rglob("index.html"):
    if page.parent.parent.name!="products" or page.parent.name not in products:continue
    p=products[page.parent.name];soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar"
    for card,v in zip(soup.select(".form-collection-grid article"),p["variants"]):
        if v["imageKind"]!="photograph":continue
        for img in card.find_all("img"):img.decompose()
        for a in card.find_all("a"):
            if "Request a sample" in a.get_text() or "اطلب عينة" in a.get_text():a.decompose()
        e=v["imageCredit"];img=soup.new_tag("img",src=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/"),alt=p["name_ar"]+" — "+v["name_ar"] if ar else p["name"]+" — "+v["name"],loading="lazy",width=str(e.get("width",800)),height=str(e.get("height",600)));card.insert(0,img)
    page.write_text(str(soup))
# Maintain separate mandatory photo credits.
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser")
for x in soup.select("#form-rights-v30"):x.decompose()
sec=soup.new_tag("section",id="form-rights-v30");h=soup.new_tag("h2");h.string="Additional product-form photography";sec.append(h)
for p in data:
    for v in p["variants"]:
        e=v.get("imageCredit",{})
        if not e or not e["path"].endswith("-v30.webp"):continue
        a=soup.new_tag("article");h=soup.new_tag("h3");h.string=p["name"]+" — "+v["name"];a.append(h);t=soup.new_tag("p");t.string=e["credit"]+" · "+e["modified"];a.append(t)
        for title,href in [("Original photograph",e["source"]),("License",e["license"])]:
            l=soup.new_tag("a",href=href);l.string=title;a.append(l);a.append(" · ")
        sec.append(a)
soup.find("main").append(sec);credits.write_text(str(soup))
for path in ["index.html","admin-demo.html"]:
    f=root/path;f.write_text(re.sub(r"catalogue\.js\?v=\d+","catalogue.js?v=29",f.read_text()))
forms=[v for p in data for v in p["variants"]];count=sum(v["imageKind"]=="photograph" for v in forms)
report={"products":len(data),"forms":len(forms),"formPhotographs":count,"ingredientPhotoFallbacks":len(forms)-count,"illustrationsPublished":0,"missingExactFormPhotographs":[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]}
(root/"form-photo-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
# Media transfer package deliberately excludes ingredient photos as substitutes for commercial forms.
bundle=pathlib.Path("catalogue-media-bundle");(bundle/"images").mkdir(parents=True,exist_ok=True);rows=[];skipped=[]
def add(p,form,e):
    if not e:return
    source=e.get("source","");license=e.get("license","");credit=e.get("credit","")
    if not (source.startswith("https://") and license.startswith("https://creativecommons.org/") and credit):skipped.append([p["key"],form,"rights metadata missing"]);return
    path=root/e["path"]
    if not path.is_file():raise RuntimeError("Missing file "+str(path))
    with Image.open(path) as im:
        im=ImageOps.exif_transpose(im).convert("RGB");im.thumbnail((1200,1200));buf=io.BytesIO();im.save(buf,"WEBP",quality=88);content=buf.getvalue()
    hash=hashlib.sha256(content).hexdigest();dest="images/"+hash+".webp";(bundle/dest).write_bytes(content)
    rows.append({"slug":p["slug"],"form":form,"file":dest,"sha256":hash,"alt":p["name"]+(" — "+form if form else " — ingredient photograph"),"credit":(credit+"; resized for web")[:255],"source_url":source,"license_url":license})
for p in data:
    add(p,None,manifest["products"].get(p["key"]))
    for v in p["variants"]:
        if v["imageKind"]=="photograph":add(p,v["form"],v.get("imageCredit"))
(bundle/"catalogue-media.json").write_text(json.dumps({"version":1,"images":rows},ensure_ascii=False,indent=2))
(bundle/"coverage.json").write_text(json.dumps({"ingredientPhotos":sum(x["form"] is None for x in rows),"formPhotos":sum(x["form"] is not None for x in rows),"excluded":skipped},ensure_ascii=False,indent=2))
(bundle/"README.txt").write_text("Use the secure Laravel backend. Run php artisan db:seed --class=PreviewCatalogueSeeder, then php artisan verdleaf:import-catalogue-media /path/to/bundle for a dry run; add --apply after checking the inventory. This attaches images to draft records only. It does not approve commercial specifications or publish products. Preserve all photo rights information.")
print("PHOTO_COVERAGE",json.dumps({k:v for k,v in report.items() if k!="missingExactFormPhotographs"}),"new",new)
print("BUNDLE", (bundle/"coverage.json").read_text())
