const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
let source=fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8');
const marker="\n const sidebarToggle=$('#sidebar-toggle')";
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
test('workflow shows stale warnings, owner/date, related records, and committed receipts safely',()=>{
 const context=app();
 context.fixture={workspace:{actor:{may_approve_story_sandbox_actions:false,may_execute_approved_story_actions:false},proposals:{stale:{intent_id:'send_reminder',status:'stale',payload:{message:'<script>bad</script>'},sources:['order:v2']}},approval_records:[],tasks:{task1:{title:'Check schedules',owner:'Ravi',due:'2031-06-12',status:'open'}},calendar:{},ledger:[{action_id:'task1',approval_id:'approval1',status:'committed',time:'2031-06-01T10:00:00Z',sources:['order:v2']}]}};
 vm.runInContext('data=fixture',context);
 const html=vm.runInContext('workflow()',context);
 for(const text of ['Needs attention','stale','Ravi','12 June 2031','Saved after approval','approval1','order:v2','Saved calendar &amp; reminders','Earlier proposals &amp; action history'])assert(html.includes(text),text);
 assert(!html.includes('<script>bad</script>'));assert(html.includes('&lt;script&gt;bad&lt;/script&gt;'));
});
test('sidebar toggle persists and keeps its accessible expanded state synchronized',()=>{
 assert.match(fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8'),/localStorage\.getItem\(sidebarKey\)/);
 assert.match(fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8'),/localStorage\.setItem\(sidebarKey,String\(closed\)\)/);
 assert.match(fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8'),/setAttribute\('aria-expanded',String\(!closed\)\)/);
 assert.match(fs.readFileSync(path.join(__dirname,'../web/index.html'),'utf8'),/aria-controls="sidebar" aria-expanded="true"/);
});
test('evaluation separates retained Google evidence from local runs by engine',()=>{
 const context=app();
 context.fixture={usage:{model_calls:0,tool_calls:0,input_tokens:0,output_tokens:0},story_jobs:[],saved_google_validation:{candidate:'candidate-google-grounded-v33',model:'gemini-3.5-flash-lite',batch:'development-continuation-v33',baseline:{passed:12,completed:18},proposed:{passed:18,completed:18},full_story:{events:16}}};
 context.fixtureRuns=[{name:'local-run',group:'orchestration',outcome:'success',usage:{model:'groq/openai/gpt-oss-120b',model_calls:3,input_tokens:10,output_tokens:5,elapsed_seconds:2}}];
 vm.runInContext('data=fixture;runs=fixtureRuns',context);
 const html=vm.runInContext('evaluation()',context);
 for(const text of ['Retained Google v33 validation evidence','12/18','18/18','Saved full story','Local experiment result files','groq/openai/gpt-oss-120b','not the retained Google v33 benchmark'])assert(html.includes(text),text);
});
