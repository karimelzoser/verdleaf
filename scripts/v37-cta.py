from pathlib import Path
from bs4 import BeautifulSoup
import re
root=Path("preview")
labels={"Configure sourcing request":"Request a quote","Ingredient profile":"View product","Explore interactive service":"View details","Explore the Botanical Atlas":"Browse products","Open the Botanical Atlas":"Browse products","Discover our roots":"About us","Discover our story":"About us","Start sourcing":"Request a quote","Build your sourcing request":"Request a quote","Explore ingredient":"View details","استكشف الخدمة":"عرض التفاصيل","اكتشف جذورنا":"عن الشركة","اكتشف قصتنا":"عن الشركة","استكشف المنتجات":"تصفح المنتجات"}
changed=0
for p in root.rglob("index.html"):
    if p==root/"index.html":continue
    soup=BeautifulSoup(p.read_text(),"html.parser"); dirty=False
    for a in soup.find_all(["a","button"]):
        if len(a.contents)!=1 or not isinstance(a.contents[0],str):continue
        old=a.get_text(strip=True)
        plain=re.sub(r"\s*[↗→]\s*$","",old)
        new=labels.get(plain,plain)
        if plain=="Explore interactive service" or plain=="استكشف الخدمة":
            href=a.get("href","")
            target=href.split("#")[-1]
            en={"company":"About us","quality":"Quality & certification","calendar":"Crop calendar","meet":"Visits & exhibitions","solutions":"Product applications","desk":"Request a quote","contact":"Contact us","catalogue":"Browse products"}
            ar={"company":"عن الشركة","quality":"الجودة والشهادات","calendar":"المواسم الزراعية","meet":"الزيارات والمعارض","solutions":"استخدامات المنتجات","desk":"طلب عرض سعر","contact":"تواصل معنا","catalogue":"تصفح المنتجات"}
            new=(ar if soup.html.get("lang")=="ar" else en).get(target,new)
        if new!=old:a.string=new;dirty=True
    if dirty:p.write_text(str(soup));changed+=1
css=root/"seo.css"
if css.is_file():
    s=css.read_text()
    if "V37 commercial buttons" not in s:css.write_text(s+"\n/* V37 commercial buttons */\n.btn{border-radius:7px!important;font-weight:650;letter-spacing:0;min-height:44px;box-shadow:none}.seo-link{text-underline-offset:4px;font-weight:600}.btn:focus-visible,.seo-link:focus-visible{outline:3px solid #c5a358;outline-offset:3px}\n")
print("Updated standalone pages",changed)
