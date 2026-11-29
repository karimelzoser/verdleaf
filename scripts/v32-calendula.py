import pathlib,json,io,re,os
import requests,fitz
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
root=pathlib.Path("preview");cat=root/"catalogue.js"
data=json.loads(cat.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
p=next(p for p in data if p["key"]=="calendula")
out=root/"media/form-photos";out.mkdir(exist_ok=True)
headers={"User-Agent":"VerdleafCatalogue/1.0 (https://github.com/karimelzoser/verdleaf)"}
def fetch(url):
    r=requests.get(url,headers=headers,timeout=30);r.raise_for_status();return r.content
def pdfphoto(url,page,coords):
    doc=fitz.open(stream=fetch(url),filetype="pdf");pg=doc[page]
    rect=fitz.Rect(*(v*(pg.rect.width if i%2==0 else pg.rect.height) for i,v in enumerate(coords)))
    # Prefer the source embedded raster when its position matches the pictured area.
    candidates=[]
    for img in pg.get_image_info(xrefs=True):
        box=fitz.Rect(img["bbox"]);over=box & rect
        if over.get_area()>0:
            score=over.get_area()/max(box.get_area(),rect.get_area())
            if img["xref"] and score>.72:candidates.append((score,img["xref"]))
    if candidates:
        return Image.open(io.BytesIO(doc.extract_image(max(candidates)[1])["image"])).convert("RGB")
    pix=pg.get_pixmap(matrix=fitz.Matrix(3,3),clip=rect,alpha=False)
    return Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
def save(form,im,source,credit,lic,kind,note,note_ar,modified):
    v=next(v for v in p["variants"] if v["form"]==form)
    im=ImageOps.exif_transpose(im).convert("RGB");im.thumbnail((1200,1200))
    path=out/("calendula-"+{"Whole flowers":"whole","Cut / TBC":"cut","Powder":"powder"}[form]+"-v32.webp");im.save(path,"WEBP",quality=90)
    rel=path.relative_to(root).as_posix()
    v.update(image=rel,imageKind=kind,photoNote=note,photoNote_ar=note_ar,imageCredit={"path":rel,"source":source,"credit":credit,"license":lic,"width":im.width,"height":im.height,"modified":modified,"kind":kind})
    print("IMPORTED",form,im.size,kind,flush=True)
# Real dried flower stock photograph; do not claim lot-specific grade.
try:
    im=Image.open(io.BytesIO(fetch("https://images.pexels.com/photos/5562129/pexels-photo-5562129.jpeg?auto=compress&cs=tinysrgb&w=1600")))
    save("Whole flowers",im,"https://www.pexels.com/photo/dried-calendula-flowers-on-persons-hand-5562129/","Alina Vilchenko / Pexels","https://www.pexels.com/license/","form-reference","Dried calendula flowers · request a whole-head sample","زهور كالنديولا مجففة · اطلب عينة من الرؤوس الكاملة","Resized and converted to WebP.")
except Exception as e:
    print("Whole photo failed:",e,flush=True)
    v=p["variants"][0];v["imageKind"]="ingredient";v.pop("imageCredit",None)
# Figure 1 visibly shows dried petals/fragments; no evidence of a defined TBC sieve grade.
try:
    im=pdfphoto("https://assets.cureus.com/uploads/original_article/pdf/177044/20230910-358-fqd0ia.pdf",1,(315/1024,469/1449,913/1024,991/1449))
    save("Cut / TBC",im,"https://doi.org/10.7759/cureus.43308","Prabhu Venkatesh et al., Cureus 15(8): e43308 (2023), Figure 1","https://creativecommons.org/licenses/by/4.0/","form-reference","Dried petals and fragments · cut size agreed on request","بتلات وأجزاء مجففة · يحدد حجم التقطيع عند الطلب","Figure 1 photographic panel extracted and converted to WebP.")
except Exception as e:print("Cut photo failed:",e,flush=True)
# Figure 1a is specifically identified as dried C. officinalis flower powder. CC BY 4.0.
try:
    im=pdfphoto("https://jphs.juw.edu.pk/index.php/jphs/article/download/134/97",2,(451/1088,561/1408,609/1088,751/1408))
    save("Powder",im,"https://doi.org/10.37962/jphs.v2i4.134","Fazal et al., RADS J Pharm Allied Health Sci. 2(4):203–210, Figure 1a","https://creativecommons.org/licenses/by/4.0/","photograph","Calendula flower powder · reference sample","مسحوق زهور الكالنديولا · عينة مرجعية","Figure 1a photographic panel extracted and converted to WebP.")
except Exception as e:print("Powder photo failed:",e,flush=True)
# Accurate Arabic botanical name, not chrysanthemum.
p["name_ar"]="كالنديولا (آذريون طبي)"
p["aliases"]=list(dict.fromkeys(p["aliases"]+["آذريون","الآذريون الطبي"]))
cat.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
# Update static detail cards in both languages.
for page in [root/"products/calendula/index.html",root/"ar/products/calendula/index.html"]:
    soup=BeautifulSoup(page.read_text(),"html.parser");ar=soup.html.get("lang")=="ar"
    cards=soup.select(".form-collection-grid article")
    if len(cards)!=3:raise RuntimeError("Expected three static form cards: "+str(page))
    for card,v in zip(cards,p["variants"]):
        for img in card.find_all("img"):img.decompose()
        for x in card.select(".form-photo-caption"):x.decompose()
        if v["imageKind"] in ("photograph","form-reference"):
            for a in card.find_all("a"):
                if "Request a sample" in a.get_text() or "اطلب عينة" in a.get_text():a.decompose()
            e=v["imageCredit"];img=soup.new_tag("img",src=os.path.relpath(root/v["image"],page.parent).replace(os.sep,"/"),alt=(p["name_ar"]+" — "+v["name_ar"] if ar else p["name"]+" — "+v["name"]),width=str(e["width"]),height=str(e["height"]),loading="lazy");card.insert(0,img)
            note=soup.new_tag("p",attrs={"class":"form-photo-caption"});note.string=v.get("photoNote_ar" if ar else "photoNote",v["name_ar" if ar else "name"]);card.append(note)
    page.write_text(str(soup))
credits=root/"photography.html";soup=BeautifulSoup(credits.read_text(),"html.parser")
for sec in soup.select("#calendula-v32"):sec.decompose()
sec=soup.new_tag("section",id="calendula-v32");h=soup.new_tag("h2");h.string="Calendula commercial form references";sec.append(h)
for v in p["variants"]:
    e=v.get("imageCredit")
    if not e:continue
    a=soup.new_tag("article");h=soup.new_tag("h3");h.string=v["name"];a.append(h)
    d=soup.new_tag("p");d.string=e["credit"]+" · "+e["modified"];a.append(d)
    for label,url in [("Original source",e["source"]),("License",e["license"])]:
        link=soup.new_tag("a",href=url);link.string=label;a.append(link);a.append(" · ")
    sec.append(a)
soup.find("main").append(sec);credits.write_text(str(soup))
# Show all verified photographs AND accurately labelled form-specific references.
js=root/"site.js";s=js.read_text()
s=s.replace("const variantImage=x=>x.imageKind==='photograph'?", "const hasFormPhoto=x=>['photograph','form-reference'].includes(x.imageKind);const variantImage=x=>hasFormPhoto(x)?")
s=s.replace("(v.imageKind==='photograph'?'<img src=", "(hasFormPhoto(v)?'<img src=")
s=s.replace("esc(loc(v,'name'))+'</figcaption>':picture(p)", "esc(loc(v,'photoNote')||loc(v,'name'))+'</figcaption>':picture(p)")
# Missing pictures are explicitly differentiated by text, not duplicated or mislabeled.
s=s.replace("variantImage(x)+'<span>'+esc(loc(x,'name'))+'</span>", "variantImage(x)+'<span>'+esc(loc(x,'name'))+'</span>'+(hasFormPhoto(x)?'':'<small class=\"form-sample-hint\">'+t('Sample on request','عينة عند الطلب')+'</small>')+'")
js.write_text(s)
css=root/"public-bundle.css";css.write_text(css.read_text()+"""\n/* Commercial-form gallery: all known form photographs visible at once. */\n.form-thumbs{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(92px,1fr));gap:10px;align-items:stretch}.form-thumbs button{display:flex!important;flex-direction:column;gap:7px;align-items:center;justify-content:flex-start;min-width:0;padding:8px}.form-thumbs button img{display:block!important;width:100%;height:105px;object-fit:contain;background:#fffdf7;border-radius:5px}.form-thumbs button span{font-size:12px;line-height:1.4}.form-sample-hint{font-size:10px;opacity:.75}.product-visual>img{object-fit:contain!important;max-height:490px;width:100%;background:#f9f6ee}.product-visual figcaption{line-height:1.6}.form-collection-grid article img{object-fit:contain!important}.form-photo-caption{font-size:12px;color:#526852}\n""")
for filename in ["index.html","admin-demo.html"]:
    f=root/filename;s=f.read_text();s=re.sub(r"(catalogue|site|public-bundle)\.(js|css)\?v=\d+",r"\1.\2?v=32",s);f.write_text(s)
# Update counts: distinguish exact-form photo from reference photo that does not confirm commercial grade.
forms=[v for p in data for v in p["variants"]];exact=sum(v["imageKind"]=="photograph" for v in forms);reference=sum(v["imageKind"]=="form-reference" for v in forms)
report={"products":len(data),"forms":len(forms),"formPhotographs":exact,"formReferencePhotographs":reference,"ingredientPhotoFallbacks":len(forms)-exact-reference,"illustrationsPublished":0,"missingExactFormPhotographs":[{"product":p["name"],"form":v["name"]} for p in data for v in p["variants"] if v["imageKind"]!="photograph"]}
(root/"form-photo-coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2));print("COVERAGE",json.dumps({k:v for k,v in report.items() if k!="missingExactFormPhotographs"}),flush=True)
print("CALENDULA",[(v["form"],v["imageKind"],v["image"]) for v in p["variants"]],flush=True)
