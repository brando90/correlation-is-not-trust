"""Build the two transition matrices from the numerical audit."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

here=Path(__file__).resolve().parents[1]
records=json.loads((here/'results/stability.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'font.size':9})
fig,axes=plt.subplots(1,2,figsize=(6.55,2.42))
for ax,(tag,d) in zip(axes,records.items()):
    r=d['reversal']
    both,lost,gained=[r[k]['total'] for k in ('joint','lost','gained')]
    counts=[[both,lost],[gained,d['n']-both-lost-gained]]
    ax.imshow([[0,1],[1,0]],cmap=ListedColormap(['#e1eef1','#ffdbad']),aspect='auto')
    ax.set_xticks([0,1],['Answer','Abstain'])
    ax.set_yticks([0,1],['Answer','Abstain'])
    ax.set_xticks([.5],minor=True)
    ax.set_yticks([.5],minor=True)
    ax.tick_params(axis='both',which='both',length=0,pad=4)
    ax.grid(True,which='minor',color='white',lw=2.0)
    ax.set_xlabel('After reversal')
    ax.set_title(('DICES-350' if tag=='DICES' else tag)+'   ·   '+str(lost+gained)+' switches',fontsize=10,pad=8)
    for i,row in enumerate(counts):
        for j,c in enumerate(row):
            ax.text(j,i,str(c),horizontalalignment='center',verticalalignment='center',
                    fontsize=15,weight='bold',color='#793700' if i!=j else '#123e4a')
    for spine in ax.spines.values():
        spine.set_visible(False)
axes[0].set_ylabel('Before reversal')
fig.subplots_adjust(left=.13,right=.99,wspace=.42,bottom=.23,top=.80)
dest=here.parents[1]/'paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/figures/answer_transitions.pdf'
fig.savefig(dest,metadata={'CreationDate':None,'Creator':None,'Producer':None})
