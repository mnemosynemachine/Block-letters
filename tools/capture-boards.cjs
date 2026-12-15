// Usage: node capture.cjs <outdir> [themes comma] [base]
const {chromium}=require('playwright');
const out=process.argv[2]; const themes=(process.argv[3]||'classic,walnut,dark,minimal,marble,black-marble,ocean,terracotta,glass,bamboo').split(',');
const base=process.argv[4]||'http://127.0.0.1:8766/';
const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
const views=(process.env.VIEWS||'desktop,ipad,phone,ipadfocus,phonefocus').split(',');
const VP={desktop:[1440,900],ipad:[1024,1366],phone:[390,844],ipadfocus:[1024,1366],phonefocus:[390,844],ipadland:[1366,1024]};
const setup=`(()=>{clearTimeout(botTimer);const s=state;s.board=Array(225).fill('');
const put=(r,c,w,d)=>{for(let i=0;i<w.length;i++){const k=(r+(d?i:0))*15+c+(d?0:i);s.board[k]=w[i]}};
put(7,4,'QUARTZ',0);put(6,6,'MARBLE',1);put(7,9,'ZEST',1);put(6,4,'AQUA',1);put(10,6,'LiNT',0);put(3,12,'JADE',1);put(6,12,'E',0);
s.last=[10*15+7,10*15+8];
s.rack=['T','I','L','E','?','S','K'];s.turn=0;s.review=null;s.over=false;s.players[0][1]=212;s.players[1][1]=187;
pending={};assigned={};selected=-1;pending[11*15+7]=0;pending[11*15+8]=1;render();})()`;
(async()=>{
 const browser=await chromium.launch();
 for(const v of views){
  const [w,h]=VP[v];
  const page=await browser.newPage({viewport:{width:w,height:h},deviceScaleFactor:Number(process.env.DPR||1),colorScheme:process.env.SCHEME||'dark'});
  await page.goto(base);
  await page.locator('#guestSolo').click();
  await page.locator('#difficulty').selectOption('easy');
  await page.locator('#format').selectOption('casual');
  await page.locator('#soloStart').click();
  await page.locator('#board button').first().waitFor({timeout:30000});
  await page.waitForTimeout(300);
  if(process.env.INJECT){for(const f of process.env.INJECT.split(',')){if(f.endsWith('.css'))await page.addStyleTag({path:f});else await page.addScriptTag({path:f})}}
  page.on('console',m=>{if(m.type()!=='log'||process.env.LOG)console.log('console',m.type(),m.text().slice(0,400))});
  await page.evaluate(setup);
  if(v.endsWith('focus'))await page.locator('#focusToggle').click();
  for(const t of themes){
   await page.evaluate(t=>{el('boardTheme').value=t;previewBoardTheme(t);el('boardTheme').dispatchEvent(new Event('change'))},t);
   await page.evaluate(setup);
   await page.waitForTimeout(250);
   {await page.evaluate(async()=>{if(typeof MaterialPaint!=='undefined')await MaterialPaint.paint()});await page.waitForFunction(t=>typeof MaterialPaint==='undefined'||document.documentElement.dataset.materials===t,t,{timeout:60000});await page.waitForTimeout(150);}
   await page.screenshot({path:`${out}/${v}-${t}.png`});
   if(v==='desktop'){
     const board=page.locator('#board');
     await board.screenshot({path:`${out}/board-${t}.png`});
   }
  }
  await page.close();
 }
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
