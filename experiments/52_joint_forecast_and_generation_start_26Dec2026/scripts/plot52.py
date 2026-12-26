"""Display point estimates and uncertainty without pooling the two sources."""
from pathlib import Path
import json
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parents[1] / "paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/figures"


def series(d, key, scale=1.):
    m = d["metrics"]
    low, high = ((key+"_lower", key+"_upper") if key=="generated_excess" else (key, key))
    return scale*np.asarray([m[low][0], m[high][0], *d["simultaneous95"][key]])


def draw(ax, title, names, values, threshold, units, color, decimals):
    grey, dark = "#556672", "#132F45"
    ll = min([threshold]+[v[2] for v in values])
    hh = max([threshold]+[v[3] for v in values])
    assert hh > ll
    span = hh - ll
    ax.set_xlim(ll - span*.09, hh + span*.09)
    ax.set_ylim(-.41, 1.75)
    ax.xaxis.set_major_locator(MaxNLocator(5))
    ax.set_axisbelow(True)
    ax.grid(True, axis="x", color="#cbd4da", lw=.55)
    ax.spines[:].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=2, colors=grey)
    ax.set_xlabel(units, labelpad=4, color=dark)
    ax.set_title(title, fontsize=10, pad=7, loc="left", color=dark, fontweight="bold")
    ax.axvline(threshold,color="#9a5619",lw=1.1,ls=(0,(3,2)),ymax=.86)
    for i,(name,(a,b,lo,hi)) in enumerate(zip(names,values,strict=True)):
        y = 1-i
        assert lo <= a <= b <= hi
        ax.plot([lo,hi],[y,y],lw=1.4,color=color,marker="|",ms=7,mew=1.3)
        if a == b:
            ax.plot(a,y,"o",ms=5.5,color=color,markeredgecolor="white",markeredgewidth=.65)
            label = f"{a:.{decimals}f}"
        else:
            ax.plot([a,b],[y,y],lw=5,color=color,solid_capstyle="butt")
            label = f"{a:.{decimals}f} to {b:.{decimals}f}"
        ax.text(0,y+.39,name,transform=ax.get_yaxis_transform(),va="center",color=dark,
                bbox=dict(facecolor="white",edgecolor="none",pad=.25))
        ci = f"{label}  [{lo:.{decimals}f}, {hi:.{decimals}f}]".replace("-","−")
        ax.text(1,y+.39,ci,transform=ax.get_yaxis_transform(),ha="right",va="center",
                color=color,bbox=dict(facecolor="white",edgecolor="none",pad=.25))


def figure(new, prev):
    mpl.rcParams.update({"pdf.fonttype":42,"font.size":8,"font.family":"DejaVu Sans"})
    fig, axes = plt.subplots(1,2,figsize=(6.72,1.85))
    fig.subplots_adjust(left=.032, right=.982, top=.814, bottom=.263, wspace=.19)
    draw(axes[0],"Rating forecast gain on HelpSteer2",["vs. constant","vs. length"],
         [series(new,k) for k in ("gain_rps","over_length_rps")],0.,
         "Baseline RPS minus judge RPS", "#056c65",4)
    draw(axes[1],"Extra switches after relabeling",["HelpSteer2","Helpful Base"],
         [series(d,"generated_excess",100.) for d in (new,prev)],10.,
         "Label changes minus repeats (points)", "#204e85",2)
    return fig


if __name__ == "__main__":
    new = json.loads((ROOT/"results/analysis52.json").read_bytes())
    prev = json.loads(next(ROOT.parent.glob("50_*/results/analysis50.json")).read_bytes())
    assert new["metadata"]["model"] == prev["metadata"]["model"]
    fig = figure(new, prev)
    fig.savefig(OUT/"matched_generation.pdf",metadata=dict(CreationDate=None,ModDate=None,Creator=None,Producer=None))
    fig.savefig(ROOT/"results/matched_generation.png",dpi=225)
    plt.close(fig)
