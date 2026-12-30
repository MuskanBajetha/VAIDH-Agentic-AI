const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'),{chromium}=require(path.join(root,'.runtime/browser-test/node_modules/playwright-core'));
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true}),page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[];
 page.on('pageerror',error=>errors.push(error.message));
 try{
  await page.goto(pathToFileURL(path.join(root,'output/evidence-review.html')).href);
  assert.equal(await page.locator('#run option').count(),14);
  await page.locator('#run').selectOption({label:'common/baseline/C12/1'});
  assert.match(await page.locator('#view').innerText(),/Independently checked text match: no/);
  await page.locator('#reviewer').fill('AUTOMATED UI TEST ONLY');
  await page.locator('#claim-0').selectOption('uncertain');
  await page.locator('#note-0').fill('Interface persistence test only; not a semantic review decision.');
  const download=page.waitForEvent('download');await page.locator('#export').click();const item=await download;
  const target=path.join(root,'.runtime/review-interface-test.json');await item.saveAs(target);
  const exported=JSON.parse(fs.readFileSync(target,'utf8'));assert.equal(exported.kind,'manual_semantic_review');assert.equal(exported.reviewer,'AUTOMATED UI TEST ONLY');assert(exported.snapshot_id);
  await page.evaluate(()=>localStorage.clear());await page.reload();
  await page.locator('#run').selectOption({label:'common/baseline/C12/1'});
  assert.equal(await page.locator('#claim-0').inputValue(),'unreviewed');
  assert.equal(await page.locator('#reviewer').inputValue(),'');
  await page.screenshot({path:path.join(root,'docs/evidence/browser/review-workbench-desktop.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  const dimensions=await page.evaluate(()=>({screen:innerWidth,scroll:document.documentElement.scrollWidth}));assert(dimensions.scroll<=dimensions.screen+1);
  assert.equal(errors.length,0,errors.join('\n'));
  const report={observed_at:new Date().toISOString(),passed:true,checks:['All 14 frozen runs selectable','Empty quote marked unverified','Review JSON export works','Test-only local decisions cleared; source page remains unreviewed','390px responsive layout without overflow'],uncaught_errors:errors,model_calls_made:0,review_decisions_written_to_project:0,test_export_location:'.runtime/review-interface-test.json',note:'The temporary export is an automated interface fixture, not a candidate human review or a scored semantic result.'};
  fs.writeFileSync(path.join(root,'docs/evidence/browser/review-workbench-check.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:true,checks:report.checks.length,errors:errors.length}));
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
