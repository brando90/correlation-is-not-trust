"""Greedy readout for Phi with a fixed assistant prefix, derived from collect47.py."""
import json
import os
from pathlib import Path
import sys
import time

if __package__ is None:
    for old in Path(__file__).resolve().parents[2].glob("44_*/scripts"):
        sys.path.insert(0, str(old))
import collect44 as frozen


def parse(text):
    stripped = text.strip()
    return stripped if stripped in ("A", "B") else "?"


def evaluate(tag, root, out):
    import torch
    import transformers as hf
    start = time.monotonic()
    limit = 16
    location = root / tag
    tok = hf.AutoTokenizer.from_pretrained(location, local_files_only=True)
    plan = [(r, ids) for r, ids in frozen.jobs((root / 'blind.jsonl').read_bytes(), tok)
            if r['cell'] in ('000', '010', 'rep')]
    assert len(plan) == 600 and tag == "phi"
    prefix = tok.encode("Final answer:", add_special_tokens=False)
    assert tok.decode(prefix).strip() == "Final answer:"
    for rec, ids in plan:
        rec.update(old_sha=rec["sha"], old_n=rec["n"])
        ids.extend(prefix)
        rec.update(sha=frozen.sha(json.dumps(ids).encode()), n=len(ids))
    assert torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported()
    model = hf.AutoModelForCausalLM.from_pretrained(
        location, local_files_only=True, torch_dtype=torch.bfloat16,
        attn_implementation='sdpa', device_map={'': 0}).eval()
    assert plan[-1][0]['n'] + limit <= model.config.max_position_embeddings
    eos = model.generation_config.eos_token_id
    if eos is None:
        eos = tok.eos_token_id
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    stops = set(eos if isinstance(eos, list) else [eos])
    cfg = hf.GenerationConfig(do_sample=False, num_beams=1, max_new_tokens=limit,
                              pad_token_id=pad, eos_token_id=eos, use_cache=True)
    metadata = dict(model=frozen.MODELS[tag], gpu=torch.cuda.get_device_name(), torch=torch.__version__,
                    transformers=hf.__version__, cuda=torch.version.cuda, dtype=str(model.dtype),
                    prefix=prefix, eos=eos, pad=pad, collector=frozen.sha(Path(__file__).read_bytes()),
                    requests=frozen.sha(Path(frozen.__file__).read_bytes()),
                    template=frozen.sha(tok.chat_template.encode()), blind=frozen.BLIND)
    out.mkdir(exist_ok=True)
    config = out / (tag + '.config')
    log = out / (tag + '.jsonl')
    attempts = out / (tag + '.attempts')
    completed, counts = set(), {}
    if attempts.exists() or log.exists():
        if os.getenv('RESUME') != '1' or json.loads(config.read_bytes()) != json.loads(json.dumps(metadata)):
            raise RuntimeError('Existing run or changed configuration')
        for line in attempts.read_text().splitlines():
            counts[line] = counts.get(line, 0) + 1
        for line in log.read_text().splitlines():
            rec = json.loads(line)
            uid = rec['key'] + rec['cell']
            assert uid in counts and uid not in completed
            completed.add(uid)
        assert all(n < 2 or uid in completed for uid, n in counts.items())
    else:
        config.write_text(json.dumps(metadata))
    todo = [(r, ids) for r, ids in plan if r['key'] + r['cell'] not in completed]
    total = len(completed)
    with torch.inference_mode(), log.open('a') as writer, attempts.open('a') as sent:
        for batch in frozen.partition(todo, max_tokens=6144):
            if time.monotonic() - start >= 7200:
                raise TimeoutError
            width = max(len(ids) for _, ids in batch)
            x = torch.tensor([[pad] * (width - len(ids)) + ids for _, ids in batch], device='cuda')
            mask = torch.tensor([[0] * (width - len(ids)) + [1] * len(ids)
                                 for _, ids in batch], device='cuda')
            for rec, _ in batch:
                print(rec['key'] + rec['cell'], file=sent)
            sent.flush()
            y = model.generate(input_ids=x, attention_mask=mask, generation_config=cfg)
            for (rec, _), tokens in zip(batch, y[:, width:].tolist()):
                end = next((j + 1 for j, t in enumerate(tokens) if t in stops), len(tokens))
                rec['decision'] = parse(tok.decode(tokens[:end], skip_special_tokens=True))
                rec['generated'] = end
                print(json.dumps(rec), file=writer)
            writer.flush()
            total += len(batch)
            if total // 100 > (total - len(batch)) // 100:
                print(total, round(time.monotonic() - start, 2), flush=True)
    assert total == 600
    metadata.update(rows=total, sha=frozen.sha(log.read_bytes()), seconds=time.monotonic() - start,
                    peak_bytes=torch.cuda.max_memory_allocated(), attempts=len(attempts.read_text().splitlines()))
    (out / (tag + '.meta.json')).write_text(json.dumps(metadata, indent=2) + '\n')


if __name__ == '__main__':
    evaluate(sys.argv[1], Path.cwd(), Path('prefix'))
