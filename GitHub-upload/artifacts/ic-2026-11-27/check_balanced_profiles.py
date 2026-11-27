"""Cross-check the balanced formula, old recurrence and direct profiles.

  python check_balanced_profiles.py --output balanced-results.json
No external packages or datasets are needed. Does not build exponential codebooks.
"""
from pathlib import Path
from itertools import product
from math import comb,prod
from time import perf_counter
import argparse
import json
import platform
import random
from balanced_profile import balanced_profile,candidates
from finite_block_rollback import optimal_profile


def brute_all(w,k,b,n):
    L=b+k
    by_depth=[0]*(n*L+1)
    for profile in product((*range(k),L),repeat=n):
        volume=prod(comb(w-j,k-j) if j<k else 1 for j in profile)
        depth=sum(profile)
        by_depth[depth]=max(by_depth[depth],volume)
    for t in reversed(range(n*L)):
        by_depth[t]=max(by_depth[t],by_depth[t+1])
    return by_depth


def run(out):
    brute_cases=dp_cases=tied_profiles=0
    for w in range(3,9):
        for k in range(2,w):
            for b in range(5):
                for n in range(1,5):
                    values=brute_all(w,k,b,n)
                    for T,truth in enumerate(values):
                        profile,volume,count=balanced_profile(w,k,b,n,T)
                        assert volume==truth and count<=n+1
                        old,oldvolume=optimal_profile(w,k,b,n,T)
                        assert oldvolume==volume
                        tied_profiles+=int(old!=profile)
                        brute_cases+=1;dp_cases+=1
    rng=random.Random(20261123)
    for _ in range(400):
        w=rng.randint(3,60);k=rng.randint(2,w-1);b=rng.randint(0,30);n=rng.randint(1,12)
        T=rng.randint(0,n*(b+k))
        p,v,c=balanced_profile(w,k,b,n,T)
        old,ov=optimal_profile(w,k,b,n,T)
        assert v==ov and c<=n+1
        tied_profiles+=int(old!=p);dp_cases+=1
    saved=json.loads((Path(__file__).parent/'finite-results/results.json').read_text())
    for row in saved['cases']:
        args=[row[x] for x in ('w','k','b','n','target')]
        p,v,c=balanced_profile(*args)
        old,ov=optimal_profile(*args)
        assert v==ov
    large=[]
    for w,k,n,b in [(20,10,100,0),(20,10,100,10**100),(50,20,1000,10**100)]:
        L=b+k
        for numerator,denominator in [(1,10),(1,2),(9,10)]:
            T=(n*L*numerator+denominator-1)//denominator
            start=perf_counter()
            p,v,c=balanced_profile(w,k,b,n,T)
            elapsed=perf_counter()-start
            allcases=candidates(w,k,b,n,T)
            assert v==max(a['volume'] for a in allcases)
            assert v==prod(comb(w-j,k-j) if j<k else 1 for j in p)
            large.append(dict(w=w,k=k,n=n,b=str(b),target=str(T),checked=c,
                              full=p.count(L),profile=list(p),volume_hex=hex(v),
                              volume_bits=v.bit_length(),seconds=elapsed))
    result=dict(format='balanced-fork-profile-v1',seed=20261123,python=platform.python_version(),
                platform=platform.platform(),processor=platform.processor(),
                brute_cases=brute_cases,dp_cases=dp_cases,alternative_tie_profiles=tied_profiles,
                saved_codes_cross_checked=len(saved['cases']),large_cases=large,
                scope='Only rectangle volume and a maximizing profile; no large codebook constructed. Timings are one run.')
    out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='large_cases'})
    print('Large profiles:',len(large),'maximum seconds:',max(x['seconds'] for x in large))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('balanced-results.json'))
    run(p.parse_args().output)
