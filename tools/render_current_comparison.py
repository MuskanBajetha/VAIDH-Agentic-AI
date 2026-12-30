"""Render separate historical/current Google counts; no inference or causal trend claim."""
import json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.runtime/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
PROFILES=[('Google 3.1 / v21','candidate-continuous-quotes-v21'),('Google 3.5 / v25','candidate-google35-release-v25'),('Google 3.5 / v33','candidate-google-grounded-v33')]
def main():
 fig,axes=plt.subplots(1,3,figsize=(10.5,4),sharey=True)
 for ax,(label,name) in zip(axes,PROFILES):
  runtime=ROOT/'.runtime'/name;profile=runtime if runtime.exists() else ROOT/name;data=json.loads((profile/'docs/evidence/matched-common-comparison.json').read_text());scores=[data['approaches'][a]['passed'] for a in ('baseline','proposed')];totals=[data['approaches'][a]['completed'] for a in ('baseline','proposed')];bars=ax.bar(['Baseline','Proposed'],scores,color=['#f5d765','#79baa7'],edgecolor='#172020',width=.62);ax.set_title(label,fontsize=11);ax.set_ylim(0,20);ax.set_yticks([0,6,12,18]);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
  for bar,score,total in zip(bars,scores,totals):ax.text(bar.get_x()+bar.get_width()/2,score+.45,f'{score}/{total}',ha='center',fontsize=12,weight='bold')
 axes[0].set_ylabel('Passed common assertion checks');fig.suptitle('Preserved Google comparisons',fontsize=15,weight='bold');fig.text(.5,.03,'Separate code/model profiles; known-case development. Each has 12 cases plus 6 fixed repeats. No causal trend or unseen reliability claim.',ha='center',fontsize=8);fig.subplots_adjust(top=.82,bottom=.19,wspace=.17);out=ROOT/'docs/evidence/figures';out.mkdir(exist_ok=True)
 for suffix in ('png','svg'):fig.savefig(out/('common-comparison-current-v33.'+suffix),dpi=180,bbox_inches='tight')
 print('Saved current comparison PNG/SVG; no inference.')
if __name__=='__main__':main()
