import pathlib,json,io,os,re,hashlib,urllib.parse
import requests
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
root=pathlib.Path("preview");cat=root/"catalogue.js";mf=root/"media-manifest.js"
data=json.loads(cat.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
manifest=json.loads(mf.read_text().strip().removeprefix("window.VERDLEAF_MEDIA=").removesuffix(";"))
products={p["key"]:p for p in data};out=root/"media/form-photos";out.mkdir(exist_ok=True)
# Actual original photographs visually inspected on Commons. Explicitly distinguish grade-unspecified references.
targets=[
("cumin","Whole seeds","Dry-cumin-seeds.jpg","Humbads","https://creativecommons.org/licenses/by-sa/3.0/","photograph","",""),
("lemongrass","Whole / leaf","Dried lemon grasses.jpg","Halima Waziri","https://creativecommons.org/licenses/by-sa/4.0/","photograph","",""),
("chamomile","Whole flowers","Loose leaf chamomile tea.jpg","ianakoz","https://creativecommons.org/licenses/by-sa/4.0/","form-reference","Dried chamomile flower heads and fragments · whole-flower grade on request","رؤوس وأجزاء زهور البابونج المجففة · تحدد درجة الزهور الكاملة عند الطلب"),
("dried-garlic","Flakes / granules","Garlic Powder, Penzeys Spices, Arlington Heights MA.jpg","John Phelan","https://creativecommons.org/licenses/by-sa/3.0/","photograph","Granulated garlic · particle size on request","ثوم محبب · يحدد حجم الحبيبات عند الطلب"),
]
def variant(key,form):return next(v for v in products[key]["variants"] if v["form"]==form)
added=[]
for key,form,file,author,lic,kind,note,note_ar in targets:
    name=file.replace(" ","_");digest=hashlib.md5(name.encode()).hexdigest();enc=urllib.parse.quote(name,safe="")
    try:
        r=requests.get(f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{enc}",headers={"User-Agent":"VerdleafCatalogue/1.0 (https://github.com/karimelzoser/verdleaf)"},timeout=25);r.raise_for_status()
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
        if key=="chamomile": # Crop to dry material, omit the adjacent brewed tea.
            w,h=im.size;im=im.crop((int(w*.47),int(h*.30),int(w*.88),int(h*.83)))
        im.thumbnail((1200,1200));dest=out/(key+"-"+str(products[key]["forms"].index(form)+1)+"-v35.webp");im.save(dest,"WEBP",quality=89)
        v=variant(key,form);e={"path":dest.relative_to(root).as_posix(),"source":"https://commons.wikimedia.org/wiki/File:"+enc,"credit":author,"license":lic,"width":im.width,"height":im.height,"modified":"Cropped, resized and converted to WebP." if key=="chamomile" else "Resized and converted to WebP.","kind":kind}
        v.update(image=e["path"],imageKind=kind,imageCredit=e)
        if note:v.update(photoNote=note,photoNote_ar=note_ar)
        added.append((key,form,e))
        print("IMPORTED",key,form,kind,flush=True)
    except Exception as e:print("FAILED",key,form,str(e),flush=True)
# Existing real photo shows rosemary needle fragments rather than assured intact leaves.
v=variant("rosemary","Whole / leaf");cut=variant("rosemary","Cut")
if v["imageKind"]=="photograph" and cut["imageKind"]=="ingredient":
    cut.update(image=v["image"],imageKind="photograph",imageCredit=v["imageCredit"])
    v.update(image=manifest["products"]["rosemary"]["path"],imageKind="ingredient");v.pop("imageCredit",None)
# Remove retail-shaker powder classification. Granules are not fine powder.
v=variant("dried-garlic","Powder");v["imageKind"]="ingredient";v.pop("imageCredit",None)
# Use the confirmed source for the ingredient cards too, keeping per-form image classifications separate.
for key,form,e in added:
    if key in ("cumin","lemongrass","dried-garlic","chamomile"):
        old=manifest["products"][key]["path"];manifest["products"][key]={**e,"kind":"product reference"}
        for v in products[key]["variants"]:
            if v["imageKind"]=="ingredient" and v["image"]==old:v["image"]=e["path"]
# Existing marjoram leaves and buds source: dried herb, not proven whole-leaf grade.
v=variant("marjoram","Whole / leaf");e=manifest["products"]["marjoram"].copy()
if v["imageKind"]=="ingredient" and e.get("source") and e.get("credit"):
    v.update(image=e["path"],imageKind="form-reference",imageCredit={**e,"kind":"form-reference"},photoNote="Dried marjoram leaves and buds · whole-leaf grade on request",photoNote_ar="أوراق وبراعم البردقوش المجففة · تحدد الدرجة عند الطلب")
    added.append(("marjoram","Whole / leaf",v["imageCredit"]))
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n");mf.write_text("window.VERDLEAF_MEDIA="+json.dumps(manifest,ensure_ascii=False,separators=(",",":"))+";\n")
for page in root.rglob("index.html"):
    if page.parent.parent.name!="products" or page.parent.name not in products:continue
    p=products[page.parent.name];soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar"
    for card,v in zip(soup.select(".form-collection-grid article"),p["variants"]):
        for img in card.find_all("img"):img.decompose()
        for x in card.select(".form-photo-caption"):x.decompose()
        for a in card.find_all("a"):
            if "Request a sample" in a.get_text() or "اطلب عينة" in a.get_text():a.decompose()
        if v["imageKind"] in ("photograph","form-reference"):
            e=v["imageCredit"];img=soup.new_tag("img",src=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/"),alt=(p["name_ar"]+" — "+v["name_ar"] if ar else p["name"]+" — "+v["name"]),width=str(e.get("width",800)),height=str(e.get("height",600)),loading="lazy");card.insert(0,img)
            if v.get("photoNote"):
                n=soup.new_tag("p",attrs={"class":"form-photo-caption"});n.string=v.get("photoNote_ar" if ar else "photoNote");card.append(n)
        else:
            a=soup.new_tag("a",href=os.path.relpath(root/"index.html",page.parent).replace(os.sep,"/")+("?lang=ar" if ar else "")+"#product/"+str(p["id"]));a.string="اطلب عينة من هذا الشكل" if ar else "Request a sample of this form";card.append(a)
    page.write_text(str(soup))
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser")
for x in soup.select("#rights-v35"):x.decompose()
sec=soup.new_tag("section",id="rights-v35");h=soup.new_tag("h2");h.string="Additional ingredient photographs";sec.append(h)
for key,form,e in added:
    a=soup.new_tag("article");h=soup.new_tag("h3");h.string=products[key]["name"]+" — "+form;a.append(h);p=soup.new_tag("p");p.string=e["credit"]+" · "+e.get("modified","Resized for web.");a.append(p)
    for label,url in [("Source",e["source"]),("License",e["license"])]:
        l=soup.new_tag("a",href=url);l.string=label;a.append(l);a.append(" · ")
    sec.append(a)
soup.find("main").append(sec);credits.write_text(str(soup))
for filename in ["index.html","admin-demo.html"]:
    f=root/filename;f.write_text(re.sub(r"(catalogue|media-manifest)\.js\?v=\d+",r"\1.js?v=35",f.read_text()))
forms=[v for p in data for v in p["variants"]];exact=sum(v["imageKind"]=="photograph" for v in forms);refs=sum(v["imageKind"]=="form-reference" for v in forms)
assert all((root/v["image"]).is_file() for v in forms)
report={"products":len(data),"forms":len(forms),"formPhotographs":exact,"formReferencePhotographs":refs,"ingredientPhotoFallbacks":len(forms)-exact-refs,"newSources":len(added),"missingExactFormPhotographs":[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]}
(root/"form-photo-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2));print("COVERAGE",json.dumps({k:v for k,v in report.items() if k!="missingExactFormPhotographs"}),flush=True)
