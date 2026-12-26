"""Rebuild expected decisions from individual CSV orders without using compare.read."""
from pathlib import Path
import csv
import hashlib
import json
import pytest

DIR = Path(__file__).resolve().parents[1]
EX = DIR.parent
SRC = next(EX.glob('33_*/results'))


def test_digests():
    h = json.loads((DIR/'results/comparison.json').read_text())['sha256']
    assert len(h)==16
    for path,digest in h.items():
        assert hashlib.sha256((EX/path).read_bytes()).hexdigest()==digest


def test_all_orders():
    results = json.loads((DIR/'results/comparison.json').read_text())['estimates']
    for panel,stats in results.items():
        suffix = "nat" if panel=="natural" else "e27"
        expected = {key:[] for key in ["point","always","ties_only","random_minus_ties","excess"]}
        for m,stored in stats["models"].items():
            with (SRC/f"scores_{m}_33a_bs1_{suffix}.csv").open() as f:
                data=list(csv.DictReader(f))
            answers,keep = {},set()
            for r in data:
                if r.get("split","test")!="test":
                    continue
                key=r.get("item_id",r.get("pair_id"))
                if key=="hs2_01054" and "posthoc" in panel:
                    continue
                good=r.get('probe_kind')=='ORIG_1' or r.get('side')=='good'
                answers[key,good]=int(r['score_0_4'])
                if good and int(r['human_correctness'])>=dict(
                        primary=3,top=4,posthoc_audited_primary=3).get(panel,0):
                    keep.add(key)
            assert len(keep)==stats['prompts']
            losses,order,score=[],[],[]
            with (SRC/f"choices_{m}_33a_dcj_pw_{suffix}.csv").open() as f:
                for r in csv.DictReader(f):
                    k=r["pair_id"]
                    if k not in keep:
                        continue
                    x,y=answers[k,True],answers[k,False]
                    cost=1-int(r["picked_good"])
                    p=0 if x>y else 1 if x<y else .5
                    losses.append(cost if x==y else p)
                    order.append(cost)
                    score.append(p)
            n=len(losses)
            assert n==2*len(keep)
            count=score.count(.5)
            assert stored["ties"]*2==count
            assert stored["retained_errors"]*2==score.count(1)
            p,q,r = sum(score)/n,sum(order)/n,sum(losses)/n
            random = p+(q-p)*count/n
            for name,x in zip(expected,(p,q,r,random-r,r-q)):
                assert stored[name][0]==pytest.approx(x)
                expected[name].append(x)
        for name,values in expected.items():
            assert sum(values)/4==pytest.approx(stats["panel"][name][0])
