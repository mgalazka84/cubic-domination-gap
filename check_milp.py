"""Optional SciPy/HiGHS cross-check of domination by binary linear optimization."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from verify_cubic_domination_gap import CLAUSES


def incidence_edges():
    edges = [(2*j, 2*j + 1) for j in range(15)]
    for h, triple in enumerate(CLAUSES):
        for signed in triple:
            index = 2 * abs(signed) - (1 if signed > 0 else 2)
            edges.append((30 + h, index))
    return edges


def optimum(label, vertices, edges, targets, expected, forced=None):
    vertices = sorted(vertices)
    column = {v: i for i, v in enumerate(vertices)}
    neighbourhoods = {v: {v} for v in vertices}
    for u, v in edges:
        if u in column and v in column:
            neighbourhoods[u].add(v)
            neighbourhoods[v].add(u)
    rows = sorted(targets)
    coverage = np.zeros((len(rows), len(vertices)))
    for i, v in enumerate(rows):
        for u in neighbourhoods[v]:
            coverage[i, column[u]] = 1
    lower = np.zeros(len(vertices))
    if forced is not None:
        lower[column[forced]] = 1
    ones = np.ones(len(vertices))
    result = milp(ones, integrality=np.ones(len(vertices), dtype=int),
                  bounds=Bounds(lower, ones),
                  constraints=LinearConstraint(csc_matrix(coverage), 1, np.inf),
                  options={"mip_rel_gap": 0.0})
    if result.status != 0:
        raise RuntimeError(f"{label}: {result.message}")
    witness = {v for i, v in enumerate(vertices) if result.x[i] > 0.5}
    if (len(witness) != expected or abs(result.mip_dual_bound - expected) > 1e-6
            or (forced is not None and forced not in witness)
            or any(neighbourhoods[v].isdisjoint(witness) for v in rows)):
        raise AssertionError(f"{label}: solver bound or witness mismatch")
    print(f"{label}: optimum={len(witness)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-g3", action="store_true", help="also solve the 150-vertex instance")
    args = parser.parse_args()
    base = set(range(50))
    edges = incidence_edges()
    optimum("H", base, edges, base, 16)
    fragment = base - {33}
    terminals = {3, 11, 27}
    core = fragment - terminals
    optimum("F, internal targets", fragment, edges, core, 15)
    for terminal in sorted(terminals):
        optimum(f"F, terminal {terminal} forced", fragment, edges, core, 16, terminal)
    if args.include_g3:
        example = json.loads(Path(__file__).with_name("example_t3.json").read_text(encoding="utf-8"))
        optimum("G_3", example['vertices'], example['edges'], example['vertices'], 46)


if __name__ == "__main__":
    main()
