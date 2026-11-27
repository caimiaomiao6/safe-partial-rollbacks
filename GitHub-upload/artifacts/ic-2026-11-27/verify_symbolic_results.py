"""Check saved instances, bounds and witnesses, without trusting recorded outputs.

  python verify_symbolic_results.py [symbolic-results/results.json]
Requires the pinned z3-solver package; timing values are observations, not tests.
"""
from pathlib import Path
from statistics import median
import hashlib
import json
import sys
from symbolic_rollback import Graph, symbolic_bounds, literal_bounds, unsafe_witness
from run_symbolic_experiments import observation_case, small_audit, SEED

def satisfies(graph, clauses, state):
    return (all(b not in state or a in state for a,b in graph.edges)
            and all(any((abs(l)-1 in state)==(l>0) for l in c) for c in clauses))

def main(path):
    raw=json.loads(path.read_text(encoding='utf-8'))
    base=Path(__file__).resolve().parent
    assert raw['small_audit']==small_audit()
    files=sorted((base/'workflow-graphs').glob('*.json'))
    graph_info={}
    for i,file in enumerate(files):
        doc=json.loads(file.read_text(encoding='utf-8'))
        graph_info[doc['name']]=(i,file,doc,Graph(len(doc['task_ids']),doc['edges']))
    seen=set()
    for row in raw['cases']:
        gi,file,doc,graph=graph_info[row['graph']]
        assert hashlib.sha256(file.read_bytes()).hexdigest()==row['derived_graph_sha256']
        assert row['source_commit']==doc['source_commit']
        ci=[(f,r) for f in (.25,.5,.75) for r in (.25,.5,.75)].index((row['checkpoint_fraction'],row['observation_fraction']))
        assert row['seed']==SEED+gi*100+ci
        key=(row['graph'],ci,row['mode'])
        assert key not in seen
        seen.add(key)
        state,pos,neg,units,corr,cnf=observation_case(graph,row['checkpoint_fraction'],row['observation_fraction'],row['seed'])
        clauses={'literal':units,'correlated':corr,'clausal':cnf}[row['mode']]
        assert clauses==row['clauses'] and sorted(state)==row['actual_checkpoint']
        assert satisfies(graph,clauses,state)
        lo,up,cert,calls=symbolic_bounds(graph,clauses)
        assert (sorted(lo),sorted(up),sorted(cert),calls)==(row['lower'],row['upper'],row['certificate'],row['symbolic_calls'])
        assert row['commands']==graph.sequence(cert)
        assert graph.simulate(state,row['commands'])
        assert unsafe_witness(graph,clauses,cert) is None
        witness=unsafe_witness(graph,clauses,lo)
        assert (witness is not None)==row['intersection_unsafe']
        if row['intersection_unsafe']:
            saved=set(row['intersection_counterexample'])
            assert satisfies(graph,clauses,saved)
            assert not graph.simulate(saved,graph.sequence(lo))
        else:
            assert row['intersection_counterexample'] is None
        if row['mode']=='literal':
            assert literal_bounds(graph,pos,neg)==(lo,up,cert)
        assert len(row['symbolic_seconds'])==raw['repetitions']
        assert median(row['symbolic_seconds'])==row['symbolic_median_seconds']
    assert len(seen)==len(files)*9*3==raw['summary']['cases']
    assert sum(r['intersection_unsafe'] for r in raw['cases'])==raw['summary']['unsafe_intersections']
    print(f'Checked {len(seen)} regenerated instances, exact bounds, command safety and saved counterexamples.')
    print('Small truth-table and complete-word checks reproduced:',raw['small_audit'])

if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path('symbolic-results/results.json'))
