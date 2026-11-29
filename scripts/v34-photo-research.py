import pathlib,json,hashlib,urllib.parse,io,re,concurrent.futures,time
import requests
from PIL import Image,ImageOps
from bs4 import BeautifulSoup
root=pathlib.Path("preview")
data=json.loads((root/"catalogue.js").read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
out=pathlib.Path("photo-review/v34");out.mkdir(parents=True,exist_ok=True)
headers={"User-Agent":"VerdleafImageResearch/1.0 (https://github.com/karimelzoser/verdleaf)"}
# Sources individually found on Commons; these are candidates, not automatic approvals.
manual=[
("savory","Cut","Bohnenkraut (Saturea) getrocknetes Gewürzkraut.-Josef Schlaghecken.jpg","Josef Schlaghecken","https://creativecommons.org/licenses/by-sa/4.0/"),
("cumin","Whole seeds","Dry-cumin-seeds.jpg","Humbads","https://creativecommons.org/licenses/by-sa/3.0/"),
("dried-garlic","Powder","Garlic Powder, Penzeys Spices, Arlington Heights MA.jpg","John Phelan","https://creativecommons.org/licenses/by-sa/3.0/"),
("dried-onion","Flakes / granules","Dried onion 08.jpg","MaiDenzel","https://creativecommons.org/licenses/by-sa/4.0/"),
]
review_needed={("rosemary","Whole / leaf"),("chamomile","Whole flowers"),("dried-garlic","Powder"),("fenugreek-leaves","Whole / leaf"),("tarragon","Whole / leaf"),("cumin","Whole seeds")}
def make_query(p,v):
    name=p["name"]
    if p["key"]=="black-seeds-nigella":name="Nigella sativa black seed"
    if p["key"]=="molokhia":name="molokhia Corchorus olitorius"
    if p["key"]=="savory":name="summer savory Satureja"
    if p["key"]=="dried-lemon":name="dried lime loomi"
    if p["key"]=="frankincense":name="frankincense resin"
    terms={"Whole / leaf":"dried whole leaves","Cut":"dried chopped cut","Powder":"powder ground","Whole flowers":"dried whole flower heads","Cut / TBC":"dried tea cut petals","TBC":"dried tea bag cut","Whole calyces":"dried whole calyces","Crushed":"dried crushed calyces","Whole seeds":"whole dry seeds","Ground":"ground seed powder","Whole / pieces":"dehydrated pieces","Flakes / granules":"dehydrated flakes granules","Dried yellow lemon":"yellow dried lime","Dried black lemon":"black dried lime","Mechanically dried":"hot air mechanically dried lemon"}
    return name+" "+terms.get(v["form"],v["name"]+" dried")
jobs=[(p,v) for p in data for v in p["variants"] if v.get("imageKind")!="photograph" or (p["key"],v["form"]) in review_needed]
def save_candidate(url,source,credit,lic,slug,form,tag):
    if not url.startswith("https://") or not source.startswith("https://") or not lic.startswith("https://creativecommons.org/") or not credit:raise ValueError("Missing rights information")
    r=requests.get(url,headers=headers,timeout=(8,18),stream=True);r.raise_for_status()
    content=bytearray()
    for block in r.iter_content(65536):
        content.extend(block)
        if len(content)>20_000_000:raise ValueError("Image too large")
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(content))).convert("RGB")
    if min(im.size)<240:raise ValueError("Low resolution")
    im.thumbnail((1000,1000))
    key=hashlib.sha256((slug+"|"+form+"|"+source).encode()).hexdigest()[:15]
    dest=out/(slug+"-"+key+".webp");im.save(dest,"WEBP",quality=85)
    return {"path":dest.as_posix(),"source":source,"credit":credit,"license":lic,"width":im.width,"height":im.height,"kind":"candidate","modified":"Resized and converted to WebP.","searchProvider":tag}
direct={}
for slug,form,filename,author,license in manual:
    name=filename.replace(" ","_");h=hashlib.md5(name.encode()).hexdigest();enc=urllib.parse.quote(name,safe="")
    try:
        e=save_candidate(f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{enc}","https://commons.wikimedia.org/wiki/File:"+enc,author,license,slug,form,"manual Commons research")
        direct.setdefault((slug,form),[]).append(e)
    except Exception as ex: print("MANUAL ERROR",slug,form,str(ex),flush=True)
def search(job):
    p,v=job;slug=p["key"];form=v["form"];q=make_query(p,v)
    row={"product":p["name"],"key":slug,"form":form,"name":v["name"],"query":q,"candidates":direct.get((slug,form),[]),"errors":[],"searchLinks":{"openverse":"https://openverse.org/search/image?q="+urllib.parse.quote(q),"commons":"https://commons.wikimedia.org/w/index.php?search="+urllib.parse.quote(q)+"&title=Special:MediaSearch&type=image"}}
    # Openverse returns public-domain/Creative Commons metadata from multiple collections.
    try:
        r=requests.get("https://api.openverse.org/v1/images/",params={"q":q,"license":"cc0,pdm,by,by-sa","page_size":5,"mature":"false"},headers=headers,timeout=(6,12));r.raise_for_status()
        for item in r.json().get("results",[])[:3]:
            source=item.get("foreign_landing_url") or "";lic=item.get("license_url") or "";credit=item.get("creator") or ""
            title=item.get("title") or ""
            if re.search(r"\b(illustration|drawing|herbarium|recipe|dish|logo|packet|packaging|mixture|blend)\b",title,re.I):continue
            if not source.startswith("https://") or not lic.startswith("https://creativecommons.org/") or not credit:continue
            # Search results are not visually approved. Keep link and rights metadata, not public catalogue.
            row["candidates"].append({"source":source,"credit":credit,"license":lic,"title":title,"url":item.get("url"),"kind":"candidate","searchProvider":"Openverse"})
    except Exception as e:row["errors"].append(str(e))
    # Always preserve the search link even when external APIs rate-limit or return nothing.
    print("SEARCH",slug,form,"candidates",len(row["candidates"]),"errors",len(row["errors"]),flush=True)
    return row
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(search,jobs))
(out/"search-register.json").write_text(json.dumps({"sourceCatalogue":"V32","searched":len(rows),"manualDownloads":sum(len(v) for v in direct.values()),"rows":rows},ensure_ascii=False,indent=2))
# Candidate review, internal repository only, not linked by public website.
html=['<!doctype html><meta charset="utf-8"><title>Verdleaf photo review</title><style>body{font:16px system-ui;margin:25px}article{border-bottom:1px solid #ccc;padding:16px}img{max-width:260px;max-height:200px;object-fit:contain}a{display:inline-block;margin:6px}</style><h1>Commercial-form photography — review queue</h1><p>Candidate images are not approved commercial samples. Check ingredient, preparation, licensing and visual quality before publishing.</p>']
import html as H
for r in rows:
    esc=lambda x:H.escape(str(x or ""),quote=True)
    html.append("<article><h2>"+esc(r["product"])+" — "+esc(r["name"])+"</h2><p>"+esc(r["query"])+"</p>")
    for c in r["candidates"]:
        if c.get("path"):html.append('<img src="'+esc(pathlib.Path(c["path"]).name)+'" alt="Candidate photograph">')
        html.append('<a href="'+esc(c["source"])+'">'+esc(c.get("title",c["credit"]))+'</a><a href="'+esc(c["license"])+'">License</a>')
    for k,v in r["searchLinks"].items():html.append('<a href="'+esc(v)+'">'+esc(k)+' search</a>')
    html.append("</article>")
(out/"index.html").write_text("".join(html))
print("SUMMARY",json.dumps({"searched":len(rows),"manualDownloads":sum(len(v) for v in direct.values()),"candidateForms":sum(bool(r["candidates"]) for r in rows),"apiErrors":sum(bool(r["errors"]) for r in rows)}),flush=True)
