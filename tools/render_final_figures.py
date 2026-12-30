"""Render measured development comparisons; no inference or score changes."""
import hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.runtime/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/evidence/figures'
def main():
 OUT.mkdir(parents=True,exist_ok=True);fig,axes=plt.subplots(1,2,figsize=(9,4.7),sharey=True);inputs=[]
 for ax,(name,title) in zip(axes,[('candidate-continuous-quotes-v21','Google3.1 / v21'),('candidate-google35-release-v25','Google3.5 / v25')]):
  path=ROOT/'.runtime'/name/'docs/evidence/matched-common-comparison.json';r=json.loads(path.read_text(encoding='utf-8'));a=r['approaches'];assert all(a[k]['completed']==18 for k in ('baseline','proposed'))
  vals=[a[k]['passed'] for k in ('baseline','proposed')];bars=ax.bar(['Baseline','Proposed'],vals,color=['#98aaa5','#197764'],width=.55,zorder=3)
  for bar,v in zip(bars,vals):ax.text(bar.get_x()+bar.get_width()/2,v+.35,str(v)+' / 18',ha='center',fontweight='bold',fontsize=11)
  ax.set_title(title,pad=15,fontweight='bold');ax.set_ylim(0,20);ax.set_yticks([0,6,12,18]);ax.grid(axis='y',color='#e0e8e4',zorder=0);ax.spines[['top','right']].set_visible(False)
  inputs.append({'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'approaches':a})
 axes[0].set_ylabel('Passed common trials');fig.suptitle('Matched common-case results',fontsize=16,fontweight='bold');fig.text(.5,.025,'Separate revisions/models. Known-case development evaluation, not an unseen test. N=18 per approach.',ha='center',fontsize=8,color='#445b51');fig.tight_layout(rect=[0,.06,1,.93])
 for suffix in ('png','svg'):fig.savefig(OUT/('common-comparison.'+suffix),dpi=180,bbox_inches='tight')
 plt.close(fig)
 path=ROOT/'.runtime/candidate-google35-release-v25/results/experience-transfer/google35-retention-v25/summary.json';r=json.loads(path.read_text(encoding='utf-8'));assert r['status']=='complete';rows=r['records'];fig,ax=plt.subplots(figsize=(7.3,4.6));vals=[x['usage']['model_calls'] for x in rows];bars=ax.bar(['Without retained lesson','With retained lesson'],vals,color=['#b45f48','#197764'],width=.5,zorder=3)
 for bar,row in zip(bars,rows):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+.1,str(row['usage']['model_calls'])+' calls\n'+('Correct + cited' if row['answer_correct'] and row['source_cited'] else 'Incorrect / uncited'),ha='center',fontsize=10)
 ax.set_ylim(0,5.6);ax.set_yticks(range(6));ax.set_ylabel('Model calls');ax.set_title('One matched procedural-memory transfer pair',fontweight='bold',pad=17);ax.grid(axis='y',color='#e0e8e4',zorder=0);ax.spines[['top','right']].set_visible(False);fig.text(.5,.025,'Google3.5 transfer; genuine earlier Groq acquisition reused. One pair, not a general learning guarantee.',ha='center',fontsize=8,color='#445b51');fig.tight_layout(rect=[0,.07,1,1])
 for suffix in ('png','svg'):fig.savefig(OUT/('lesson-transfer.'+suffix),dpi=180,bbox_inches='tight')
 plt.close(fig);inputs.append({'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'records':rows});(OUT/'figure-data.json').write_text(json.dumps({'inputs':inputs,'model_calls_made':0,'scores_changed':False},indent=2)+'\n',encoding='utf-8');print(json.dumps({'output':str(OUT),'figures':2,'model_calls':0}))
if __name__=='__main__':main()
