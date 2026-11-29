"""Import individually identified, licensed exact-form photos and remove drawing assets from public catalogue."""
import pathlib,json,re,hashlib,urllib.parse,io,os,concurrent.futures
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
import requests
root=pathlib.Path("preview")
cat=root/"catalogue.js"
data=json.loads(cat.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
manifest=json.loads((root/"media-manifest.js").read_text().strip().removeprefix("window.VERDLEAF_MEDIA=").removesuffix(";"))
out=root/"media"/"form-photos";out.mkdir(exist_ok=True)
# Candidate images individually sourced from Commons file descriptions; license and author confirmed before downloading.
targets={
("basil","Cut"):("Basilikum (Ocimum basilicum) getrocknet - Josef Schlaghecken.jpg","Schlaghecken Josef","licenses/by-sa/4.0"),
("parsley","Cut"):("Parsley Dried.JPG","Miansari66","publicdomain/mark/1.0"),
("chamomile","Whole flowers"):("Matricariae flos dried.jpg","Rillke","licenses/by-sa/3.0"),
("rosemary","Whole / leaf"):("Rosemary leaves.jpg","Mauro Cateb","licenses/by-sa/4.0"),
("coriander","Ground"):("Coriander Powder.jpg","Gaurav Dhwaj Khadka","licenses/by-sa/4.0"),
("coriander","Whole seeds"):("Coriander seeds close up.jpeg","Sanjay_ach","licenses/by-sa/4.0"),
("fennel","Whole seeds"):("Fennel seeds.jpg","KENPEI","licenses/by-sa/3.0"),
("ginger","Powder"):("Ginger powder (1).jpg","Fumikas Sagisavas","publicdomain/zero/1.0"),
("cumin","Ground"):("Cumin powder.JPG","Zeynel Cebeci","licenses/by-sa/4.0"),
("moringa","Powder"):("Moringa oleifera powder.jpg","CNEcija12345","licenses/by-sa/4.0"),
}
UA={"User-Agent":"VerdleafCatalog/1.0 (https://github.com/karimelzoser/verdleaf)"}
def download(item):
    (key,form),(filename,author,license)=item
    p=next(p for p in data if p["key"]==key);v=next(v for v in p["variants"] if v["form"]==form)
    if v.get("imageKind")=="photograph":return key,form,None
    name=filename.replace(" ","_");digest=hashlib.md5(name.encode()).hexdigest();encoded=urllib.parse.quote(name,safe="")
    url="https://upload.wikimedia.org/wikipedia/commons/"+digest[0]+"/"+digest[:2]+"/"+encoded
    try:
        r=requests.get(url,headers=UA,timeout=25);r.raise_for_status()
        image=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
        if min(image.size)<250:raise ValueError("insufficient size")
        image.thumbnail((1200,1200));dest=out/(key+"-"+str(p["forms"].index(form)+1)+"-v25.webp");image.save(dest,"WEBP",quality=86)
        return key,form,{"path":str(dest.relative_to(root)),"source":"https://commons.wikimedia.org/wiki/File:"+encoded,"credit":author,"license":"https://creativecommons.org/"+license+"/","width":image.width,"height":image.height,"modified":"Resized and converted to WebP.","kind":"photograph"}
    except Exception as e:print("Unavailable",key,form,str(e),flush=True);return key,form,None
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:found={(k,f):e for k,f,e in pool.map(download,targets.items()) if e}
# Correct existing questionable match: chopped fresh fennel leaves are not commercial dried cut material.
for p in data:
    for v in p["variants"]:
        e=found.get((p["key"],v["form"]))
        if e:v["image"]=e["path"];v["imageKind"]="photograph";v["imageCredit"]=e
        if p["key"]=="fennel-leaves" and v["form"]=="Cut" and "Foeniculum_vulgare_leaves_chopped" in v.get("imageCredit",{}).get("source",""):v["imageKind"]="ingredient";v.pop("imageCredit",None)
        if v.get("imageKind")!="photograph":
            v["imageKind"]="ingredient";v["image"]=manifest["products"][p["key"]]["path"];v.pop("imageCredit",None)
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
products={p["key"]:p for p in data}
for page in root.rglob("index.html"):
    if page.parent.parent.name!="products" or page.parent.name not in products:continue
    soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar";p=products[page.parent.name]
    for card,v in zip(soup.select(".form-collection-grid article"),p["variants"]):
        img=card.find("img");label=card.find("small")
        if v["imageKind"]=="photograph":
            if img:
                img["src"]=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/")
                e=v.get("imageCredit",{});img["width"]=str(e.get("width",800));img["height"]=str(e.get("height",600))
            if label:label.decompose()
        else:
            if img:img.decompose()
            if label:label.decompose()
            a=soup.new_tag("a",href=os.path.relpath(root/"index.html",page.parent).replace(os.sep,"/")+("?lang=ar" if ar else "")+"#product/"+str(p["id"]));a.string="اطلب عينة من هذا الشكل" if ar else "Request a sample of this form";card.append(a)
    page.write_text(str(soup))
# Update legal attribution page without putting source links in sales copy.
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser");sec=soup.new_tag("section");h=soup.new_tag("h2");h.string="Additional commercial-form photography";sec.append(h)
for (key,form),e in found.items():
    card=soup.new_tag("article");p=soup.new_tag("p");p.string=key+" — "+form+" · "+e["credit"]+" · "+e["modified"];card.append(p)
    for label,href in [("Source",e["source"]),("License",e["license"])]:
        a=soup.new_tag("a",href=href);a.string=label;card.append(a);card.append(" · ")
    sec.append(card)
soup.find("main").append(sec);credits.write_text(str(soup))
page=root/"index.html";s=page.read_text().replace("catalogue.js?v=24","catalogue.js?v=25");page.write_text(s)
# Delete obsolete schematic files only after replacing all public references.
for path in (root/"media"/"forms").glob("*.svg"):path.unlink()
forms=[v for p in data for v in p["variants"]];photos=sum(v["imageKind"]=="photograph" for v in forms)
missing=[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]
assert all((root/v["image"]).is_file() for v in forms)
assert not any("/forms/" in v["image"] for v in forms)
report={"products":len(data),"forms":len(forms),"formPhotographs":photos,"newlyImported":len(found),"ingredientPhotoFallbacks":len(missing),"illustrationsPublished":0,"missingExactFormPhotographs":missing}
(root/"form-photo-coverage.json").write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps({k:v for k,v in report.items() if k!="missingExactFormPhotographs"}),flush=True)
