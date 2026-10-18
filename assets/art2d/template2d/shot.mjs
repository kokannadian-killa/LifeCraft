import { chromium } from 'playwright-core';
const [url,out]=process.argv.slice(2);
const b=await chromium.launch({executablePath:process.env.HOME+'/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:1600,height:900}});
p.on('console',m=>console.log('console:',m.text())); p.on('pageerror',e=>console.log('err:',e.message));
await p.goto(url); await p.waitForFunction('window.READY===true',null,{timeout:90000}).catch(e=>console.log('timeout'));
await p.screenshot({path:out}); await b.close();
