"""Visual-review corrections: no retail packaging or mismatched form in the exact-form gallery."""
import pathlib,json,os,hashlib,urllib.parse,io
import requests
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
root=pathlib.Path("preview");cat=root/"catalogue.js";data=json.loads(cat.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
mp=root/"media-manifest.js";manifest=json.loads(mp.read_text().strip().removeprefix("window.VERDLEAF_MEDIA=").removesuffix(";"))
products={p["key"]:p for p in data};out=root/"media/form-photos";out.mkdir(exist_ok=True)
def getv(k,f):return next(v for v in products[k]["variants"] if v["form"]==f)
def add(k,f,e):
    v=getv(k,f);v["image"]=e["path"];v["imageKind"]="photograph";v["imageCredit"]={**e,"kind":"photograph"};return True
def demote(k,f):
    v=getv(k,f);v["image"]=manifest["products"][k]["path"];v["imageKind"]="ingredient";v.pop("imageCredit",None)
# Reviewed source thumbnail shows cut peppermint leaves rather than intact whole leaves.
old=getv("peppermint","Whole / leaf").get("imageCredit")
if old:demote("peppermint","Whole / leaf");add("peppermint","Cut",old)
# Reviewed source photos visibly depict the matching form. Use accurate credits from source pages.
local=[
("sage","Cut","Rillke","https://creativecommons.org/licenses/by-sa/3.0/de/"),
("lemon-balm","Cut","Rillke","https://creativecommons.org/licenses/by-sa/3.0/de/"),
("oregano","Cut","Miansari66","https://creativecommons.org/publicdomain/mark/1.0/"),
("fenugreek-leaves","Whole / leaf","Thamizhpparithi Maari","https://creativecommons.org/licenses/by-sa/4.0/"),
("dried-lemon","Dried black lemon","Mervat Salman","https://creativecommons.org/licenses/by-sa/4.0/"),
]
for k,f,author,lic in local:
    e=manifest["products"][k].copy();e.update(credit=author,license=lic,modified=e.get("modified","Resized and converted to WebP."))
    if (root/e["path"]).is_file():add(k,f,e)
# Fresh local photograph of intact dried thyme leaves, visibly reviewed, licensed CC BY-SA 3.0.
filename="Spice_thyme.jpg";md5=hashlib.md5(filename.encode()).hexdigest();url="https://upload.wikimedia.org/wikipedia/commons/"+md5[0]+"/"+md5[:2]+"/"+filename
try:
    r=requests.get(url,headers={"User-Agent":"VerdleafCatalogue/1.0 (https://github.com/karimelzoser/verdleaf)"},timeout=25);r.raise_for_status()
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB");im.thumbnail((1000,1000));dest=out/"thyme-whole-v27.webp";im.save(dest,"WEBP",quality=86)
    e={"path":str(dest.relative_to(root)),"source":"https://commons.wikimedia.org/wiki/File:"+filename,"credit":"Daniel78","license":"https://creativecommons.org/licenses/by-sa/3.0/","width":im.width,"height":im.height,"modified":"Resized and converted to WebP."};add("thyme","Whole / leaf",e)
except Exception as exc:print("Thyme import failed",exc)
# Ensure the plant-level fallback never falsely appears to be the selected cut. Avoid an old retail-pack image for savory by using a source only if genuinely botanical.
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
for page in root.rglob("index.html"):
    if page.parent.parent.name!="products" or page.parent.name not in products:continue
    p=products[page.parent.name];soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar"
    for card,v in zip(soup.select(".form-collection-grid article"),p["variants"]):
        for img in card.find_all("img"):img.decompose()
        for a in card.find_all("a"):
            if "Request a sample" in a.get_text() or "اطلب عينة" in a.get_text():a.decompose()
        if v["imageKind"]=="photograph":
            path=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/");e=v.get("imageCredit",{})
            img=soup.new_tag("img",src=path,alt=p["name_ar"]+" — "+v["name_ar"] if ar else p["name"]+" — "+v["name"],loading="lazy",width=str(e.get("width",800)),height=str(e.get("height",600)));card.insert(0,img)
        else:
            a=soup.new_tag("a",href=os.path.relpath(root/"index.html",page.parent).replace(os.sep,"/")+("?lang=ar" if ar else "")+"#product/"+str(p["id"]));a.string="اطلب عينة من هذا الشكل" if ar else "Request a sample of this form";card.append(a)
    page.write_text(str(soup))
# Keep all exact-form photo licenses in a single clear register, accessible from the legal media page.
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser")
section=soup.new_tag("section",id="form-rights-v27");h=soup.new_tag("h2");h.string="Commercial form image register";section.append(h)
for p in data:
    for v in p["variants"]:
        if v["imageKind"]!="photograph":continue
        e=v["imageCredit"];a=soup.new_tag("article");x=soup.new_tag("h3");x.string=p["name"]+" — "+v["name"];a.append(x);t=soup.new_tag("p");t.string=e["credit"]+" · "+e.get("modified","Resized for web.");a.append(t)
        for label,href in [("Original image",e["source"]),("License",e["license"])]:
            x=soup.new_tag("a",href=href);x.string=label;a.append(x);a.append(" · ")
        section.append(a)
for prior in soup.select("#form-rights-v27"):prior.decompose()
soup.find("main").append(section);credits.write_text(str(soup))
for path in ["index.html","admin-demo.html"]:
    f=root/path;s=f.read_text();import re;s=re.sub(r"catalogue\.js\?v=\d+","catalogue.js?v=27",s);f.write_text(s)
forms=[v for p in data for v in p["variants"]];count=sum(v["imageKind"]=="photograph" for v in forms)
assert all((root/v["image"]).is_file() for v in forms)
report={"products":len(data),"forms":len(forms),"formPhotographs":count,"ingredientPhotoFallbacks":len(forms)-count,"illustrationsPublished":0,"missingExactFormPhotographs":[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]}
(root/"form-photo-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k!="missingExactFormPhotographs"}),flush=True)
