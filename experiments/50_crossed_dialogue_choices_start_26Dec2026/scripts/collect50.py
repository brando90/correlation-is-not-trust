"""Measure both interfaces in a single greedy pass. Run only on the blind input."""
import json
import math
import os
from pathlib import Path
import sys
import time

for previous in Path(__file__).resolve().parents[2].glob("48_*/scripts"):
    sys.path.insert(0, str(previous))
import collect48 as protocol

MODEL = ["Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28"]
BUILDER = "bcbde7f067f8243017321e341bea0435a98ab23e4fdbe74e3210d0a170bdd672"
BLIND = "f717f5cda49835e3d35d8a2c0d96146405afe7eabea443bc36734a702cc3310c"
sha = protocol.sha


def make_plan(raw, tok):
    if sha(raw) != BLIND or sha(Path(protocol.__file__).read_bytes()) != BUILDER:
        raise ValueError("Changed data or request builder")
    plan = []
    for line in raw.splitlines():
        row = json.loads(line)
        for cell, text in protocol.requests(row, True):
            ids = tok.apply_chat_template([dict(role='user', content=text)],
                                          add_generation_prompt=True, tokenize=True)
            rec = dict(key=row['key'], cell=cell, n=len(ids), sha=sha(json.dumps(ids).encode()))
            plan.append((rec, ids))
    assert len(plan) == len({uid(r) for r, _ in plan}) == 8800
    assert max(r['n'] for r, _ in plan) <= 3072
    return sorted(plan, key=lambda item: (item[0]['n'], sha(json.dumps(item[0]).encode())))


def uid(rec):
    return rec['key'] + rec['cell']


def parse(decoded):
    s = decoded.strip()
    return s if s in ('A', 'B') else None


def remaining(plan, config):
    log, journal, saved = map(Path, ['qwen.jsonl', 'qwen.attempts', 'qwen.config'])
    if not any(p.exists() for p in (log, journal, saved)):
        saved.write_text(json.dumps(config))
        return plan
    original = json.loads(saved.read_bytes())
    if os.environ.get('RESUME') != '1' or not (log.is_file() and journal.is_file()):
        raise ValueError('Explicit resume requires the original journal')
    permitted = {original['max_padded_tokens']}
    if os.getenv('REDUCE_FOR_MEMORY') == '1':
        permitted.add(1536)
    if config['max_padded_tokens'] not in permitted or config != dict(
            original, max_padded_tokens=config['max_padded_tokens']):
        raise ValueError('Changed configuration')
    entries = {uid(r): r for r, _ in plan}
    counts = {k: 0 for k in entries}
    for key in journal.read_text().splitlines():
        counts[key] += 1
    done = set()
    for line in log.read_text().splitlines(keepends=True):
        rec = json.loads(line)
        key = uid(rec)
        assert line.endswith('\n') and key not in done and counts[key] > 0
        assert all(rec[k] == v for k, v in entries[key].items())
        done.add(key)
    if any(v > 2 or (v == 2 and k not in done) for k, v in counts.items()):
        raise ValueError('Attempt limit')
    return [(r, ids) for r, ids in plan if uid(r) not in done]


def run():
    import torch
    import transformers as hf
    start = time.monotonic()
    os.umask(0o077)
    tok = hf.AutoTokenizer.from_pretrained('qwen', local_files_only=True)
    mapping = protocol.single_tokens(tok)
    plan = make_plan(Path('blind.jsonl').read_bytes(), tok)
    template = sha(tok.chat_template.encode())
    print('plan', len(plan), 'max length', plan[-1][0]['n'], 'ids', mapping, 'template', template)
    if os.environ.get('CHECK_ONLY') == '1':
        return
    assert torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported()
    assert hf.__version__ == "4.55.4" and torch.__version__ == "2.7.0+cu126"
    model = hf.AutoModelForCausalLM.from_pretrained(
        'qwen', local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa',
        device_map={'': 0}).eval()
    assert max(r['n'] for r, _ in plan) + 16 <= model.config.max_position_embeddings
    pad, eos = tok.pad_token_id, model.generation_config.eos_token_id
    assert pad == 151643 and eos == [151645, 151643]
    cap = 1536 if os.getenv('REDUCE_FOR_MEMORY') == '1' else 3072
    meta = dict(model=MODEL, gpu=torch.cuda.get_device_name(), torch=torch.__version__,
                transformers=hf.__version__, cuda=torch.version.cuda, dtype=str(model.dtype),
                requests=BUILDER, candidate_ids=mapping, collector=sha(Path(__file__).read_bytes()),
                template=template, blind=BLIND, max_padded_tokens=cap, pad=pad, eos=eos)
    todo = remaining(plan, meta)
    total = len(plan) - len(todo)
    log, journal = Path('qwen.jsonl'), Path('qwen.attempts')
    with torch.inference_mode(), log.open('a') as out, journal.open('a') as sent:
        for single in (True, False):
            cells = [(r, ids) for r, ids in todo if r['cell'].startswith('s') == single]
            cfg = hf.GenerationConfig(do_sample=False, num_beams=1, max_new_tokens=1 if single else 16,
                                      pad_token_id=pad, eos_token_id=eos, use_cache=True,
                                      return_dict_in_generate=True, output_logits=True)
            idx = torch.tensor([mapping[c] for c in ('01234' if single else 'AB')], device='cuda')
            for batch in protocol.partition(cells, max_tokens=cap):
                if time.monotonic() - start >= 7200:
                    raise TimeoutError
                width = max(len(ids) for _, ids in batch)
                x = torch.tensor([[pad] * (width-len(ids)) + ids for _, ids in batch], device='cuda')
                mask = torch.tensor([[0] * (width-len(ids)) + [1] * len(ids) for _, ids in batch],
                                    device='cuda')
                for rec, _ in batch:
                    print(uid(rec), file=sent)
                sent.flush()
                os.fsync(sent.fileno())
                result = model.generate(input_ids=x, attention_mask=mask, generation_config=cfg)
                logits = result.logits[0].index_select(1, idx).float().tolist()
                outputs = result.sequences[:, width:].tolist()
                del result
                for (rec, _), values, tokens in zip(batch, logits, outputs, strict=True):
                    assert all(map(math.isfinite, values))
                    end = next((j+1 for j, t in enumerate(tokens) if t in eos), len(tokens))
                    verdict = None if single else parse(tok.decode(tokens[:end], skip_special_tokens=True))
                    print(json.dumps(dict(rec, logits=values, generated=0 if single else end,
                                          verdict=verdict)), file=out)
                out.flush()
                os.fsync(out.fileno())
                total += len(batch)
                if total // 100 > (total - len(batch)) // 100:
                    print(total, round(time.monotonic()-start, 2), flush=True)
    assert total == 8800
    meta.update(rows=total, sha=sha(log.read_bytes()), seconds=time.monotonic()-start,
                peak_bytes=torch.cuda.max_memory_allocated(), attempts=len(journal.read_text().splitlines()))
    Path('qwen.meta.json').write_text(json.dumps(meta, indent=2)+'\n')


if __name__ == '__main__':
    run()
