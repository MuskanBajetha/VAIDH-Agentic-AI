const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
let source=fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8');
const marker="\ndocument.querySelectorAll('#nav button')";
assert(source.lastIndexOf(marker)>0,'App initialization boundary must be explicit');
source=source.slice(0,source.lastIndexOf(marker));
function app(){const context=vm.createContext({document:{querySelector(){return null}},console});vm.runInContext(source,context);return context;}
function details(result){const context=app();context.input=result;return vm.runInContext('answerDetails(input)',context);}
test('renders unknown findings and unresolved questions',()=>{
 const html=details({facts:{confirmed_hearing:null,required_documents:['signed contract']},clarification_questions:['Was the order received?']});
 assert.match(html,/Unknown \/ not established/);assert.match(html,/Was the order received\?/);assert.match(html,/signed contract/);
});
test('escapes untrusted output in every evidence section',()=>{
 const attack='<img src=x onerror=alert(1)>';
 const html=details({facts:{[attack]:attack},claims:[{claim:attack,quote:attack,source_id:attack,support:attack}],plan:[{task_id:attack,objective:attack,tool:attack,depends_on:[attack]}],evidence_ids:[attack],clarification_questions:[attack],next_steps:[attack]});
 assert(!html.includes('<img'));assert(html.includes('&lt;img'));assert(!html.includes('undefined'));
});
test('quotation matching remains separate from claim support',()=>{
 const html=details({claims:[{claim:'Unproven conclusion',exact_source_match:true,support:'unsupported',quote:'Source text',source_id:'doc-new',source_version:'v3',start:4,end:15}]});
 assert.match(html,/Quotation matched/);assert.match(html,/Agent assessment: unsupported/);assert.match(html,/separate evidence review/);assert.match(html,/doc-new/);assert.match(html,/v3/);
});
test('handles missing and malformed optional collections',()=>{
 assert.doesNotThrow(()=>details({plan:{},claims:null,next_steps:'unexpected',facts:[]}));
 assert.match(details({}),/0 tasks/);
});
test('every main page renders an empty permitted workspace',()=>{
 const context=app();
 context.fixture={configured:false,key_name:'GROQ_API_KEY',provider:'groq',model:'test-model',units:[],people:[],story_jobs:[],usage:{model_calls:0,tool_calls:0},trace:[],workspace:{actor:{matter:'A',name:'Example actor',role:'Lawyer',allowed_visibility:['matter_shared']},documents:[],sessions:[],tasks:{},calendar:{},proposals:{},approval_records:[],ledger:[],memory:{},memory_records:[],artifact_records:[],lessons:[]}};
 vm.runInContext('data=fixture',context);
 for(const name of ['overview','assistant','documents','research','memory','workflow','evaluation']){
  const html=vm.runInContext(name+'()',context);assert.equal(typeof html,'string',name);assert(!html.includes('undefined'),name);
 }
});
