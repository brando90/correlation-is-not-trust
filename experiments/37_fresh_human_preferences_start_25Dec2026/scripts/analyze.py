"""Analyze the numerical panel without importing either judge runtime."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import kendalltau, pearsonr, spearmanr

OUT=Path(__file__).resolve().parents[1]/'results'
SEED=20261225
LABELS=['qwen','reward','chars']


def weights(strata):
    z=np.asarray(strata)
    rng=np.random.default_rng(SEED)
    counts=np.empty((10000,len(z)),dtype=np.int16)
    for k in sorted(set(z)):
        cols=np.where(z==k)[0]
        n=len(cols)
        counts[:,cols]=rng.multinomial(n,np.full(n,1/n),size=len(counts))
    return counts/len(z)


def ci(values,w):
    x=np.asarray(values,dtype=float)
    assert x.ndim==1 and len(x)==w.shape[1] and np.isfinite(x).all()
    return [float(x.mean()),*np.quantile(w@x,[.025,.975]).tolist()]


def loss(x,truth):
    """x has columns for responses 1 and 2. Positive truth prefers response 2."""
    return .5*(1-np.sign(x[:,1]-x[:,0])*np.sign(truth))


def interventions(x,orders,truth,strata):
    p=loss(x,truth)
    assert (truth!=0).all() and orders.shape==(len(p),2)
    wrong=orders!=(truth>0)[:,None]
    c=wrong.mean(axis=1)
    tie=p==.5
    strict=~tie
    r=np.where(tie,c,p)
    np.testing.assert_allclose(r-c,strict*(p-c))
    w=weights(strata)
    uniform=np.zeros(len(w))
    expected=0.
    for s in sorted(set(strata)):
        k=strata==s
        # A fixed number of comparisons within each stratum. In each bootstrap
        # sample that number tracks the number of score ties in the sample.
        fraction=(w[:,k]@tie[k])/k.mean()
        uniform+=w[:,k]@p[k]+fraction*(w[:,k]@(c[k]-p[k]))
        expected+=k.mean()*(p[k].mean()+tie[k].mean()*(c[k]-p[k]).mean())
    n=len(p)
    return dict(n=n,point=ci(p,w),always=ci(c,w),routed=ci(r,w),
        first_order=ci(wrong[:,0],w),second_order=ci(wrong[:,1],w),
        excess=ci(r-c,w),score_minus_routed=ci(p-r,w),
        random_minus_routed=[float(expected-r.mean()),
                             *np.quantile(uniform-w@r,[.025,.975]).tolist()],
        ties=int(tie.sum()),flips=int((c==.5).sum()),
        kept_errors=int((p==1).sum()),avoided_errors=float(c[strict].sum()),
        tie_comparison_loss=float(c[tie].mean()) if tie.any() else None,
        n_one_order_scratch=2*n+int(tie.sum()),n_both_orders_scratch=2*n+2*int(tie.sum()),
        n_direct_one_order=n,n_direct_both_orders=2*n,
        strict_pair_errors=int((c==1).sum()),position_A=int((~orders[:,0]).sum()+orders[:,1].sum()))


def predict(dev,y,test):
    """Regularized common-slope logistic model for ordered score thresholds."""
    mu=float(dev.mean())
    scale=float(dev.std()) or 1.
    def probs(par,x):
        f=expit(par[:4][None,:]-par[4]*(x.ravel()[:,None]-mu)/scale)
        return np.diff(f,axis=1,prepend=0,append=1)
    def objective(par):
        p=probs(par,dev)
        logp=np.log(np.maximum(p[np.arange(y.size),y.ravel()],1e-15))
        return -logp.mean()+.01*(par@par)
    z=minimize(objective,[-2,-1,0,1,.5],method='SLSQP',
               bounds=[(None,None)]*4+[(0,None)],
               constraints=[dict(type='ineq',fun=lambda b:np.diff(b[:4])-1e-6)],
               options=dict(ftol=1e-11,maxiter=500))
    if not z.success:
        raise ValueError(z.message)
    result=probs(z.x,test)
    assert np.all(result>=0) and np.allclose(result.sum(axis=1),1)
    return result


def rps(p,y):
    return ((p.cumsum(axis=1)[:,:4]-(y.ravel()[:,None]<=np.arange(4)))**2).mean(axis=1).reshape(-1,2).mean(axis=1)


def ce(p,y):
    return -np.log(np.maximum(p[np.arange(y.size),y.ravel()],1e-15)).reshape(-1,2).mean(axis=1)


def corr(fn,x,y):
    return float(fn(x.ravel(),y.ravel()).statistic)


def selection(scores,y,pref,folds,w):
    dev=folds=='dev'
    test=~dev
    assert dev.sum()==64 and test.sum()==200
    y0,yt=y[dev],y[test]
    hist=np.bincount(y0.ravel(),minlength=5)
    baseline=np.tile(hist/hist.sum(),(yt.size,1))
    base_rps=rps(baseline,yt)
    base_ce=ce(np.tile((hist+.5)/(hist.sum()+2.5),(yt.size,1)),yt)
    summary=dict(constant=dict(rps=ci(base_rps,w),ce=ci(base_ce,w)),models={},picks={})
    losses={}
    for m,x in scores.items():
        xd,xt=x[dev],x[test]
        cv=np.empty(64)
        for ids in np.split(np.arange(64),4):
            keep=~np.isin(np.arange(64),ids)
            cv[ids]=rps(predict(xd[keep],y0[keep],xd[ids]),y0[ids])
        dp=loss(xd,pref[dev])
        losses[m]=loss(xt,pref[test])
        prob=predict(xd,y0,xt)
        f=rps(prob,yt)
        cross=ce(prob,yt)
        expect=(prob@np.arange(5)).reshape(-1,2)
        summary['models'][m]=dict(dev=dict(spearman=corr(spearmanr,xd,y0),rps=float(cv.mean()),
                                            loss=float(dp.mean())),
               test=dict(loss=ci(losses[m],w),rps=ci(f,w),rps_minus_constant=ci(f-base_rps,w),
                         ce=ci(cross,w),ce_minus_constant=ci(cross-base_ce,w),
                         pearson=corr(pearsonr,xt,yt),spearman=corr(spearmanr,xt,yt),
                         kendall=corr(kendalltau,xt,yt),mean_rating=float(yt.mean()),
                         calibrated_bias=float((expect-yt).mean()),calibrated_mae=float(abs(expect-yt).mean())))
    for crit in ('spearman','rps','loss'):
        sign=-1 if crit=='spearman' else 1
        pick=min(LABELS[:2],key=lambda m: sign*summary['models'][m]['dev'][crit])
        summary['picks'][crit]=pick
    for crit in ('spearman','rps'):
        other=summary['picks'][crit]
        direct=summary['picks']['loss']
        summary['direct_minus_'+crit]=ci(losses[direct]-losses[other],w)
    summary['qwen_minus_reward']=ci(losses['qwen']-losses['reward'],w)
    return summary


def evaluate(path):
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(set(r['key'] for r in rows))==264
    def col(*keys,dtype=int):
        return np.array([[r[k] for k in keys] for r in rows],dtype=dtype)
    y=col('rating_1','rating_2')
    q=col('s1','s2')
    assert (q>=0).all() and (q<=4).all() and (y>=0).all() and (y<4).all()
    scores={'qwen':q,'reward':col('reward_1','reward_2',dtype=float),'chars':col('chars_1','chars_2')}
    prefs=col('preference').ravel()
    answers=col('ab','ba',dtype=str)
    assert set(answers.ravel())<={'A','B'}
    orders=answers==np.array(['B','A']) # True denotes an actual vote for response 2.
    folds=col('fold',dtype=str).ravel()
    held=folds!='dev'
    assert (folds=='validation').sum()==40 and (folds=='test').sum()==160
    w=weights(folds[held])
    out={'selection':selection(scores,y,prefs,folds,w)}
    gap=np.sign(y[:,1]-y[:,0])*np.sign(prefs)
    for name,k in [('test_all',held),('test_train',folds=='test'),('validation',folds=='validation'),
                   ('strong',held&(abs(prefs)>=2)),('ordinal_agrees',held&(gap==1)),
                   ('ordinal_tie',held&(gap==0)),('ordinal_opposes',held&(gap==-1))]:
        out[name]=interventions(q[k],orders[k],prefs[k],folds[k]) if k.any() else None
    votes=col('votes_1','votes_2','votes_tie')[held]
    v2=(votes[:,1]+votes[:,2]/2)/votes.sum(axis=1)
    p2=np.sign(q[held,1]-q[held,0])*.5+.5
    c2=orders[held].mean(axis=1)
    r2=np.where(p2==.5,c2,p2)
    def expected(x):
        return x*(1-v2)+(1-x)*v2
    out['votes']=dict(votes=int(votes.sum()),point=ci(expected(p2),w),
                      always=ci(expected(c2),w),routed=ci(expected(r2),w),
                      excess=ci(expected(r2)-expected(c2),w))
    out['lengths']=dict(longer_wins=ci(1-loss(scores['chars'][held],prefs[held]),w),
                       qwen_prefers_longer=ci(1-loss(scores['chars'][held],q[held,1]-q[held,0]),w))
    diff=out['test_all']['excess']
    out['verdict']='preservation' if diff[2]<.01 else 'harm' if diff[1]>.01 else 'inconclusive'
    return out


if __name__=='__main__':
    path=OUT/'panel.csv'
    receipt=json.loads((OUT/'execution.json').read_text())
    assert receipt['complete'] and receipt['panel_sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    summary=evaluate(path)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(summary['verdict'],summary['test_all'],summary['selection']['picks'])
