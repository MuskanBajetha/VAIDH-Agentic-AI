/* Headless application QA. Blocks model/replay/approval/effect requests. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const {chromium}=require(path.join(root,'.runtime/browser-test/node_modules/playwright-core'));
const base=process.argv[2]||'http://127.0.0.1:8765';
const output=path.join(root,process.argv[3]||(base.endsWith(':8768')?'docs/evidence/browser/current-nvidia':base.endsWith(':8767')?'docs/evidence/browser/candidate':'docs/evidence/browser'));fs.mkdirSync(output,{recursive:true});
const names={overview:'Matter overview',assistant:'Legal assistant',documents:'Documents & evidence',research:'Research library',memory:'Memory & activity',workflow:'Work & approvals',evaluation:'Experiments'};
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[],requests=[],checks=[];
 page.on('pageerror',error=>errors.push(error.message));
 await page.route('**/api/**',route=>{
  const req=route.request(),url=new URL(req.url());requests.push({path:url.pathname,method:req.method()});
  if(req.method()==='POST'&&!['/api/research','/api/unit'].includes(url.pathname)){errors.push('Unexpected request blocked: '+url.pathname);return route.abort()}
  return route.continue();
 });
 const record=(name,detail)=>checks.push({name,passed:true,detail});
 try{
  await page.goto(base,{waitUntil:'networkidle'});await page.locator('#view .hero').waitFor();
  assert.equal(await page.locator('#error').isVisible(),false);record('Initial load','Actual local UI rendered');
  const engine=await(await page.request.get(base+'/api/bootstrap')).json();if(process.argv[4])assert.equal(engine.model,process.argv[4]);record('Selected engine identity',{provider:engine.provider,model:engine.model,configured:engine.configured});
  if(process.argv[5]==='saved-replay'){assert(await page.locator('.replay-banner').isVisible());record('Saved replay labelled','Actual saved results clearly distinguished from fresh inference');}
   for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
    await page.setViewportSize(viewport);
    for(const [name,title] of Object.entries(names)){
     const sidebarToggle=page.locator('#sidebar-toggle');
     if(viewport.width<=720&&await sidebarToggle.getAttribute('aria-expanded')==='false')await sidebarToggle.click();
     await page.locator(`#nav [data-page="${name}"]`).click();
     await page.waitForFunction(expected=>document.getElementById('page-title').textContent===expected,title);
     assert.equal(await page.locator('#error').isVisible(),false,name);
     if(name==='evaluation'){
      await page.getByText('Retained Google v33 validation evidence',{exact:true}).waitFor();
      assert(await page.getByText('12/18',{exact:true}).isVisible());
      assert(await page.getByText('18/18',{exact:true}).isVisible());
      assert(await page.locator('.data-table thead').getByText('Engine',{exact:true}).isVisible());
     }
    const dimensions=await page.evaluate(()=>({screen:innerWidth,scroll:document.documentElement.scrollWidth}));
    assert(dimensions.scroll<=dimensions.screen+1,`${name} overflows at ${viewport.width}px: ${JSON.stringify(dimensions)}`);
    record(`Navigation ${name} at ${viewport.width}px`,dimensions);
   }
    if(viewport.width<=720&&await page.locator('#sidebar-toggle').getAttribute('aria-expanded')==='false')await page.locator('#sidebar-toggle').click();await page.locator('#nav [data-page="assistant"]').click();
   await page.screenshot({path:path.join(output,`assistant-${viewport.width}.png`),fullPage:true});
   }
   await page.setViewportSize({width:1440,height:1000});if(await page.locator('#sidebar-toggle').getAttribute('aria-expanded')==='false')await page.locator('#sidebar-toggle').click();await page.locator('#nav [data-page="research"]').click();
  for(const profile of ['plain','metadata']){
   await page.locator('#research-query').fill('Whether a disputed no-dues certificate prevents a further payment claim.');await page.locator('#research-profile').selectOption(profile);
   const response=page.waitForResponse(r=>r.url().endsWith('/api/research')&&r.request().method()==='POST');
   await page.locator('#search').click();const result=await (await response).json();
   assert.equal(result.method,'cosine_bge_m3');assert(result.results.length>0);
   await page.locator('#search-results .result-card').first().waitFor();record('Supplied-vector research '+profile,{method:result.method,results:result.results.length});
  }
  await page.locator('[data-unit-doc]').first().click();await page.locator('#modal').waitFor({state:'visible'});
  const response=page.waitForResponse(r=>r.url().endsWith('/api/unit'));await page.locator('#load-unit').click();const unit=await (await response).json();assert(unit.unit_id);record('Independent NLP resource loaded',{unit_id:unit.unit_id});
  await page.keyboard.press('Escape');await page.locator('#modal').waitFor({state:'hidden'});record('Keyboard modal close','Escape closes resource inspector');
  await page.screenshot({path:path.join(output,'research-desktop.png'),fullPage:true});
  await page.locator('#nav [data-page="overview"]').click();await page.screenshot({path:path.join(output,'overview-desktop.png'),fullPage:true});
  assert.equal(errors.length,0,errors.join('\n'));
  const report={observed_at:new Date().toISOString(),base_url:base,browser:await browser.version(),checks,uncaught_errors:errors,api_requests:requests,model_calls_made:0,mutating_workspace_calls_made:0,limitations:['Headless UI checks do not establish live LLM success.','Screenshots show actual interactive state; no synthetic output injected.','Active actor was not changed; backend tests cover role isolation.']};
  fs.writeFileSync(path.join(output,'browser-check.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:true,checks:checks.length,browser:report.browser,errors:errors.length,output},null,2));
 }catch(error){
  fs.writeFileSync(path.join(output,'browser-check.json'),JSON.stringify({observed_at:new Date().toISOString(),passed:false,error:error.message,checks,uncaught_errors:errors,api_requests:requests},null,2));
  await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}).catch(()=>{});throw error;
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
