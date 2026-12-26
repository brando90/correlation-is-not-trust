"""Local CPU scoring of already frozen items. No remote code or inference."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from prepare import HERE, sources

WEIGHT_SHA="bb3306045ebdcf84e3dbd51a55338b6ed255a832cfe179bbd65051b282c5e244"
REV="c355404efa9ad2ad069f3a197cae0523c14244fc"


def check(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main(root):
    begin=time.monotonic()
    modeldir=root/'rm'
    assert check(modeldir/'pytorch_model.bin')==WEIGHT_SHA
    import torch
    import transformers as hf
    assert hf.__version__=='4.57.2' and torch.__version__.split('+')[0]=='2.7.0'
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.manual_seed(20261225)
    manifest=json.loads((HERE/'results/manifest.json').read_text())
    data=sources(root)['preference']
    local=dict(local_files_only=True,trust_remote_code=False)
    # 4.57.2's local AutoTokenizer loader tries attribute access on a dict.
    # Load the same DeBERTa tokenizer and its special tokens directly.
    kwargs=json.loads((modeldir/'special_tokens_map.json').read_text())
    tokenizer=hf.DebertaV2TokenizerFast(tokenizer_file=str(modeldir/'tokenizer.json'),
                vocab_file=str(modeldir/'spm.model'),do_lower_case=False,**kwargs)
    assert tokenizer.pad_token_id==0 and tokenizer.cls_token_id==1 and tokenizer.sep_token_id==2
    model=hf.AutoModelForSequenceClassification.from_pretrained(
        modeldir,weights_only=True,**local).cpu().float().eval()
    assert model.config.num_labels==1
    path=root/'reward.jsonl'
    receipt=dict(revision=REV,weights=WEIGHT_SHA,transformers=hf.__version__,torch=torch.__version__,
                 tokenizer=type(tokenizer).__name__,files={p.name:check(p) for p in modeldir.iterdir()
                 if p.is_file() and not p.name.endswith('.bin')})
    receipt_path=root/'receipt.json'
    if receipt_path.exists():
        assert json.loads(receipt_path.read_text())==receipt
    receipt_path.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    done={}
    if path.exists():
        done={r['id']:r for r in map(json.loads,path.read_text().splitlines())}
    queue=[]
    for it in manifest['items']:
        r=data[it['row']]
        for j in (1,2):
            uid=it['key']+f'-s{j}'
            if uid not in done:
                fields=r['prompt'],r[f'response_{j}']
                size=len(tokenizer(*fields,truncation=False,verbose=False).input_ids)
                queue.append((size,uid,fields))
    queue.sort()
    print('CPU ready',len(queue),'remaining',flush=True)
    with torch.inference_mode(),path.open('a') as f:
        for idx in range(0,len(queue),4):
            if time.monotonic()-begin>3600:
                raise TimeoutError('bounded CPU run')
            batch=queue[idx:idx+4]
            q,u=zip(*(e[2] for e in batch))
            x=tokenizer(list(q),list(u),padding=True,truncation='longest_first',
                        max_length=512,return_tensors='pt')
            logits=model(**x).logits[:,0]
            assert torch.isfinite(logits).all()
            for (size,uid,_),val in zip(batch,logits.tolist()):
                f.write(json.dumps(dict(id=uid,n_tokens=size,value=val))+'\n')
            f.flush()
            os.fsync(f.fileno())
            if idx%40==0:
                print('completed',idx+len(batch),'seconds',round(time.monotonic()-begin,1),flush=True)
    print('terminal',len(done)+len(queue),flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]))
