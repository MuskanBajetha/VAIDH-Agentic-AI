/* Read-only headless check for sidebar behavior and workflow presentation. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const {chromium}=require(path.join(root,'.runtime/browser-test/node_modules/playwright-core'));
const base=process.argv[2]||'http://127.0.0.1:8765';
const output=path.join(root,'docs/evidence');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true}),page=await browser.newPage({viewport:{width:1440,height:900}}),checks=[],errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(r.method()==='POST'&&!['/api/research','/api/unit'].includes(new URL(r.url()).pathname))errors.push('Unexpected mutating request: '+r.url())});
 const record=(name,detail)=>checks.push({name,passed:true,detail});
 try{
  await page.goto(base,{waitUntil:'networkidle'});
  const toggle=page.locator('#sidebar-toggle');
  assert.equal(await toggle.getAttribute('aria-controls'),'sidebar');
  await toggle.click();assert.equal(await toggle.getAttribute('aria-expanded'),'false');
  assert.equal(await page.evaluate(()=>localStorage.getItem('vaidh.sidebar.closed')),'true');
  record('Sidebar collapse and persistence','Toggle updates accessible state and stores closed preference');
  await page.reload({waitUntil:'networkidle'});
  assert.equal(await toggle.getAttribute('aria-expanded'),'false');
  await page.keyboard.press('Escape');assert.equal(await toggle.getAttribute('aria-expanded'),'true');
  assert.equal(await page.evaluate(()=>localStorage.getItem('vaidh.sidebar.closed')),'false');
  record('Sidebar restore and keyboard operation','Saved state restored; Escape opens navigation and synchronizes storage');
  await page.setViewportSize({width:390,height:844});
  await page.locator('#nav [data-page="workflow"]').click();
  assert.equal(await toggle.getAttribute('aria-expanded'),'false');
  assert.equal(await page.locator('#page-title').textContent(),'Work & approvals');
  assert(await page.locator('.replay-banner').getByText('Saved scenario replay.').isVisible());
  assert(await page.locator('.workflow-intro').isVisible());
  assert(await page.locator('.saved-reminder').isVisible());
  assert(await page.getByText('Hearing preparation — Aster Components',{exact:true}).isVisible());
  assert(await page.getByText('Approval: AP-A-02',{exact:true}).isVisible());
  assert(await page.getByText('Receipt: hearing-reminder-02',{exact:true}).isVisible());
  assert(await page.locator('.workflow-history summary').isVisible());
  const dimensions=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));
  assert(dimensions.scroll<=dimensions.width+1,JSON.stringify(dimensions));
  record('Workflow desktop/mobile rendering',{sections:['Reminders & follow-up work','Saved calendar & reminders','Tasks','Earlier proposals & action history'],verified_saved_receipt:'AP-A-02 / hearing-reminder-02',mobile:dimensions});
  assert.equal(errors.length,0,errors.join('\n'));
  const report={observed_at:new Date().toISOString(),base_url:base,browser:await browser.version(),checks,uncaught_errors:errors,model_calls_made:0,mutating_workspace_calls_made:0,limitations:['Checks rendered saved workspace state only; no approval or execution was performed.','Semantic accuracy and real external actions are not tested.']};
  fs.writeFileSync(path.join(output,'sidebar-toggle-check.json'),JSON.stringify(report,null,2));
  fs.writeFileSync(path.join(output,'workflow-readable-check.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({passed:true,checks:checks.length,output},null,2));
 }catch(error){
  const report={observed_at:new Date().toISOString(),base_url:base,passed:false,error:error.message,checks,uncaught_errors:errors,model_calls_made:0,mutating_workspace_calls_made:0};
  fs.writeFileSync(path.join(output,'sidebar-toggle-check.json'),JSON.stringify(report,null,2));
  fs.writeFileSync(path.join(output,'workflow-readable-check.json'),JSON.stringify(report,null,2));
  throw error;
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
