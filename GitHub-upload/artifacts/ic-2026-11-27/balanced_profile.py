"""Exact maximum-rectangle profiles on a uniform fork, without a target grid.

This optimizes rectangle volume only, not the minimum integral cover.
Uses the Python standard library. Run check_balanced_profiles.py for validation.
"""
from math import comb


def balanced_profile(w, k, b, n, target):
    if not (w > k >= 2 and b >= 0 and n >= 1 and 0 <= target <= n*(b+k)):
        raise ValueError('Require w>k>=2, b>=0, n>=1, 0<=target<=n*(b+k).')
    L=b+k
    sizes=[comb(w,k)]
    for j in range(k-1):
        sizes.append(sizes[-1]*(k-j)//(w-j))
    best=None
    checked=0
    for q in range(n+1):
        r=n-q
        residual=max(0,target-q*L)
        if residual > r*(k-1):
            continue
        checked+=1
        if r == 0:
            a=s=0
            volume=1
        else:
            a,s=divmod(residual,r)
            volume=sizes[a]**(r-s)
            if s:
                volume*=sizes[a+1]**s
        # Retain the largest maximizing q. Equal volumes may admit other profiles.
        candidate=(q,r,a,s,volume)
        if best is None or volume >= best[4]:
            best=candidate
    q,r,a,s,volume=best
    profile=(L,)*q+(a+1,)*s+(a,)*(r-s)
    assert len(profile)==n and sum(profile)>=target
    return profile,volume,checked


def candidates(w,k,b,n,target):
    """Return all feasible full-count cases for transparent validation."""
    L=b+k
    out=[]
    for q in range(n+1):
        r=n-q; residual=max(0,target-q*L)
        if residual>r*(k-1):continue
        a,s=divmod(residual,r) if r else (0,0)
        volume=comb(w-a,k-a)**(r-s) if r else 1
        if s:volume*=comb(w-a-1,k-a-1)**s
        out.append(dict(full=q,remaining=r,residual=residual,low=a,high_count=s,volume=volume))
    return out
