import {chromium} from 'playwright';
const browser=await chromium.launch({headless:true});
for(const width of [390,1440]){
 const page=await browser.newPage({viewport:{width,height:900}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://localhost:8765/?lang=ar#home');
 await page.waitForSelector('.living-content h1');
 const result=await page.evaluate(()=>({dir:document.documentElement.dir,align:getComputedStyle(document.querySelector('.living-content')).textAlign,controls:document.querySelector('.display-settings'),lab:document.querySelector('.atlas-lab'),overflow:document.documentElement.scrollWidth>innerWidth+2}));
 if(result.dir!=='rtl'||result.align!=='right'||result.controls||result.lab||result.overflow)throw Error(JSON.stringify(result));
 await page.goto('http://localhost:8765/?lang=ar#product/4');
 await page.waitForSelector('.form-thumbs button');
 for(const button of await page.locator('.form-thumbs button').all()){await button.click();await page.waitForTimeout(100);const image=await page.locator('.product-visual>img').getAttribute('src');if(!image||image.endsWith('.svg'))throw Error('Illustration or missing photo '+image)}
 if(errors.length)throw Error(errors.join('; '));await page.close();
 console.log('Arabic RTL and product form navigation passed at '+width);
}
await browser.close();