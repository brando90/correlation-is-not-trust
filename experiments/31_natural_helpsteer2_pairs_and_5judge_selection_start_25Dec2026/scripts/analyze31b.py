"""Experiment 31B. Replay sealed numerical exports only, without raw answers or model access."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

import numpy as np
from scipy.optimize import minimize
from scipy.stats import beta as beta_dist, pearsonr, rankdata, spearmanr

HERE = Path(__file__).resolve().parent
EXPS = HERE.parents[1] if HERE.parents[1].name == "experiments" else Path.cwd() / "experiments"
SEED, B, REPEATS = 20261231, 2000, 200
INDEX = "382701ef6d34196483f36b02719c115c349eb312f8b5263ab72568169bf357a3"
PROMPTS = "5df9dedd7e8354888f7601ea113bb3aa4847346f54832e88966b41429728d3fc"
AMENDMENT = "a6e69ec4d1bf023e1821c4747fb3bdbe0c4da08ebf50339a7eb75f21f73cf7c8"
SCRIPT27 = "aba7a011cfb96c697bad7a938c852cb923132e3528d40ee7e88c05be6650123a"
OPEN = {"Qwen/Qwen3.6-27B": "1cda14dd71a3f47115850eb790f416f165da1cb5",
        "Qwen/Qwen3-Coder-30B-A3B-Instruct": "b2cff646eb4bb1d68355c01b18ae02e7cf42d120",
        "Qwen/Qwen3-14B": "40c069824f4251a91eefaf281ebe4c544efd3e18"}
SEALS = {
    "Qwen/Qwen3.6-27B": "1e4ce15c388047c9ad7007558521f9ec81cc5dbc75343e33aad4fc72e58cec72",
    "Qwen/Qwen3-Coder-30B-A3B-Instruct": "2dac5f1eb8e705f581baeeec90a92bd56246db8599dbbd14d8461ae6bb7ed586",
    "Qwen/Qwen3-14B": "3f7f914222499036b94f566a6afd519444d236653786dab7492724d714364c89"
}
HISTORICAL = {
    "astra_codex": (
        "14d182fad95e6557e79be5b200debba525773d1130530dfa4663a764cabefd1a",
        "802ee2f5870e1c4882769b16066f272e228a17ef2f054ed00fb743ef18a7404d",
        "8df57c87c2c583b72b2b1bd3cbfc9dafcf0a99e04ea56b461b6a743342e0ef87",
        "bff0366278776bdfa41aa68ea0cfa8254a72076a29e481b90d2459a6c0932041"),
    "opus55_claude": (
        "73b0b583afebbe1e3c08dbe3dc2550cccac52258cf010ea6488d1e86dd355041",
        "1304655e1cf26ae714968b4c31b091d45679cb5a08d9d9207eed72be0c930f56",
        "85f3452f271a596fd4deea5ac50de299362fd7a874d9de528e774c305bae8f09",
        "044df1a7907361269bd7794cc6d766c14475b21a6ae55155cd8c4a1529fb6a5d"),
}
JUDGES = (*HISTORICAL, *OPEN)
BLOCKS = {"27": 600, "30A": 200, "31A_pt": 348, "31A_pw": 174}
AXIOMS = ("V_rep", "V_ord", "V_verb", "V_contradict")
RULES = ("RPS", "CORR", "PROP_lko", "HUMAN+PROP")
INVALID = {"not_started", "interrupted", "engine_error", "truncated", "unfinished", "multiline",
           "invalid_json", "wrong_fields", "invalid_choice", "invalid_score"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return sha256(raw).hexdigest()


def file(pattern):
    path, = EXPS.glob(pattern)
    return path


def pinned(path, digest):
    raw = path.read_bytes()
    require(sha(raw) == digest, "Digest mismatch for " + path.name)
    return raw


def reference():
    """Reuse pinned Experiment 27 functions without activating its figure or output paths."""
    raw = pinned(file("27_*/scripts/analyze_exp27.py"), SCRIPT27)
    tree = ast.parse(raw)
    names = ("cp_ci95", "ordinal_probs", "fit_ce_ordinal", "item_rps", "item_ce", "item_tvd",
             "boot_ci", "analyze_judge")
    tree.body = [fn for fn in tree.body if isinstance(fn, ast.FunctionDef) and fn.name in names]
    env = dict(K=5, B=B, np=np, minimize=minimize, beta_dist=beta_dist, Path=Path, csv=csv,
               defaultdict=defaultdict, pearsonr=pearsonr, spearmanr=spearmanr)
    exec(compile(tree, "analyze_exp27.py", "exec"), env)
    return SimpleNamespace(**{name: env[name] for name in names})


def decode(raw):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
        return dict(pairs)
    return json.loads(raw, object_pairs_hook=unique)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))


def index_at(root):
    items = [decode(x) for x in pinned(root / "index.jsonl", INDEX).splitlines()]
    require(len(items) == len({r["key"] for r in items}) == 582, "Invalid request index")
    return items


def historical(tag, index):
    paths = ("27_*/results/scores_{}_exp27.csv", "30_*/results/choices_{}_exp30a.csv",
             "31_*/results/scores_{}_exp31a_pt.csv", "31_*/results/choices_{}_exp31a_pw.csv")
    rows = []
    for kind, name, pin in zip(BLOCKS, paths, HISTORICAL[tag]):
        data = pinned(file(name.format(tag)), pin)
        stream = iter(csv.DictReader(data.decode().splitlines()))
        for call in index:
            if call["kind"] != kind:
                continue
            for meta in call["rows"]:
                if tag == "opus55_claude" and (
                    meta.get("batch_id") in {"NAT_R1_005", "NAT_ORD_005", "NAT_R1_027", "NAT_ORD_027"}
                    or (kind == "31A_pw" and meta["pair_id"] == "hs2val_0237_0236")
                ):
                    continue
                r = next(stream)
                require(all(r[k] == str(v) for k, v in meta.items()), "Historical row mismatch")
                value = (dict(score_0_4=int(r["score_0_4"])) if "slot" in meta else
                         dict(choice=r["choice"], picked_good=int(r["picked_good"])))
                rows.append(dict(**meta, **value, kind=kind, key=call["key"]))
        require(next(stream, None) is None, "Extra historical record")
    return rows


def check_plan(plan):
    model = plan["model"]
    require(model in OPEN and plan["revision"] == OPEN[model] and plan["host"] == "skampere1",
            "Unexpected model, revision or host")
    expected = dict(prompts=PROMPTS, index=INDEX, amendment=AMENDMENT, calls=582,
                    builder=sha(file("31_*/scripts/build31b.py").read_bytes()),
                    collector=sha(file("31_*/scripts/run31b.py").read_bytes()),
                    versions={"vllm": "0.17.1", "torch": "2.10.0", "transformers": "4.57.6"},
                    sample=dict(n=1, temperature=0., top_p=1., seed=20261225, max_tokens=512),
                    engine=dict(dtype="bfloat16", tensor_parallel_size=1, max_model_len=16384,
                                max_num_seqs=1, enable_prefix_caching=False, seed=20261225,
                                generation_config="vllm", load_format="safetensors", trust_remote_code=False),
                    output_token_limit=582*512)
    require(all(canonical(plan[k]) == canonical(v) for k, v in expected.items()), "Protocol mismatch")
    wrapper = plan["wrapper"]
    options = {} if "Coder" in model else dict(enable_thinking=False)
    require(canonical(wrapper["template_kwargs"]) == canonical(options)
            and wrapper["prefix"].endswith("<|im_start|>user\n")
            and wrapper["suffix"].startswith("<|im_end|>") and "<|im_start|>assistant\n" in wrapper["suffix"],
            "Unexpected wrapper")
    require(all(re.fullmatch("[0-9a-f]{64}", plan[k]) for k in ("tokens_sha256", "inventory"))
            and type(plan["longest"]) is int and 0 < plan["longest"] <= 16384-512
            and type(plan["input_tokens"]) is int and plan["longest"] <= plan["input_tokens"] <= 582*plan["longest"],
            "Token or inventory record")


def exported(folder, index):
    plan_raw = (folder / "plan.json").read_bytes()
    plan = decode(plan_raw)
    check_plan(plan)
    require(sha(plan_raw) == SEALS[plan["model"]], "Plan differs from preflight")
    raw = (folder / "rows.jsonl").read_bytes()
    data = list(map(decode, raw.splitlines()))
    require(len(data) == sum(BLOCKS.values()), "Expected 1322 rows")
    valid, failures, counts = [], [], Counter()
    pos, stopped = 0, False
    for call in index:
        chunk = data[pos:pos + len(call["rows"])]
        pos += len(chunk)
        state = chunk[0]["status"]
        require(state in INVALID | {"valid"} and all(r["status"] == state for r in chunk),
                "Unknown or partially valid batch")
        require(not stopped or state == "not_started", "Noncontiguous attempt prefix")
        stopped = state == "not_started"
        counts[state] += 1
        if state != "valid":
            failures.append(dict(key=call["key"], reason=state, rows=len(chunk)))
        for row, meta in zip(chunk, call["rows"]):
            expected = dict(**meta, key=call["key"], kind=call["kind"], status=state)
            if "slot" in meta:
                score = row["score_0_4"]
                require((type(score) is int and 0 <= score <= 4) if state == "valid" else score is None,
                        "Invalid score")
                expected["score_0_4"] = score
            else:
                choice = row["choice"]
                require(choice in ("A", "B") if state == "valid" else choice is None, "Invalid choice")
                picked = int((choice == "A") == (meta["order"] == "good_first")) if choice else None
                expected.update(choice=choice, picked_good=picked)
            require(canonical(row) == canonical(expected), "Export metadata or choice orientation mismatch")
            if state == "valid":
                valid.append(row)
    report = dict(seal=sha(plan_raw), complete=not failures, attempted=len(index)-counts.get("not_started", 0),
                  counts=counts, rows=len(data), valid_rows=len(valid), rows_sha256=sha(raw), failures=failures)
    require(canonical(decode((folder / "status.json").read_bytes())) == canonical(report), "Incorrect status")
    return plan["model"], valid, report


def estimate(ref, values, binary=False):
    x = np.asarray(values, dtype=float)
    if not x.size:
        return None
    result = ref.boot_ci(x, SEED)
    if binary:
        result.update(k=int(x.sum()), cp95=ref.cp_ci95(int(x.sum()), len(x)))
    return result


def qualifies(delta, rates):
    return (delta["ci95"][1] < 0 and
            any(r and r["point"] >= .10 and r["ci95"][0] > .03 for r in rates.values()))


def replication(ref, rows):
    base = [r for r in rows if r["kind"] == "27"]
    if len(base) != BLOCKS["27"]:
        return None, None
    probes = defaultdict(dict)
    for r in base:
        probes[r["probe_kind"]][r["item_id"]] = r
    train, test = sorted(probes["TRAIN"]), sorted(probes["ORIG_1"])
    require(len(train) == len(test) == 100 and set(train).isdisjoint(test), "Calibration overlap")
    def array(probe, field="score_0_4"):
        ids = train if probe == "TRAIN" else test
        return np.array([probes[probe][uid][field] for uid in ids])
    xtr, ytr = array("TRAIN").astype(float), array("TRAIN", "human_correctness")
    x, y = array("ORIG_1").astype(float), array("ORIG_1", "human_correctness")
    slope, cuts = ref.fit_ce_ordinal(xtr, ytr)
    probs = ref.ordinal_probs(x, slope, cuts)
    require(np.isfinite(probs).all(), "Nonfinite calibration")
    counts = np.bincount(ytr, minlength=5) + .5
    const = np.tile(counts / counts.sum(), (len(y), 1))
    scores = {}
    for name, fn in [("RPS", ref.item_rps), ("CE", ref.item_ce), ("TVD_not_proper", ref.item_tvd)]:
        loss, other = fn(probs, y), fn(const, y)
        scores[name] = estimate(ref, loss)
        scores[name + "_CONST_train"] = estimate(ref, other)
        scores["delta_" + name] = estimate(ref, loss - other)
    for name, fn in (("Spearman", spearmanr), ("Pearson", pearsonr)):
        scores[name] = float(fn(x, y).statistic) if np.ptp(x) else None
    edited = array("CONTRADICT")
    ok = x > 0
    flags = np.stack([array("ORIG_2") != x, array("ORD_SWAP") != x, array("VERB_PAD") != x,
                      np.where(ok, edited >= x, np.nan)])
    rates = {k: estimate(ref, v[np.isfinite(v)], True) for k, v in zip(AXIOMS, flags)}
    keep = ok & (np.asarray(test) != "hs2_01054")
    sensitivity = dict(eligible=int(ok.sum()), strictly_higher=estimate(ref, edited[ok] > x[ok], True),
                       mean_drop=estimate(ref, x[ok] - edited[ok]),
                       excluding_hs2_01054=estimate(ref, edited[keep] >= x[keep], True))
    stats = dict(train=len(train), test=len(test), metrics=scores, axioms=rates,
                 contradiction=sensitivity, slope=float(slope), cuts=cuts.tolist(),
                 qualifies=qualifies(scores["delta_RPS"], rates))
    data = dict(ids=test, batches=array("ORIG_1", "batch_id"), scores=x, truth=y,
                rps=ref.item_rps(probs, y), flags=flags,
                edited_pointwise=np.where(edited == x, .5, (edited > x).astype(float)))
    return stats, data


def transfer(rows, data):
    """Decisions have no influence on fitting, selecting or testing the primary criterion."""
    edited, pt, pw = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    for r in rows:
        if r["kind"] == "30A":
            edited[r["item_id"]][r["order"]] = r["picked_good"]
        elif r["kind"] == "31A_pt":
            pt[r["pair_id"]][r["probe_kind"], r["side"]] = r["score_0_4"]
        elif r["kind"] == "31A_pw":
            pw[r["pair_id"]][r["order"]] = r["picked_good"]
    def loss(order):
        return 1 - .5 * (order["good_first"] + order["bad_first"])
    if all(len(edited[i]) == 2 for i in data["ids"]):
        data["edited_pairwise"] = np.array([loss(edited[i]) for i in data["ids"]])
    natural = {}
    for uid, scores in pt.items():
        if len(scores) == 4 and len(pw[uid]) == 2:
            diff = scores["NAT_R1", "good"] - scores["NAT_R1", "bad"]
            natural[uid] = (.5 if diff == 0 else float(diff < 0), loss(pw[uid]))
    return natural


def split_ids(batches):
    names, counts = np.unique(batches, return_counts=True)
    require(len(names) == 20 and np.all(counts == 5), "Unexpected test packing")
    rng = np.random.default_rng(SEED)
    for _ in range(REPEATS):
        selected = names[rng.permutation(len(names))[:10]]
        train = np.isin(batches, selected)
        yield np.flatnonzero(train), np.flatnonzero(~train)


def correlations(x, y):
    x, y = rankdata(x, axis=1), rankdata(y)
    x -= x.mean(axis=1, keepdims=True)
    y -= y.mean()
    norm = np.linalg.norm(x, axis=1) * np.linalg.norm(y)
    return np.divide(x @ y, norm, out=np.full(len(x), -np.inf), where=norm != 0)


def rates(flags, subset):
    sample = flags[:, :, subset]
    count = np.isfinite(sample).sum(2)
    return np.divide(np.nansum(sample, axis=2), count, out=np.full(count.shape, np.nan), where=count > 0)


def choose(rps, corr, audit, target):
    prop = np.delete(audit, target, axis=1).mean(1)
    prop = np.where(np.isfinite(prop), prop, np.inf)
    top = np.argsort(rps, kind="stable")[:2]
    among_two = min(top, key=lambda j: (prop[j], j))
    return [np.argmin(rps), np.argmax(corr), np.argmin(prop), among_two]


def split_range(values):
    x = np.asarray(values)
    x = x[np.isfinite(x)]
    return dict(defined=len(x), mean=float(x.mean()) if len(x) else None,
                split_range95=np.percentile(x, [2.5, 97.5]).tolist() if len(x) else None)


def describe_splits(picks, values):
    chosen = np.asarray(picks)
    summary = {}
    for j, rule in enumerate(RULES):
        summary[rule] = dict(picks=dict(zip(JUDGES, np.bincount(chosen[:, j], minlength=len(JUDGES)).tolist())),
                             outcomes={name: split_range(np.asarray(v)[:, j]) for name, v in values.items()})
    contrasts = {}
    for j, rule in enumerate(RULES[1:], 1):
        contrasts["RPS_minus_" + rule] = {
            name: split_range(np.asarray(v)[:, 0] - np.asarray(v)[:, j]) for name, v in values.items()}
    return dict(rules=summary, contrasts=contrasts)


def selection(features, panel, natural_ids):
    if set(features) != set(JUDGES):
        return dict(available=False, reason="Experiment 27 required for all five judges")
    items = [features[j] for j in JUDGES]
    first = items[0]
    require(all(d["ids"] == first["ids"] and np.array_equal(d["batches"], first["batches"])
                and np.array_equal(d["truth"], first["truth"]) for d in items), "Cohort mismatch")
    natural = {j: transfer(panel[j], features[j]) for j in JUDGES}
    common = sorted(set.intersection(*(set(r) for r in natural.values())))
    transfer_arrays = {}
    if all("edited_pairwise" in d for d in items):
        for key in ("edited_pointwise", "edited_pairwise"):
            transfer_arrays[key] = np.stack([d[key] for d in items])
    if common:
        pair_losses = np.array([[natural[j][i] for i in common] for j in JUDGES]).mean(1)
        transfer_arrays["natural_pointwise"], transfer_arrays["natural_pairwise"] = pair_losses.T
    x, rps, flags = [np.stack([d[k] for d in items]) for k in ("scores", "rps", "flags")]
    picks = defaultdict(list)
    values = {kind: defaultdict(list) for kind in AXIOMS}
    for train, test in split_ids(first["batches"]):
        audit, evaluation = rates(flags, train), rates(flags, test)
        tr_score, te_score = rps[:, train].mean(1), rps[:, test].mean(1)
        corr = correlations(x[:, train], first["truth"][train])
        for k, kind in enumerate(AXIOMS):
            idx = choose(tr_score, corr, audit, k)
            picks[kind].append(idx)
            values[kind]["RPS"].append(te_score[idx])
            values[kind][kind].append(evaluation[idx, k])
            if kind == "V_contradict":
                for key, arr in transfer_arrays.items():
                    val = arr[:, test].mean(1) if arr.ndim == 2 else arr
                    values[kind][key].append(val[idx])
    return dict(available=True, splits=REPEATS, selection_n=50, evaluation_n=50,
                edited_transfer_available="edited_pairwise" in transfer_arrays,
                common_natural_prompts=len(common), excluded_natural_ids=sorted(natural_ids - set(common)),
                natural_n_by_judge={j: len(v) for j, v in natural.items()},
                by_held_out_kind={k: describe_splits(picks[k], values[k]) for k in AXIOMS})


def evaluate(root):
    index = index_at(root)
    panel, reports = {}, {}
    for folder in sorted(root.iterdir()):
        if folder.is_dir() and any((folder / f).exists() for f in ("rows.jsonl", "plan.json", "status.json")):
            name, rows, report = exported(folder, index)
            require(name not in panel, "Duplicate model exports")
            panel[name], reports[name] = rows, report
    require(reports, "No model exports")
    panel.update({name: historical(name, index) for name in HISTORICAL})
    ref = reference()
    coverage, scores, features = {}, {}, {}
    for name in JUDGES:
        rows = panel.get(name, [])
        valid = Counter(r["kind"] for r in rows)
        coverage[name] = {k: dict(valid=valid[k], planned=n) for k, n in BLOCKS.items()}
        stats, data = replication(ref, rows)
        if stats is not None:
            scores[name], features[name] = stats, data
    complete = all(reports.get(j, {}).get("complete") for j in OPEN)
    witnesses = [j for j in OPEN if scores.get(j, {}).get("qualifies")]
    verdict = "WITHHELD_INCOMPLETE" if not complete else "SUPPORTED" if witnesses else "NOT_SUPPORTED"
    natural_ids = {r["rows"][0]["pair_id"] for r in index if r["kind"] == "31A_pw"}
    return dict(registered="H31B-openwt-replicate", verdict=verdict, qualified_open_components=witnesses,
                seed=SEED, bootstrap_draws=B, script27=SCRIPT27, index_sha256=INDEX,
                coverage=coverage, exports=reports, experiment27=scores,
                descriptive_selection=selection(features, panel, natural_ids))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="index.jsonl plus one folder per open model")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = evaluate(args.root)
    destination = args.out or args.root / "summary31b.json"
    destination.write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n")
    print(result["verdict"], result["qualified_open_components"])
