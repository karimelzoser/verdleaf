import pathlib,json,re,random,math,html,os
from bs4 import BeautifulSoup
root=pathlib.Path("preview")
catalog=root/"catalogue.js"
data=json.loads(catalog.read_text().strip().removeprefix("window.VERDLEAF_CATALOGUE=").removesuffix(";"))
out=root/"media"/"forms";out.mkdir(exist_ok=True)
colors={"basil":"#768b42","celery":"#829751","dill":"#728b41","lemongrass":"#a5a568","marjoram":"#79865c","molokhia":"#647c39","parsley":"#648341","peppermint":"#6e8652","rosemary":"#6c8056","sage":"#8e9d75","spearmint":"#6e8c48","thyme":"#76845c","moringa":"#6e923e","chamomile":"#c5a24d","calendula":"#da9b30","hibiscus":"#81263b","black-seeds-nigella":"#363634","caraway":"#876343","coriander":"#b99a60","fennel":"#9eae68","fenugreek":"#bfa45b","sesame":"#d3bb8c","anise":"#92956a","dried-beetroot":"#8c344c","dried-garlic":"#dfcda4","dried-onion":"#d4b990","dried-lemon":"#b99d43","liquorice":"#a37b4c","frankincense":"#c8a16a","oregano":"#78854b","echinacea":"#a15d72","stevia":"#7a9844","coriander-leaves":"#738a49","fennel-leaves":"#79984d","fenugreek-leaves":"#87944d","lemon-balm":"#78984b","bay-leaves":"#8a995e","savory":"#82935c","tarragon":"#819650","cumin":"#a1834e","ginger":"#c9a76d","sunflower":"#7a7970","pumpkin-seeds":"#a2ad71","watermelon-seeds":"#54463b"}
forms={
"Whole / leaf":("Whole leaves","أوراق كاملة","Intact dried leaves; retain recognizable leaf structure.","أوراق مجففة كاملة تحافظ على شكلها.","Leaf integrity, leaf-to-stem ratio, colour and foreign matter.","سلامة الأوراق ونسبة الأوراق إلى السيقان واللون والشوائب."),
"Cut":("Cut","مقطع","Dried material cut to the requested particle size.","مادة مجففة مقطعة بالحجم المطلوب.","Cut-size distribution, fines, colour and aroma.","توزيع حجم القطع ونسبة الناعم واللون والرائحة."),
"Powder":("Powder","مسحوق","Finely milled material for uniform incorporation into blends.","مادة مطحونة ناعمة لتسهيل دمجها في الخلطات.","Mesh size, bulk density, colour, flow and moisture.","درجة الطحن والكثافة الظاهرية واللون والانسيابية والرطوبة."),
"Whole flowers":("Whole flowers","زهور كاملة","Intact dried flower heads or petals, according to the ingredient.","زهور أو رؤوس زهرية مجففة كاملة حسب المنتج.","Flower integrity, petal proportion, colour and stems.","سلامة الزهور ونسبة البتلات واللون والسيقان."),
"TBC":("Tea-bag cut","تقطيع لأكياس الشاي","Controlled smaller particles for infusion bags.","جزيئات صغيرة متجانسة لأكياس الأعشاب.","Sieve distribution, dust fraction, infusion colour and aroma.","توزيع المناخل ونسبة الغبار ولون المنقوع والرائحة."),
"Cut / TBC":("Cut / tea-bag cut","مقطع / لأكياس الشاي","Cut botanical material; agree on a sieve range for loose blends or infusion bags.","مادة نباتية مقطعة، مع تحديد نطاق المناخل للخلطات أو أكياس الأعشاب.","Particle-size distribution, fines and infusion performance.","توزيع حجم الجزيئات والناعم وخصائص المنقوع."),
"Whole calyces":("Whole calyces","كؤوس زهرية كاملة","Intact dried hibiscus calyces for blends and infusions.","كؤوس كركديه مجففة كاملة للخلطات والمشروبات.","Calyx integrity, colour, foreign matter and infusion colour.","سلامة الكؤوس واللون والشوائب ولون المنقوع."),
"Crushed":("Crushed","مجروش","Broken botanical pieces for blending and extraction.","أجزاء نباتية مجروشة للخلط والاستخلاص.","Coarse size distribution, fines, colour and aroma.","توزيع الحجم الخشن والناعم واللون والرائحة."),
"Whole seeds":("Whole seeds","بذور كاملة","Intact seeds or spice fruits, depending on botanical identity.","بذور أو ثمار توابل كاملة حسب الهوية النباتية.","Purity, size, broken seeds, foreign material and aroma.","النقاوة والحجم ونسبة الكسر والشوائب والرائحة."),
"Ground":("Ground","مطحون","Milled seed or spice material for food formulation.","بذور أو توابل مطحونة للتصنيع الغذائي.","Mesh size, aroma retention, bulk density and moisture.","درجة الطحن والحفاظ على الرائحة والكثافة الظاهرية والرطوبة."),
"Whole / pieces":("Whole / pieces","كامل / قطع","Dried intact material or coarse pieces appropriate to the plant part.","مادة مجففة كاملة أو قطع خشنة حسب الجزء النباتي.","Piece dimensions, uniformity, colour and foreign material.","أبعاد القطع والتجانس واللون والشوائب."),
"Flakes / granules":("Flakes / granules","رقائق / حبيبات","Dehydrated small flakes or granules for incorporation in formulations.","رقائق أو حبيبات مجففة للاستخدام في التركيبات.","Flake or granule size, rehydration, fines and colour.","حجم الرقائق أو الحبيبات وإعادة الترطيب والناعم واللون."),
"Dried yellow lemon":("Dried yellow lemon","ليمون أصفر مجفف","Whole dried citrus with a yellow-to-tan appearance.","ثمار حمضيات مجففة كاملة بلون أصفر إلى بني فاتح.","Fruit diameter, skin condition, colour, moisture and aroma.","قطر الثمار وحالة القشرة واللون والرطوبة والرائحة."),
"Dried black lemon":("Dried black lemon","ليمون أسود مجفف","Dark dried citrus used for its distinctive flavor in savory blends.","حمضيات مجففة داكنة ذات نكهة مميزة للخلطات.","Fruit diameter, darkness, skin integrity and aroma.","قطر الثمار ودرجة اللون الداكن وسلامة القشرة والرائحة."),
"Mechanically dried":("Mechanically dried","مجفف ميكانيكياً","Citrus prepared by controlled mechanical drying; agree on final form and process requirements.","حمضيات مجهزة بالتجفيف الميكانيكي مع الاتفاق على الشكل النهائي ومتطلبات العملية.","Final form, drying conditions, moisture, colour and process documentation.","الشكل النهائي وظروف التجفيف والرطوبة واللون ومستندات العملية.")
}
checks={
"herbs":("Identity, leaf-to-stem ratio, colour, aroma, moisture, microbiology and pesticide residue limits as applicable.","الهوية ونسبة الأوراق إلى السيقان واللون والرائحة والرطوبة والميكروبيولوجي ومتبقيات المبيدات حسب الاستخدام."),
"flowers":("Identity, flower/petal or calyx proportion, colour, moisture, foreign matter and infusion characteristics.","الهوية ونسبة الزهور أو البتلات أو الكؤوس واللون والرطوبة والشوائب وخصائص المنقوع."),
"seeds":("Identity, seed purity, broken material, aroma, moisture, microbiology and contaminant limits as applicable.","الهوية ونقاوة البذور ونسبة الكسر والرائحة والرطوبة والميكروبيولوجي وحدود الملوثات حسب الاستخدام."),
"produce":("Identity, size, moisture, colour, rehydration performance and microbiological requirements.","الهوية والحجم والرطوبة واللون وخصائص إعادة الترطيب والمتطلبات الميكروبيولوجية."),
"roots":("Identity, purity, piece size, moisture, appearance and application-specific quality requirements.","الهوية والنقاوة وحجم القطع والرطوبة والمظهر ومتطلبات الجودة حسب الاستخدام.")
}
special={"chamomile":("Typically planted October–November; harvested February–May in the regional calendar.","تزرع عادة في أكتوبر–نوفمبر وتحصد في فبراير–مايو وفق التقويم الإقليمي."),"calendula":("Typically planted September–October; harvested February–May in the regional calendar.","تزرع عادة في سبتمبر–أكتوبر وتحصد في فبراير–مايو وفق التقويم الإقليمي."),"fennel":("Typically planted October–November; harvested around May in the regional calendar.","يزرع عادة في أكتوبر–نوفمبر ويحصد نحو مايو وفق التقويم الإقليمي.")}
def tint(col,m):
    v=[int(col[i:i+2],16) for i in (1,3,5)];return "#"+"".join(f"{max(0,min(255,int(x*m))):02x}" for x in v)
def illustration(p,form,path):
    key=p["key"];c=colors[key];rng=random.Random(key+"|"+form);parts=[]
    if form=="Dried black lemon":c="#665045"
    elif form=="Mechanically dried":c="#d8af5c"
    powder=form in ("Powder","Ground")
    chopped=form in ("Cut","TBC","Cut / TBC","Crushed","Flakes / granules")
    count=420 if powder else 160 if chopped else 42 if p["category"]=="seeds" else 20
    if key=="dried-lemon" and not powder:count=7
    for i in range(count):
        angle=rng.random()*math.tau;rad=math.sqrt(rng.random());x=400+rad*211*math.cos(angle);y=289+rad*150*math.sin(angle);rot=rng.randint(0,359)
        shade=tint(c,rng.uniform(.7,1.22));stroke=tint(shade,.76)
        if powder:
            z=rng.uniform(1.2,5);shape=f'<circle r="{z:.1f}" fill="{shade}" opacity=".85"/>'
        elif chopped:
            z=rng.uniform(5,17 if form!="TBC" else 9);shape=f'<path d="M{-z:.1f} -3 L{z*.6:.1f} {-z*.5:.1f} L{z:.1f} 2 L{-z*.3:.1f} {z*.5:.1f}Z" fill="{shade}" stroke="{stroke}" stroke-width=".6"/>'
        elif key=="dried-lemon":
            z=rng.uniform(27,42);shape=f'<circle r="{z:.1f}" fill="{shade}" stroke="{stroke}" stroke-width="2"/><path d="M-8 -18 Q-16 0 -4 17 M7 -15 Q15 0 8 17" fill="none" stroke="{stroke}" stroke-width="1.5"/>'
        elif p["category"]=="flowers" and key!="hibiscus":
            z=rng.uniform(9,18);petal="#e9dfbd" if key=="chamomile" else tint(c,1.3);shape="".join(f'<ellipse cx="0" cy="{-z:.1f}" rx="{z*.33:.1f}" ry="{z*.75:.1f}" transform="rotate({j*45})" fill="{petal}" stroke="{stroke}" stroke-width=".6"/>' for j in range(8))+f'<circle r="{z*.55:.1f}" fill="{shade}"/>'
        elif p["category"]=="seeds":
            z=rng.uniform(7,15);shape=f'<ellipse rx="{z:.1f}" ry="{z*.38:.1f}" fill="{shade}" stroke="{stroke}" stroke-width=".8"/><path d="M{-z*.8:.1f} 0H{z*.8:.1f}" stroke="{stroke}" opacity=".6"/>'
        elif p["category"]=="herbs":
            z=rng.uniform(14,34);w=z*(.19 if key in ("rosemary","dill","lemongrass","fennel-leaves","tarragon") else .45);shape=f'<path d="M{-z:.1f} 0 Q0 {-w*2:.1f} {z:.1f} 0 Q0 {w*2:.1f} {-z:.1f} 0Z" fill="{shade}" stroke="{stroke}" stroke-width="1"/><path d="M{-z*.9:.1f} 0H{z*.85:.1f}" stroke="{stroke}" stroke-width="1"/>'
        else:
            z=rng.uniform(13,26);shape=f'<path d="M{-z:.1f} -8 L{-z*.2:.1f} {-z*.7:.1f} L{z:.1f} -5 L{z*.6:.1f} {z*.6:.1f} L{-z*.7:.1f} {z*.7:.1f}Z" fill="{shade}" stroke="{stroke}" stroke-width="1.2"/>'
        parts.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot})">{shape}</g>')
    if powder:parts.insert(0,f'<ellipse cx="400" cy="289" rx="216" ry="155" fill="{tint(c,.91)}"/>')
    title=html.escape(p["name"]+" — "+forms[form][0])
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600" role="img"><title>{title} — form illustration</title><defs><radialGradient id="bg"><stop stop-color="#f5f1e4"/><stop offset="1" stop-color="#dbe4d0"/></radialGradient><radialGradient id="dish"><stop stop-color="#fffdf3"/><stop offset=".9" stop-color="#f2ecdb"/><stop offset="1" stop-color="#d5cbb5"/></radialGradient></defs><rect width="800" height="600" fill="url(#bg)"/><ellipse cx="400" cy="316" rx="284" ry="215" fill="#394431" opacity=".13"/><ellipse cx="400" cy="290" rx="270" ry="202" fill="url(#dish)" stroke="#ccc4ad" stroke-width="2"/><ellipse cx="400" cy="290" rx="243" ry="178" fill="none" stroke="#e1d9c7" stroke-width="2"/>{"".join(parts)}<path d="M62 535H738" stroke="#b2bfaa"/><text x="64" y="563" font-family="Arial,sans-serif" font-size="13" letter-spacing="2" fill="#354c39">VERDLEAF / FORM STUDY</text><text x="736" y="563" text-anchor="end" font-family="Arial,sans-serif" font-size="13" fill="#354c39">{html.escape(p["profileCode"])}</text></svg>'
    path.write_text(svg)
records={}
for p in data:
    p.pop("source",None);p.pop("formNote",None);p.pop("identityStatus",None)
    variants=[]
    for i,f in enumerate(p["forms"]):
        name,ar,desc,desc_ar,spec,spec_ar=forms[f]
        filename=f'{p["key"]}-{i+1}.svg';illustration(p,f,out/filename)
        variants.append({"form":f,"name":name,"name_ar":ar,"description":desc,"description_ar":desc_ar,"spec":spec,"spec_ar":spec_ar,"image":"media/forms/"+filename})
    p["variants"]=variants
    p["quality"],p["quality_ar"]=checks[p["category"]]
    p["season"],p["season_ar"]=special.get(p["key"],("Contact our export team for the current crop origin, planting and harvest window.","تواصل مع فريق التصدير لتحديد منشأ المحصول ومواعيد الزراعة والحصاد الحالية."))
    records[p["key"]]=p
catalog.write_text("window.VERDLEAF_CATALOGUE="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
def local(path,page):return os.path.relpath(root/path,page.parent).replace(os.sep,"/")
def append_text(parent,tag,text,soup):
    x=soup.new_tag(tag);x.string=text;parent.append(x);return x
# Strip customer-facing legacy links, retain the current business email and licensing register.
for page in root.rglob("index.html"):
    if page==root/"index.html" or ".git" in page.parts:continue
    soup=BeautifulSoup(page.read_text(),"html.parser")
    ar=soup.html.get("lang")=="ar"
    for a in soup.find_all("a",href=True):
        if re.match(r"https?://(?:www\.)?verdleaf\.com(?:/|$)",a["href"],re.I) or "fao.org" in a["href"]:
            a.decompose()
    for cap in soup.find_all("figcaption"):
        if cap.find("a"):
            cap.clear();cap.append("صورة توضيحية للمنتج" if ar else "Ingredient imagery")
    for el in soup.select("p"):
        for old,new in [("This preview does not assert active certification.",""),("Reference identity and enquiry forms are not a confirmed grade or stock offer. Confirm species, grade and availability with the export team.","Choose your preferred form and discuss the grade and availability with our export team."),("Historical regional guidance, not Verdleaf's current farm schedule or stock availability.","Seasonal timing varies with region and crop year.")]:
            if old in el.get_text() and len(el.contents)==1:el.string=el.get_text().replace(old,new).strip()
    for p in soup.select(".seo-note"):
        p.string="اختر الشكل المطلوب وتواصل معنا لتأكيد المواصفات والتوافر." if ar else "Choose your preferred form and contact our team to confirm specifications and availability."
    if page.parent.name in records and page.parent.parent.name=="products":
        p=records[page.parent.name]
        article=soup.select_one(".seo-product article")
        if article:
            chips=article.select_one(".seo-chips")
            if chips:chips.decompose()
            for h in article.find_all("h2"):
                if "forms" in h.get_text().lower() or "الأشكال" in h.get_text():h.decompose()
            section=soup.new_tag("section",attrs={"class":"form-collection"})
            append_text(section,"h2","الأشكال والتجهيزات" if ar else "Commercial forms",soup)
            grid=soup.new_tag("div",attrs={"class":"form-collection-grid"});section.append(grid)
            for v in p["variants"]:
                card=soup.new_tag("article");grid.append(card)
                img=soup.new_tag("img",src=local(v["image"],page),alt=(p["name_ar"]+" — "+v["name_ar"] if ar else p["name"]+" — "+v["name"]),loading="lazy",width="800",height="600");card.append(img)
                append_text(card,"small","تصور للشكل" if ar else "Form illustration",soup)
                append_text(card,"h3",v["name_ar"] if ar else v["name"],soup)
                append_text(card,"p",v["description_ar"] if ar else v["description"],soup)
                append_text(card,"p",v["spec_ar"] if ar else v["spec"],soup)
            product=article.parent;product.insert_after(section)
            details=soup.new_tag("section",attrs={"class":"seo-details"})
            for label,value in [
              ("Quality parameters",p["quality_ar"] if ar else p["quality"]),
              ("Planting & harvest",p["season_ar"] if ar else p["season"]),
              ("Packaging & storage","عبوات مناسبة للمواد الغذائية، محكمة الغلق، مع تحديد الوزن والخامة والحفظ في مكان جاف وبارد بعيداً عن الضوء والرطوبة." if ar else "Discuss sealed food-contact packaging, pack weight and liner. Store in a cool, dry place away from light and moisture."),
              ("Export & documentation","حدد الوجهة وشروط التسليم والكمية والمواصفات وشهادة التحليل المطلوبة." if ar else "Specify destination, delivery terms, order quantity, technical requirements and batch documentation.")]:
                label_ar={"Quality parameters":"معايير الجودة","Planting & harvest":"الزراعة والحصاد","Packaging & storage":"التعبئة والتخزين","Export & documentation":"التصدير والمستندات"}[label]
                append_text(details,"h2",label_ar if ar else label,soup);append_text(details,"p",value,soup)
            section.insert_after(details)
    page.write_text(str(soup))
# Update interactive experience.
page=root/"index.html";s=page.read_text()
s=re.sub(r'<a\b[^>]*href="https?://(?:www\.)?verdleaf\.com[^"]*"[^>]*>[\s\S]*?</a>','',s,flags=re.I)
s=re.sub(r'<p class="small"><a href="https://www\.fao\.org[^"]*"[^>]*>.*?</a></p>','',s,flags=re.S)
s=s.replace("CHAMOMILE / BOTANICAL REFERENCE","CHAMOMILE / FLOWERING SEASON").replace("Regional reference photograph","Agricultural landscape").replace("صورة زراعية مرجعية","مشهد زراعي").replace("Illustrative global sourcing motif","International sourcing").replace("رسم توضيحي للتوريد العالمي","التوريد العالمي")
s=s.replace("Explore indicative planting and harvest periods reported in an FAO regional study. Historical regional guidance, not Verdleaf's current farm schedule or stock availability.","Explore seasonal planting and harvest windows. Contact our export team for current crop availability.")
s=s.replace("This website preview does not collect or submit data. You can review a request and open your email application to contact Verdleaf yourself.","Review your request and send it to our export team by email.")
s=s.replace("Requests are prepared locally. No booking is confirmed by this preview.","Our team will confirm your appointment by email.")
s=s.replace("catalogue.js?v=5","catalogue.js?v=23").replace("site.js?v=22","site.js?v=23")
page.write_text(s)
js=root/"site.js";s=js.read_text()
start=s.index("function renderProduct(p){");end=s.index("$('productBody').querySelectorAll('[data-form]')",start)
new=r'''function renderProduct(p){selected=p;if(!p.forms.includes(form))form=p.forms[0];const v=p.variants.find(x=>x.form===form);const loc=(x,k)=>lang==='ar'?x[k+'_ar']:x[k];const variantImage=x=>'<img src="'+esc(x.image)+'" alt="'+esc(names(p)+' — '+loc(x,'name'))+'" width="800" height="600" loading="lazy" decoding="async">';
const gallery='<figure class="product-visual"><img src="'+esc(v.image)+'" alt="'+esc(names(p)+' — '+loc(v,'name'))+'" width="800" height="600"><figcaption>'+esc(t('Form illustration','تصور للشكل'))+' · '+esc(loc(v,'name'))+'</figcaption><div class="form-thumbs">'+p.variants.map(x=>'<button data-form="'+esc(x.form)+'" aria-pressed="'+(form===x.form)+'">'+variantImage(x)+'<span>'+esc(loc(x,'name'))+'</span></button>').join('')+'</div></figure>';
const row=(label,value)=>'<div><dt>'+esc(label)+'</dt><dd>'+esc(value)+'</dd></div>';
$('productBody').innerHTML='<div class="product-layout">'+gallery+'<div class="product-info"><div class="eyebrow">'+esc(t(...cats[p.category]))+'</div><h1>'+esc(names(p))+'</h1><div class="passport-identity"><em>'+esc(p.botanical)+'</em><span>'+esc(p.profileCode)+'</span></div><p>'+esc(loc(p,'description'))+'</p><h3>'+esc(loc(v,'name'))+'</h3><p>'+esc(loc(v,'description'))+'</p><dl class="passport-facts">'+row(t('Plant part','الجزء النباتي'),loc(p,'part'))+row(t('Form requirements','متطلبات الشكل'),loc(v,'spec'))+'</dl><div class="actions"><button class="btn solid" id="addItem">'+t('Add to Buyer Desk +','أضف إلى طلب التوريد')+'</button><a class="text-link" href="#desk">'+t('View shortlist','عرض القائمة')+'</a></div><p id="addStatus" role="status"></p><div class="detail-list"><details open><summary>'+t('Applications & quality','الاستخدامات والجودة')+'</summary><p>'+esc(p.applications.map(a=>t(a,apps[a]||a)).join(' · '))+'</p><p>'+esc(loc(p,'quality'))+'</p></details><details open><summary>'+t('Cultivation & harvest','الزراعة والحصاد')+'</summary><p>'+esc(loc(p,'season'))+'</p><a href="#calendar">'+t('Explore crop seasons ↗','استكشف المواسم الزراعية')+'</a></details><details open><summary>'+t('Packaging & storage','التعبئة والتخزين')+'</summary><p>'+t('Discuss sealed food-contact packaging, pack weight and liner. Store in a cool, dry place away from light and moisture.','حدد العبوات المناسبة للمواد الغذائية والوزن والخامة. تحفظ في مكان جاف وبارد بعيداً عن الضوء والرطوبة.')+'</p></details><details open><summary>'+t('Export & technical documents','التصدير والمستندات الفنية')+'</summary><p>'+t('Specify quantity, destination, delivery terms and required tests. Our export team will confirm grade, availability, specifications and relevant documents.','حدد الكمية والوجهة وشروط التسليم والاختبارات المطلوبة. يؤكد فريق التصدير الدرجة والتوافر والمواصفات والمستندات.')+'</p></details></div><a class="text-link" href="'+(lang==='ar'?'ar/':'')+'products/'+esc(p.slug)+'/">'+t('Full ingredient profile ↗','ملف المنتج الكامل')+'</a></div></div>';
'''
s=s[:start]+new+s[end:]
s=s.replace("const formLabel=f=>t(f,formNames[f]||f);","const formLabel=f=>{const v=data.flatMap(p=>p.variants||[]).find(v=>v.form===f);return v?t(v.name,v.name_ar):t(f,formNames[f]||f)};")
s=s.replace("(image(p)?picture(p):'')+'<div><h3>'+esc(names(p))","'<img src=\"'+esc(p.variants.find(v=>v.form===i.form).image)+'\" alt=\"\" loading=\"lazy\">'+'<div><h3>'+esc(names(p))")
js.write_text(s)
css="\n.form-thumbs{display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:8px;margin-top:12px}.form-thumbs button{border:1px solid #d0dac8;background:#f8f6ee;padding:6px;border-radius:10px;cursor:pointer;color:#26422f;font:inherit;font-size:12px;text-align:center}.form-thumbs button[aria-pressed=true]{outline:2px solid #416d45;outline-offset:1px}.form-thumbs img{width:100%;height:auto!important;aspect-ratio:4/3;object-fit:contain;border-radius:6px}.form-collection{margin:30px 0}.form-collection-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px}.form-collection-grid article{padding:12px;border:1px solid #d4dfcd;border-radius:14px;background:#fffef7}.form-collection-grid img{display:block;width:100%;height:auto;border-radius:9px}.form-collection-grid small{font-size:11px;color:#53684e}.form-collection-grid h3{font-size:17px;margin:8px 0}.form-collection-grid p{font-size:13px}.product-visual>img{object-fit:contain!important;aspect-ratio:4/3;height:auto!important}\n"
for path in [root/"seo.css",root/"public-bundle.css"]:
    path.write_text(path.read_text()+css)
# Keep an attribution register reachable from a discrete legal page, not the sales copy.
credits=root/"photography.html"
if credits.exists():
    page=root/"contact-us"/"index.html";soup=BeautifulSoup(page.read_text(),"html.parser");footer=soup.find("footer");a=soup.new_tag("a",href="../photography.html");a.string="Media rights";(footer.find("div") or footer).append(a);page.write_text(str(soup))
total=sum(len(p["variants"]) for p in data)
assert total==122
assert all((root/v["image"]).is_file() for p in data for v in p["variants"])
(root/"form-coverage.json").write_text(json.dumps({"products":len(data),"forms":total,"images":total,"kind":"original form illustrations","missing":[]},indent=2))
print("Verified",len(data),"products and",total,"form image files.")
