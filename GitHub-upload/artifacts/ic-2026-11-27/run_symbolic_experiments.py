"""Reproduce symbolic-decoder experiments; see README-symbolic.txt.

  python run_symbolic_experiments.py --out symbolic-results
No network access is required. Uses deposited, attributed workflow DAGs.
"""
from pathlib import Path
from statistics import median
from time import perf_counter
import argparse
import hashlib
import json
import platform
import random
import sys
import z3
from symbolic_rollback import (Graph, literal_bounds, symbolic_bounds,
    unsafe_witness, enumerate_models, exhaustive_states, explicit_bounds, all_words)

SEED = 20261123


def random_ideal(graph, fraction, rng):
    indeg = list(map(len,graph.pred))
    ready = [i for i,d in enumerate(indeg) if d == 0]
    state = set()
    target = int(graph.v*fraction)
    while len(state) < target:
        e = ready.pop(rng.randrange(len(ready)))
        state.add(e)
        for b in graph.succ[e]:
            indeg[b] -= 1
            if indeg[b] == 0:
                ready.append(b)
    return state


def observation_case(graph, fraction, retention, seed):
    rng = random.Random(seed)
    state = random_ideal(graph,fraction,rng)
    observed = set(rng.sample(range(graph.v),max(1,int(retention*graph.v))))
    positive, negative = observed & state, observed-state
    units = [[e+1] if e in state else [-(e+1)] for e in sorted(observed)]
    unknown = sorted(set(range(graph.v))-observed)
    rng.shuffle(unknown)
    extra = []
    # Correlate unknown variables by witnessed equality/inequality constraints.
    # Both clauses are included; the planted checkpoint always remains a model.
    for a,b in zip(unknown[::2][:8],unknown[1::2][:8]):
        if (a in state) == (b in state):
            extra += [[-(a+1),b+1],[a+1,-(b+1)]]
        else:
            extra += [[a+1,b+1],[-(a+1),-(b+1)]]
    # A separate general-CNF workload has planted, three-variable clauses.
    # These are generated observations, not facts extracted from the traces.
    triples = []
    if len(unknown) >= 3:
        for _ in range(2*len(unknown)):
            variables = rng.sample(unknown,3)
            clause = [rng.choice((-1,1))*(e+1) for e in variables]
            if not any((abs(l)-1 in state) == (l>0) for l in clause):
                clause[0] = -clause[0]
            triples.append(clause)
    return state, positive, negative, units, units+extra, units+triples


def small_audit():
    rng = random.Random(SEED)
    cases = rejected = residuals = words_checked = unsafe = 0
    for v in range(1,7):
        for gid in range(8):
            graph = Graph(v,[(a,b) for a in range(v) for b in range(a+1,v) if rng.random()<.25])
            for _ in range(12):
                clauses = [[rng.choice((-1,1))*(rng.randrange(v)+1) for _ in range(rng.randrange(1,4))]
                           for _ in range(rng.randrange(0,8))]
                states = exhaustive_states(graph,clauses)
                if not states:
                    try:
                        symbolic_bounds(graph,clauses)
                    except ValueError:
                        rejected += 1
                    else:
                        raise AssertionError('Inconsistent input was accepted')
                    continue
                lo,up,cert = explicit_bounds(graph,states)
                slo,sup,scert,calls = symbolic_bounds(graph,clauses)
                assert (slo,sup,scert) == (lo,up,cert)
                assert calls == v+1
                assert unsafe_witness(graph,clauses,cert) is None
                unsafe += int(unsafe_witness(graph,clauses,lo) is not None)
                hull = [s for s in exhaustive_states(graph,[]) if lo <= s <= up]
                assert explicit_bounds(graph,hull)[2] == cert
                seq = graph.sequence(cert)
                for length in range(len(seq)+1):
                    removed = set(seq[:length])
                    after = [s-removed for s in states]
                    assert explicit_bounds(graph,after)[2] == cert-removed
                    assert all(graph.simulate(s,seq[:length]) for s in states)
                    residuals += 1
                if v <= 5:
                    common = set.intersection(*(all_words(graph,s) for s in states))
                    assert common == all_words(graph,cert)
                    assert set.intersection(*(all_words(graph,s) for s in hull)) == common
                    words_checked += len(common)
                cases += 1
    return dict(nonempty_cells=cases,empty_cells_rejected=rejected,residual_prefix_checks=residuals,
                common_words_checked=words_checked,intersection_ablation_unsafe_cells=unsafe)


def run(out, repetitions=3, enum_cap=256, enum_seconds=1.0):
    out.mkdir(parents=True,exist_ok=True)
    raw = dict(format='symbolic-rollback-results-v1', seed=SEED,
               python=platform.python_version(),z3=z3.get_version_string(),platform=platform.platform(),
               processor=platform.processor(),repetitions=repetitions,
               enumeration_model_cap=enum_cap,enumeration_seconds=enum_seconds,
               symbolic_per_query_timeout_ms=30000,
               timing='Includes formula construction, solving and K construction; excludes JSON loading and validation. Three repeats are of the same instance, not independent scientific samples.',
               small_audit=small_audit(),cases=[])
    print('Small exhaustive audit:',raw['small_audit'],flush=True)
    files = sorted((Path(__file__).parent/'workflow-graphs').glob('*.json'))
    for gi,file in enumerate(files):
        doc = json.loads(file.read_text(encoding='utf-8'))
        graph = Graph(len(doc['task_ids']),doc['edges'])
        for ci,(fraction,retention) in enumerate((f,r) for f in (.25,.5,.75) for r in (.25,.5,.75)):
            seed = SEED+gi*100+ci
            state,pos,neg,units,correlated,clausal = observation_case(graph,fraction,retention,seed)
            for mode,clauses in [('literal',units),('correlated',correlated),('clausal',clausal)]:
                samples=[]
                for _ in range(repetitions):
                    start = perf_counter()
                    lo,up,cert,calls = symbolic_bounds(graph,clauses)
                    samples.append(perf_counter()-start)
                assert unsafe_witness(graph,clauses,cert) is None
                assert graph.simulate(state,graph.sequence(cert))
                witness = unsafe_witness(graph,clauses,lo)
                if witness is not None:
                    assert not graph.simulate(witness,graph.sequence(lo))
                linear_samples=[]
                if mode == 'literal':
                    for _ in range(repetitions):
                        start=perf_counter()
                        llo,lup,lcert = literal_bounds(graph,pos,neg)
                        linear_samples.append(perf_counter()-start)
                    assert (lo,up,cert) == (llo,lup,lcert)
                states,complete,status,seconds = enumerate_models(graph,clauses,enum_cap,enum_seconds)
                if complete:
                    assert explicit_bounds(graph,states) == (lo,up,cert)
                row = dict(graph=doc['name'],family=doc['family'],v=graph.v,edges=len(graph.edges),
                           source_commit=doc['source_commit'],derived_graph_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                           checkpoint_fraction=fraction,observation_fraction=retention,seed=seed,mode=mode,
                           clauses=clauses,actual_checkpoint=sorted(state),lower=sorted(lo),upper=sorted(up),
                           certificate=sorted(cert),commands=graph.sequence(cert),symbolic_calls=calls,
                           symbolic_seconds=samples,symbolic_median_seconds=median(samples),
                           literal_seconds=linear_samples,literal_median_seconds=median(linear_samples) if linear_samples else None,
                           intersection_unsafe=witness is not None,
                           intersection_counterexample=sorted(witness) if witness is not None else None,
                           enumerated_models=len(states),enumeration_complete=complete,
                           enumeration_status=status,enumeration_seconds=seconds)
                raw['cases'].append(row)
            print(doc['name'],ci+1,'/ 9',flush=True)
            (out/'results.json').write_text(json.dumps(raw,indent=2),encoding='utf-8')
    raw['summary'] = dict(cases=len(raw['cases']),public_graphs=len(files),families=len({r['family'] for r in raw['cases']}),
                          max_events=max(r['v'] for r in raw['cases']),
                          complete_enumerations=sum(r['enumeration_complete'] for r in raw['cases']),
                          unsafe_intersections=sum(r['intersection_unsafe'] for r in raw['cases']),
                          positive_depth_cases=sum(bool(r['certificate']) for r in raw['cases']),
                          max_symbolic_median_seconds=max(r['symbolic_median_seconds'] for r in raw['cases']))
    (out/'results.json').write_text(json.dumps(raw,indent=2),encoding='utf-8')
    print(json.dumps(raw['summary'],indent=2),flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=Path('symbolic-results'))
    p.add_argument('--repetitions',type=int,default=3)
    p.add_argument('--enum-cap',type=int,default=256)
    p.add_argument('--enum-seconds',type=float,default=1.0)
    args=p.parse_args()
    run(args.out,args.repetitions,args.enum_cap,args.enum_seconds)
