"""Render the identified range separately from uncertainty at its endpoints."""
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parents[1] / 'paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/figures'


def figure(path):
    data = json.loads((ROOT/'results/summary51.json').read_bytes())['primary']
    metrics = data['metrics']
    best, worst = np.asarray(data['possible_difference'])*100
    lo, hi = np.asarray(data['outer95'])*100
    assert lo < best < 0 < worst < hi
    mpl.rcParams.update({"pdf.fonttype": 42, "font.size": 8, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(3.35, 1.64))
    fig.subplots_adjust(left=.038, right=.976, bottom=.275, top=.98)
    navy, green, grey = '#1A3554', '#066A68', '#48586A'
    ax.set_axisbelow(True)
    ax.grid(True, axis='x', lw=.45, color='#c0c8cd')
    ax.spines[:].set_visible(False)
    ax.set_xticks([-12,-8,-4,0,4])
    ax.set_yticks([])
    ax.tick_params(axis='x',length=0,pad=2,colors=grey)
    ax.set(xlim=(-14.5,5.8),ylim=(-.52,1.52))
    ax.axvline(0,color=grey,lw=1.05)
    ax.text(-14.35,1.27,'Published ratings',va='center',color=navy,weight='bold')
    pt, low, high = np.array(metrics['published_minus_majority'])*100
    ax.errorbar(pt,1.27,xerr=[[pt-low],[high-pt]],color=navy,fmt='o',ms=3.2,capsize=3,capthick=1)
    ax.text(pt+1.,1.27,f'{pt:.2f}'.replace('-', '−'),va='center',color=navy)
    ax.text(-14.35,.65,'After removing each voter',va='center',color=green,weight='bold')
    ax.plot([best,worst],[.19,.19],lw=4.5,color=green,solid_capstyle='butt')
    for x,k in [(best,'best'),(worst,'worst')]:
        _,ll,hh=np.array(metrics[k+'_minus_majority'])*100
        ax.errorbar(x,.19,xerr=[[x-ll],[hh-x]],color=navy,fmt='o',ms=3.1,lw=1.0,
                    markerfacecolor='white',capsize=3.2,capthick=1)
        ax.text(x,-.21,f'{x:+.2f}'.replace('-', '−'),va='center',ha='center',color=green)
    ax.set_xlabel('Rating error minus majority error (points)',labelpad=3,color=navy)
    fig.savefig(path, metadata={'CreationDate':None,'ModDate':None,'Creator':None,'Producer':None})
    plt.close(fig)


if __name__ == '__main__':
    figure(OUT/'voter_removal.pdf')
