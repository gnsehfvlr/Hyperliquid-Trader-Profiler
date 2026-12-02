// Real service screenshots only. No route interception or synthetic data.
import {chromium} from '../frontend/node_modules/playwright-core/index.mjs';
import fs from 'node:fs/promises';
const base=process.env.PREVIEW_URL||'http://127.0.0.1:3000';
const wallet=process.env.SCREENSHOT_WALLET||'0xf5d81a135f756ca16544e53c20fc20643ec3ad53';
const browser=await chromium.launch();
const page=await browser.newPage({viewport:{width:1600,height:1100},deviceScaleFactor:1.5});
const failures=[];page.on('pageerror',e=>failures.push(e.message));page.on('response',r=>{if(r.status()>=400&&r.url().startsWith(base))failures.push(`${r.status()} ${r.url()}`);});
await fs.mkdir('docs/screenshots',{recursive:true});
await page.goto(base);await page.evaluate(()=>document.fonts.ready);await page.screenshot({path:'docs/screenshots/landing.png',fullPage:true});
await page.getByLabel('START WITH A WALLET').fill(wallet);await page.getByRole('button',{name:'Analyze wallet'}).click();await page.getByRole('heading',{name:'The wallet. The whole picture.'}).waitFor({timeout:200000});await page.locator('.chart svg').first().waitFor();await page.waitForTimeout(500);
for(const [tab,file] of [['Overview','overview'],['Performance','performance'],['Risk Analysis','risk'],['Behavior Analysis','behavior'],['Trade History','trades'],['AI Insights','insights'],['Reports','reports']]){
 await page.getByRole('navigation',{name:'Dashboard'}).getByRole('button',{name:tab,exact:true}).click();await page.waitForTimeout(600);await page.screenshot({path:`docs/screenshots/${file}.png`,fullPage:true});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))failures.push(`Overflow: ${tab}`);
}
await page.setViewportSize({width:390,height:844});await page.getByLabel('Toggle navigation').click();await page.getByRole('navigation',{name:'Dashboard'}).getByRole('button',{name:'Overview',exact:true}).click();await page.waitForTimeout(500);await page.screenshot({path:'docs/screenshots/mobile.png',fullPage:true});if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))failures.push('Mobile overflow');
// Exercise real downloads and inspect signatures.
await page.getByLabel('Toggle navigation').click();await page.getByRole('navigation',{name:'Dashboard'}).getByRole('button',{name:'Reports',exact:true}).click();
for(const [name,format] of [['HTML research report','html'],['PDF research report','pdf'],['Full analysis JSON','json'],['Position lifecycle CSV','csv']]){
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:new RegExp(name)}).click()]);await download.saveAs(`artifacts/live-report.${format}`);
}
const pdf=await fs.readFile('artifacts/live-report.pdf');if(pdf.subarray(0,4).toString()!=='%PDF')failures.push('Invalid PDF');
const report=JSON.parse(await fs.readFile('artifacts/live-report.json','utf8'));if(report.wallet!==wallet)failures.push('Export wallet mismatch');
await fs.writeFile('docs/ui-validation.json',JSON.stringify({wallet,baseURL:base,capturedAt:new Date().toISOString(),source:'Actual Next.js + FastAPI service, cached Mainnet snapshot, no mocked routes',screenshots:9,downloads:4,consoleAndHttpErrors:failures},null,2)+'\n');
await browser.close();if(failures.length)throw new Error(failures.join('\n'));console.log('9 real screenshots, 4 live downloads, no page errors or overflow.');
