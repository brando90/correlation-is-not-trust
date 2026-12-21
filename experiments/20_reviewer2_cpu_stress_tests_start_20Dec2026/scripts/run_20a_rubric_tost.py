#!/usr/bin/env python3
"""Exp 20A: Same weights, different rubric (Exp 14 TOST on human RPS + weakening decision loss).
Reads private items.jsonl IN PLACE on skampere1 (never written out). Reuses Exp 18 exact loader.
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EXP))
OUT = os.path.join(EXP, "results")
os.makedirs(OUT, exist_ok=True)

SEED = 20261220
B = int(os.environ.get("EXP20_B", "2000"))
NPROC = int(os.environ.get("EXP20_NPROC", "16"))
MARGIN = 0.02

sys.path.insert(0, os.path.join(ROOT, "experiments", "18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026", "scripts"))
import selection_uncertainty as su

PAIRS = [
    ("gpt-6-astra", "e14_astra_codex_h1single", "e14_astra_codex_entailmed3"),
    ("claude-opus-5-5", "e14_opus55_claude_h1single", "e14_opus55_claude_entailmed3"),
    ("Qwen3.6-27B", "e14_qwen36_27b_h1single", "e14_qwen36_27b_entailmed3"),
]

G = {}
def init_worker(st):
    G.update(st)

def one_human_draw(b):
    rng = np.random.default_rng(SEED + b)
    tr_t = G["tr_tasks"]; ho_t = G["ho_tasks"]
    mtr = {t: int(c) for t, c in zip(tr_t, np.bincount(rng.integers(0, len(tr_t), len(tr_t)), minlength=len(tr_t)))}
    mho = {t: int(c) for t, c in zip(ho_t, np.bincount(rng.integers(0, len(ho_t), len(ho_t)), minlength=len(ho_t)))}
    out = {}
    for _, c_h1, c_ent in PAIRS:
        s_h1 = su.stats_for(G["human"][c_h1], mtr, mho)
        s_ent = su.stats_for(G["human"][c_ent], mtr, mho)
        out[c_h1] = s_h1
        out[c_ent] = s_ent
    return out

def ci_block(arr):
    a = np.asarray(arr, float)
    a = a[np.isfinite(a)]
    return dict(
        mean=float(a.mean()),
        sd=float(a.std(ddof=1)),
        ci90=[float(np.percentile(a, 5.0)), float(np.percentile(a, 95.0))],
        ci95=[float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
        n_valid=int(len(a)),
    )

def main():
    t0 = time.time()
    items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = su.setup()
    st = dict(human=human, tr_tasks=tr_tasks, ho_tasks=ho_tasks)
    init_worker(st)

    # Full-sample human stats
    full_mtr = {t: 1 for t in tr_tasks}
    full_mho = {t: 1 for t in ho_tasks}
    full_h = {}
    for _, c_h1, c_ent in PAIRS:
        full_h[c_h1] = su.stats_for(human[c_h1], full_mtr, full_mho)
        full_h[c_ent] = su.stats_for(human[c_ent], full_mtr, full_mho)

    with Pool(NPROC, initializer=init_worker, initargs=(st,)) as pool:
        draws = pool.map(one_human_draw, range(B))

    # Decision losses from POOLED_ALL17
    P = dec["POOLED_ALL17"]
    pnames = P["names"]
    n_tasks = len(P["tasks"])
    rng_dec = np.random.default_rng(SEED + 99999)
    W_dec = np.array([np.bincount(rng_dec.integers(0, n_tasks, n_tasks), minlength=n_tasks) for _ in range(B)], float)

    results = {}
    all_tost_pass = True
    all_dec_pass = True
    for label, c_h1, c_ent in PAIRS:
        i_h1 = pnames.index(c_h1)
        i_ent = pnames.index(c_ent)
        # Human paired diffs: ENTAIL_MED3 - H1_SINGLE (proper scores first!)
        h_res = {}
        for m in ("rps", "ce", "tvd", "spearman"):
            full_diff = float(full_h[c_ent][m] - full_h[c_h1][m])
            boot_diff = [d[c_ent][m] - d[c_h1][m] for d in draws]
            blk = ci_block(boot_diff)
            blk["full_h1"] = float(full_h[c_h1][m])
            blk["full_entail"] = float(full_h[c_ent][m])
            blk["full_diff_entail_minus_h1"] = full_diff
            h_res[m] = blk
        tost_rps = (h_res["rps"]["ci90"][0] > -MARGIN) and (h_res["rps"]["ci90"][1] < MARGIN)
        # Share of resamples where human RPS picks the violating rubric (H1_SINGLE < ENTAIL_MED3)
        p_pick_h1_rps = float(np.mean([d[c_h1]["rps"] < d[c_ent]["rps"] for d in draws]))
        p_pick_h1_ce = float(np.mean([d[c_h1]["ce"] < d[c_ent]["ce"] for d in draws]))
        p_pick_h1_sp = float(np.mean([d[c_h1]["spearman"] > d[c_ent]["spearman"] for d in draws]))

        # Decision losses: H1_SINGLE - ENTAIL_MED3 (positive => ENTAIL_MED3 reduces loss)
        d_res = {}
        for dkey in ("D1_weak_xfer", "D1_overc_xfer", "D3_weak"):
            X = P["L"][dkey]
            ok = ~np.isnan(X[i_h1]) & ~np.isnan(X[i_ent])
            full_l_h1 = float(X[i_h1, ok].mean())
            full_l_ent = float(X[i_ent, ok].mean())
            full_dl = full_l_h1 - full_l_ent
            b_dl = []
            for w in W_dec:
                ww = w[ok]
                if ww.sum() <= 0:
                    continue
                lh1 = float((X[i_h1, ok] * ww).sum() / ww.sum())
                lent = float((X[i_ent, ok] * ww).sum() / ww.sum())
                b_dl.append(lh1 - lent)
            blk = ci_block(b_dl)
            blk["full_h1"] = full_l_h1
            blk["full_entail"] = full_l_ent
            blk["full_diff_h1_minus_entail"] = full_dl
            blk["n_tasks"] = int(ok.sum())
            d_res[dkey] = blk

        dec_sig = d_res["D1_weak_xfer"]["ci95"][0] > 0
        all_tost_pass = all_tost_pass and tost_rps
        all_dec_pass = all_dec_pass and dec_sig
        results[label] = dict(
            h1_config=c_h1,
            entail_config=c_ent,
            human=h_res,
            tost_rps_within_002=tost_rps,
            p_human_rps_picks_h1=p_pick_h1_rps,
            p_human_ce_picks_h1=p_pick_h1_ce,
            p_human_spearman_picks_h1=p_pick_h1_sp,
            decisions=d_res,
            weak_loss_ci95_gt_0=dec_sig,
        )

    n_tost = sum(1 for v in results.values() if v["tost_rps_within_002"])
    n_dec = sum(1 for v in results.values() if v["weak_loss_ci95_gt_0"])
    out = dict(
        exp="20A",
        seed=SEED,
        B=B,
        tost_margin=MARGIN,
        elapsed_s=round(time.time() - t0, 1),
        verdicts=dict(
            H20A_TOST="SUPPORTED" if (n_tost == 3 and n_dec == 3) else ("PARTIAL" if (n_tost >= 1 and n_dec >= 1) else "NOT_SUPPORTED"),
            n_models_tost_pass=n_tost,
            n_models_weak_loss_sig=n_dec,
        ),
        models=results,
    )
    out_path = os.path.join(OUT, "summary_20a.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote", out_path, "in", out["elapsed_s"], "s")
    print("VERDICTS:", json.dumps(out["verdicts"]))
    for label, v in results.items():
        r = v["human"]["rps"]; c = v["human"]["ce"]; t = v["human"]["tvd"]; sp = v["human"]["spearman"]
        dw = v["decisions"]["D1_weak_xfer"]
        print(f"{label:16s} | dRPS={r['full_diff_entail_minus_h1']:+.4f} 90%CI={r['ci90']} TOST={v['tost_rps_within_002']} | "
              f"dCE={c['full_diff_entail_minus_h1']:+.4f} | dTVD={t['full_diff_entail_minus_h1']:+.4f} | dRho={sp['full_diff_entail_minus_h1']:+.4f} | "
              f"P(RPS->H1)={v['p_human_rps_picks_h1']:.3f} | D1_weak: {dw['full_h1']:.3f}->{dw['full_entail']:.3f} dL={dw['full_diff_h1_minus_entail']:+.3f} 95%CI={dw['ci95']}")

if __name__ == "__main__":
    main()
