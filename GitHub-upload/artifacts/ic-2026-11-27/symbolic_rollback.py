"""Exact rollback decoding from Boolean cells and literal observations.

Requires z3-solver==4.15.4.0 for symbolic operations. Graph-only routines use
the Python standard library. Variables 1..v identify event occurrences;
clauses are lists of signed, nonzero variable identifiers. Edges (u,v) use
zero-based identifiers and mean that u is a prerequisite of v.
"""
from collections import deque
from dataclasses import dataclass
from itertools import product
from time import perf_counter
import z3


@dataclass
class Graph:
    v: int
    edges: tuple

    def __post_init__(self):
        self.pred = [[] for _ in range(self.v)]
        self.succ = [[] for _ in range(self.v)]
        self.edges = tuple(sorted(set(tuple(e) for e in self.edges)))
        for a, b in self.edges:
            if not 0 <= a < self.v or not 0 <= b < self.v or a == b:
                raise ValueError('Invalid dependency edge')
            self.pred[b].append(a)
            self.succ[a].append(b)
        indeg = list(map(len, self.pred))
        todo = deque(i for i,d in enumerate(indeg) if d == 0)
        self.topo = []
        while todo:
            a = todo.popleft()
            self.topo.append(a)
            for b in self.succ[a]:
                indeg[b] -= 1
                if indeg[b] == 0:
                    todo.append(b)
        if len(self.topo) != self.v:
            raise ValueError('The dependency graph must be acyclic')

    def closure(self, events, down=True):
        seen = set(events)
        todo = list(seen)
        adj = self.pred if down else self.succ
        while todo:
            for other in adj[todo.pop()]:
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        return seen

    def certificate(self, lower, upper):
        if not set(lower) <= set(upper):
            raise ValueError('Inconsistent bounds')
        return set(lower) - self.closure(set(upper)-set(lower))

    def sequence(self, cert):
        return [e for e in reversed(self.topo) if e in cert]

    def simulate(self, state, sequence):
        state = set(state)
        for e in sequence:
            if e not in state or any(s in state for s in self.succ[e]):
                return False
            state.remove(e)
        return True


def literal_bounds(graph, positive, negative):
    """All ideals satisfying positive/negative observations, no extra clauses."""
    lower = graph.closure(positive)
    upper = set(range(graph.v))-graph.closure(negative, down=False)
    if not lower <= upper:
        raise ValueError('Empty checkpoint cell')
    return lower, upper, graph.certificate(lower, upper)


def make_solver(graph, clauses, timeout_ms=30000):
    variables = [z3.Bool(f'e{i}') for i in range(graph.v)]
    solver = z3.Solver()
    solver.set(timeout=timeout_ms, random_seed=0)
    solver.add([z3.Implies(variables[b], variables[a]) for a,b in graph.edges])
    for clause in clauses:
        if any(lit == 0 or abs(lit) > graph.v for lit in clause):
            raise ValueError('Invalid literal')
        solver.add(z3.Or([variables[lit-1] if lit > 0 else z3.Not(variables[-lit-1]) for lit in clause]))
    return solver, variables


def checked(solver, *assumptions):
    result = solver.check(*assumptions)
    if result == z3.unknown:
        raise TimeoutError(solver.reason_unknown())
    return result


def symbolic_bounds(graph, clauses, timeout_ms=30000):
    """One feasibility query and one opposite-value query per variable."""
    solver, variables = make_solver(graph, clauses, timeout_ms)
    if checked(solver) != z3.sat:
        raise ValueError('Empty checkpoint cell')
    initial = solver.model()
    truth = [z3.is_true(initial.eval(e, model_completion=True)) for e in variables]
    lower, upper = set(), set()
    for i, e in enumerate(variables):
        if truth[i]:
            upper.add(i)
            if checked(solver, z3.Not(e)) == z3.unsat:
                lower.add(i)
        elif checked(solver, e) == z3.sat:
            upper.add(i)
    cert = graph.certificate(lower, upper)
    return lower, upper, cert, graph.v+1


def unsafe_witness(graph, clauses, cert):
    """Separate existential safety check using only edge-boundary violations."""
    solver, variables = make_solver(graph, clauses)
    bad = [z3.Not(variables[e]) for e in cert]
    bad += [variables[b] for a,b in graph.edges if a in cert and b not in cert]
    solver.add(z3.Or(bad))
    if checked(solver) == z3.unsat:
        return None
    model = solver.model()
    return {i for i,e in enumerate(variables) if z3.is_true(model.eval(e,model_completion=True))}


def enumerate_models(graph, clauses, cap=256, seconds=1.0):
    """AllSAT baseline. A capped result is INCOMPLETE and never authorizes undo."""
    start = perf_counter()
    solver, variables = make_solver(graph, clauses, max(1,int(seconds*1000)))
    states = []
    while True:
        remaining = seconds-(perf_counter()-start)
        if remaining <= 0:
            return states, False, 'time_limit', perf_counter()-start
        solver.set(timeout=max(1,int(remaining*1000)))
        result = solver.check()
        if result == z3.unsat:
            return states, True, 'complete', perf_counter()-start
        if result == z3.unknown:
            return states, False, 'solver_unknown', perf_counter()-start
        if len(states) == cap:
            return states, False, 'model_limit', perf_counter()-start
        m = solver.model()
        state = {i for i,e in enumerate(variables) if z3.is_true(m.eval(e,model_completion=True))}
        states.append(state)
        solver.add(z3.Or([z3.Not(e) if i in state else e for i,e in enumerate(variables)]))


def exhaustive_states(graph, clauses):
    """Independent truth-table oracle, without calling an SMT solver."""
    states = []
    for mask in range(1 << graph.v):
        if any((mask >> b)&1 and not ((mask >> a)&1) for a,b in graph.edges):
            continue
        if not all(any(bool((mask>>(abs(l)-1))&1) == (l>0) for l in c) for c in clauses):
            continue
        states.append({i for i in range(graph.v) if (mask>>i)&1})
    return states


def explicit_bounds(graph, states):
    if not states:
        raise ValueError('Empty checkpoint cell')
    lower = set.intersection(*(set(s) for s in states))
    upper = set.union(*(set(s) for s in states))
    return lower, upper, graph.certificate(lower, upper)


def all_words(graph, state):
    """Small-instance oracle for the complete prefix-closed command language."""
    state = frozenset(state)
    words = {()}
    for e in state:
        if not any(s in state for s in graph.succ[e]):
            for suffix in all_words(graph, state-{e}):
                words.add((e,)+suffix)
    return words
