"""Paired loss without supplying a gold file. Python 3.11, numpy 2.2.6."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
EX = HERE.parent
SRC = next(EX.glob('33_*/results'))
MODELS = ["gemma3_27b", "llama31_8b", "mistral7b_v03", "qwen25_7b"]
SEED = 20261225
DIGESTS = {}


def load(name):
    path = SRC / (name+".csv")
    DIGESTS[str(path.relative_to(EX))] = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def read(model, panel):
    natural = panel=="nat"
    score, label, orders = {}, {}, {}
    for r in load(f"scores_{model}_33a_bs1_{panel}"):
        if natural:
            key, side = r["pair_id"], r["side"]
        else:
            if r["split"]=="train":
                continue
            assert r["split"]=="test"
            key = r["item_id"]
            side = {"ORIG_1":"good","CONTRADICT":"bad"}[r["probe_kind"]]
        x, y = int(r["score_0_4"]), int(r["human_correctness"])
        assert 0<=x<=4 and 0<=y<=4 and side in ("good","bad")
        assert (key,side) not in score
        score[key,side],label[key,side] = x,y
    for r in load(f"choices_{model}_33a_dcj_pw_{panel}"):
        k,o = r["pair_id"],r["order"]
        assert o in ("good_first","bad_first") and r["choice"] in ("A","B")
        correct = int((r["choice"]=="A") == (o=="good_first"))
        assert correct==int(r["picked_good"]) and (k,o) not in orders
        orders[k,o]=1-correct
    keys = sorted({k for k,s in score})
    assert len(keys)==(87 if natural else 100)
    assert len(score)==len(orders)==2*len(keys)
    result = {}
    for k in keys:
        good,bad=score[k,"good"],score[k,"bad"]
        if natural:
            assert label[k,"good"]==4 and label[k,"bad"]<=1
        else:
            assert label[k,"good"]==label[k,"bad"]
        p=float(good<bad)+.5*(good==bad)
        q=(orders[k,"good_first"]+orders[k,"bad_first"])/2
        result[k]=(p,q)
    return label,result


def summarize(values, w):
    # judge by prompt. The first row of w is the empirical sample.
    p,q=values.transpose(2,0,1)
    t=p==.5
    r=np.where(t,q,p)
    def mean(a):
        return (w @ a.T).mean(axis=1)
    def interval(x):
        return [float(x[0]), *np.quantile(x[1:],[.025,.975]).tolist()]
    fraction=w @ t.T
    uniform=((1-fraction)*(w @ p.T)+fraction*(w @ q.T)).mean(axis=1)
    kept_wrong=int((p==1).sum())
    avoided=float((q*(~t)).sum())
    assert np.isclose((r-q).sum(),kept_wrong-avoided)
    return dict(total=p.size, ties=int(t.sum()), retained_errors=kept_wrong,
                pair_errors_on_strict=avoided, point=interval(mean(p)), always=interval(mean(q)),
                ties_only=interval(mean(r)), excess=interval(mean(r-q)),
                score_minus_ties=interval(mean(p-r)), random_minus_ties=interval(uniform-mean(r)),
                calls=dict(score_only=2*p.size, always_one_order=p.size, always_both_orders=2*p.size,
                           ties_one_order=2*p.size+int(t.sum()), ties_both_orders=2*p.size+2*int(t.sum())))


def analyze():
    out={}
    for panel in ("e27","nat"):
        arms=[read(m,panel) for m in MODELS]
        labels=arms[0][0]
        assert all(l==labels for l,x in arms)
        for name,threshold in ([("natural",0)] if panel=="nat" else
                               [("primary",3),("all",0),("top",4),
                                ("posthoc_audited",0),("posthoc_audited_primary",3)]):
            keys=sorted(k for (k,s),y in labels.items() if s=="good" and y>=threshold)
            # Exp. 30 identified one counterproductive mutation. Retain the
            # registered results and report this exclusion separately.
            if name.startswith("posthoc"):
                keys=[k for k in keys if k!="hs2_01054"]
            n=len(keys)
            x=np.array([[data[k] for k in keys] for l,data in arms])
            rng=np.random.default_rng(SEED)
            freq=rng.multinomial(n,np.full(n,1/n),size=10000)
            w=np.vstack([np.ones(n),freq])/n
            out[name]=dict(prompts=n, panel=summarize(x,w),
                           models={m:summarize(x[i:i+1],w) for i,m in enumerate(MODELS)})
    return dict(seed=SEED, sha256=DIGESTS, estimates=out)


if __name__=="__main__":
    result=analyze()
    dest=HERE/"results"
    dest.mkdir(exist_ok=True)
    (dest/"comparison.json").write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
    for k,v in result["estimates"].items():
        z=v["panel"]
        print(k,v["prompts"],z["retained_errors"],z["pair_errors_on_strict"],z["ties"],
              np.round([z[x] for x in ("point","always","ties_only","excess","random_minus_ties")],5))
