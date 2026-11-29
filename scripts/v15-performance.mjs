import {chromium} from 'playwright';import {spawn,execFileSync} from 'node:child_process';import fs from 'node:fs';import assert from 'node:assert/strict';
fs.mkdirSync('performance-evidence',{recursive:true});
const server=spawn('python',['-m','http.server','8080','--directory',process.env.SITE_ROOT||'preview'],{stdio:'ignore'});
try{
 for(let i=0;i<30;i++){try{if((await fetch('http://localhost:8080')).ok)break}catch{}await new Promise(r=>setTimeout(r,250))}
 const summary=[];
 for(const [name,path] of [['homepage',''],['catalogue','products/'],['chamomile','products/chamomile/']]){
  for(const device of ['mobile','desktop']){
   const output='performance-evidence/'+name+'-'+device+'.json';
   const args=['lighthouse','http://localhost:8080/'+path,'--output=json','--output-path='+output,'--only-categories=performance,accessibility,best-practices,seo','--chrome-flags=--headless --no-sandbox','--quiet'];
   if(device==='desktop')args.push('--preset=desktop');
   execFileSync('npx',args,{stdio:'inherit',env:{...process.env,CHROME_PATH:chromium.executablePath()}});
   const report=JSON.parse(fs.readFileSync(output,'utf8'));assert(!report.runtimeError,report.runtimeError?.message);
   const metrics={page:name,device,performance:Math.round(report.categories.performance.score*100),accessibility:Math.round(report.categories.accessibility.score*100),bestPractices:Math.round(report.categories['best-practices'].score*100),seo:Math.round(report.categories.seo.score*100),LCPms:Math.round(report.audits['largest-contentful-paint'].numericValue),CLS:report.audits['cumulative-layout-shift'].numericValue,TBTms:Math.round(report.audits['total-blocking-time'].numericValue)};
   summary.push(metrics);console.log('LAB',JSON.stringify(metrics));
  }
 }
 fs.writeFileSync('performance-evidence/summary.json',JSON.stringify(summary,null,2));
}finally{server.kill()}
