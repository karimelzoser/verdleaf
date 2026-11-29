import {chromium} from 'playwright';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true});
const base='http://127.0.0.1:8765/';
const routes=['home','catalogue','company','quality','calendar','meet','solutions','desk','contact'];
const errors=[];const report={publicRoutes:0,productForms:0,adminModules:0,adminEdits:0,errors};
const record=async(page,name,fn)=>{try{await fn();console.log('PASS',name)}catch(e){errors.push(name+': '+e.message);console.error('FAIL',name,e.message)}};
for(const width of [390,768,1440]){
 const page=await browser.newPage({viewport:{width,height:900},reducedMotion:'reduce'});
 page.on('pageerror',e=>errors.push('runtime '+width+' '+e.message));
 for(const lang of ['en','ar']){
  const prefix=base+'?lang='+lang;
  await page.goto(prefix+'#home');
  for(const route of routes){
   await record(page,width+' '+lang+' '+route,async()=>{
    await page.goto(prefix+'#'+route);await page.locator('#'+route).waitFor({state:'visible'});
    const result=await page.evaluate(()=>({dir:document.documentElement.dir,overflow:document.documentElement.scrollWidth>innerWidth+2,placeholder:!!document.querySelector('.display-settings,.atlas-lab')}));
    assert.equal(result.dir,lang==='ar'?'rtl':'ltr');assert.equal(result.overflow,false);assert.equal(result.placeholder,false);
    report.publicRoutes++;
   });
  }
  if(width===390||width===1440){
   const products=await page.evaluate(()=>window.VERDLEAF_CATALOGUE.map(p=>({id:p.id,forms:p.variants.map(v=>v.form)})));
   for(const p of products){
    await record(page,width+' '+lang+' product '+p.id,async()=>{
     await page.goto(prefix+'#product/'+p.id);await page.locator('.form-thumbs button').first().waitFor({state:'visible'});
     for(let index=0;index<p.forms.length;index++){
      const button=page.locator('.form-thumbs button').nth(index);await button.click();
      assert.equal(await page.locator('.form-thumbs button').nth(index).getAttribute('aria-pressed'),'true');
      const image=page.locator('.product-visual>img');await image.waitFor({state:'attached'});
      const path=await image.getAttribute('src');assert(path&&!path.endsWith('.svg'));assert((await page.request.get(new URL(path,base).href)).ok());
      report.productForms++;
     }
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
    });
   }
  }
 }
 await page.close();
}
const admin=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});
admin.on('pageerror',e=>errors.push('admin runtime '+e.message));
await admin.goto(base+'admin-demo.html#overview');
const modules=await admin.locator('#modules a').evaluateAll(els=>els.map(e=>e.hash));
for(const hash of modules){
 await record(admin,'admin '+hash,async()=>{
  await admin.goto(base+'admin-demo.html'+hash);
  await admin.locator('#workspace .panel, #workspace .metrics').first().waitFor({state:'visible'});
  assert(await admin.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
  report.adminModules++;
 });
}
await record(admin,'admin form photo filters and CSV export',async()=>{
 await admin.goto(base+'admin-demo.html#forms');await admin.locator('#formPhotoFilter').waitFor({state:'visible'});
 const expected=await admin.evaluate(()=>window.VERDLEAF_CATALOGUE.flatMap(p=>p.variants).filter(v=>v.imageKind==='photograph').length);
 await admin.selectOption('#formPhotoFilter','photograph');assert.equal(await admin.locator('#recordCount').innerText(),expected+' records');
 await admin.selectOption('#formPhotoFilter','ingredient');assert.equal(await admin.locator('#recordCount').innerText(),(122-expected)+' records');
 await admin.selectOption('#formPhotoFilter','');assert.equal(await admin.locator('#recordCount').innerText(),'122 records');
 const download=admin.waitForEvent('download');await admin.locator('#exportForms').click();assert.equal((await download).suggestedFilename(),'verdleaf-form-review.csv');
});
await record(admin,'admin form edit and preview',async()=>{
 await admin.goto(base+'admin-demo.html#forms');await admin.locator('[data-edit]').first().click();
 await admin.locator('[name="description_ar"]').fill('نص تجريبي للتحقق من الحفظ');
 await admin.locator('#editForm button[type=submit]').click();
 await admin.locator('#editor').waitFor({state:'hidden'});
 assert(await admin.evaluate(()=>JSON.parse(sessionStorage.getItem('verdleaf-admin-demo-v5')).forms.some(v=>v.description_ar==='نص تجريبي للتحقق من الحفظ')));
 report.adminEdits++;
});
await browser.close();
fs.writeFileSync('acceptance-v26.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));if(errors.length)process.exitCode=1;