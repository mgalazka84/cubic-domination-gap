"""Verify the finite fragment and construct the explicit cubic graph family.

Python 3.10+ and its standard library suffice. The ordered signed triples
come from Appendix A of K. Afrasyab, arXiv:2609.10783, using the previously
released TxGraffiti example (Zenodo record 21852504). See README.md.
"""
import argparse
import json
from pathlib import Path
from functools import lru_cache
from itertools import combinations

CLAUSES = (
    (1, 9, -11), (-4, -10, -13), (1, -9, -14), (2, 6, 14),
    (-5, -6, 15), (2, -3, 15), (3, 5, -9), (-6, -12, -15),
    (-1, 5, -11), (4, -7, -15), (-2, 8, -12), (3, 9, 11),
    (-4, -8, 10), (7, -8, 13), (4, 7, -13), (-2, -7, 14),
    (-3, 11, -14), (8, 10, 12), (-10, 12, 13), (-1, -5, 6),
)
HUB = 33
LOW = {0, 2, 5, 6, 8, 10, 12, 14, 17, 18, 20, 23, 24, 26, 29}
HIGH = {1, 3, 4, 5, 6, 8, 11, 13, 15, 16, 18, 20, 22, 24, 27, 28}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def add_edge(graph, u, v):
    graph[u].add(v)
    graph[v].add(u)


def base_graph():
    graph = [set() for _ in range(50)]
    for j in range(15):
        add_edge(graph, 2 * j, 2 * j + 1)
    for i, clause in enumerate(CLAUSES):
        for literal in clause:
            vertex = 2 * (abs(literal) - 1) + int(literal > 0)
            add_edge(graph, vertex, 30 + i)
    return graph


def check_three_connectivity(graph):
    vertices = set(range(len(graph)))
    for u, v in combinations(vertices, 2):
        remaining = vertices - {u, v}
        start = next(iter(remaining))
        reached = {start}
        pending = [start]
        while pending:
            new = (graph[pending.pop()] & remaining) - reached
            pending.extend(new)
            reached.update(new)
        check(reached == remaining, f"Disconnecting pair {(u, v)}")


def closed_union(graph, selected):
    covered = set(selected)
    for vertex in selected:
        covered.update(graph[vertex])
    return covered


def mask(vertices):
    return sum(1 << v for v in vertices)


def can_cover_core(graph, core, forced, budget):
    """Can at most 'budget' vertices, including 'forced', cover 'core'?"""
    available = set(range(len(graph))) - forced - {HUB}
    remaining = mask(core - closed_union(graph, forced))
    covering = {v: mask((graph[v] | {v}) & core) for v in available}
    choices = {u: tuple(sorted((graph[u] | {u}) & available)) for u in core}
    # The order affects running time only. Each uncovered vertex must be
    # covered by at least one of its listed choices.
    rows = sorted(core, key=lambda u: (len(choices[u]), u))
    requirements = [(1 << u, mask(choices[u]), choices[u]) for u in rows]

    @lru_cache(maxsize=None)
    def feasible(uncovered, left):
        if not uncovered:
            return True
        if left <= 0 or uncovered.bit_count() > 4 * left:
            return False
        # Rows whose available dominators are pairwise disjoint must each
        # consume a different vertex. Any greedy such packing is valid.
        used = 0
        packing = 0
        branch = None
        for row, candidates, labels in requirements:
            if not (uncovered & row):
                continue
            if branch is None:
                branch = labels
            if not (used & candidates):
                used |= candidates
                packing += 1
                if not candidates or packing > left:
                    return False
        return any(feasible(uncovered & ~covering[v], left - 1) for v in branch)

    result = feasible(remaining, budget - len(forced))
    visits = feasible.cache_info().misses
    label = "none" if not forced else str(next(iter(forced)))
    print(f"forced={label:>4}, budget={budget}, states={visits}, feasible={result}")
    feasible.cache_clear()
    return result


def check_fragment(graph):
    fragment = set(range(50)) - {HUB}
    ports = graph[HUB]
    core = fragment - ports
    check(ports == {3, 11, 27} and len(core) == 46, "Unexpected fragment")
    for chosen, size, selected_ports in [(LOW, 15, set()), (HIGH, 16, ports)]:
        check(chosen <= fragment and len(chosen) == size, "Witness size")
        check(chosen & ports == selected_ports, "Witness terminal set")
        check(fragment <= closed_union(graph, chosen), "Witness coverage")
    check(not can_cover_core(graph, core, set(), 14), "A 14-set covers the core")
    for port in sorted(ports):
        check(not can_cover_core(graph, core, {port}, 15),
              f"A 15-set covers the core and uses terminal {port}")
    print("The 15- and 16-vertex witnesses dominate the entire fragment.")


def family(t):
    """Return the cyclic G_t, an optimal dominating set and an efficient matching."""
    if t < 3:
        raise ValueError("The cyclic construction requires t >= 3.")
    base = base_graph()
    graph = [set() for _ in range(50 * t)]
    ports = sorted(base[HUB])
    triples = range(0, t, 3)
    matching = []
    dominating = set()
    for i in range(t):
        offset = 50 * i
        for u, neighbours in enumerate(base):
            for v in neighbours:
                if u < v and HUB not in (u, v):
                    add_edge(graph, offset + u, offset + v)
        for port, step in zip(ports, (-1, 0, 1)):
            add_edge(graph, offset + port, 50 * ((i + step) % t) + HUB)
        matching.extend((offset + 2*j, offset + 2*j + 1) for j in range(15))
        witness = HIGH if i in triples else LOW
        dominating.update(offset + u for u in witness)
    return graph, dominating, matching


def check_efficient_matching(graph, matching):
    partners = {}
    for u, v in matching:
        check(u != v and v in graph[u], "Missing matching edge")
        check(u not in partners and v not in partners, "Matching edges meet")
        partners[u] = v
        partners[v] = u
    for u, neighbours in enumerate(graph):
        for v in neighbours:
            if u < v and partners.get(u) != v:
                check((u in partners) != (v in partners),
                      "An edge outside the matching must have one matched endpoint")


def verify_family(t, *, verify_connectivity=False):
    graph, dominating, matching = family(t)
    vertices = set(range(len(graph)))
    check(all(len(row) == 3 for row in graph), "Family graph is not cubic")
    check(len(matching) == 15*t, "Matching size")
    check_efficient_matching(graph, matching)
    check(len(dominating) == 15*t + (t+2)//3, "Domination witness size")
    check(closed_union(graph, dominating) == vertices, "Domination witness coverage")
    if verify_connectivity:
        check_three_connectivity(graph)
    print(f"t={t}: n={len(graph)}, gamma_e={len(matching)}, gamma={len(dominating)}")
    return graph, dominating, matching


def check_zero_threshold_block():
    """Subdivide the cube and pair its subdivision vertices as in the proof."""
    graph = [set() for _ in range(20)]
    for i in range(6):
        rim = 8 + i
        spoke = 14 + i
        add_edge(graph, i, rim)
        add_edge(graph, rim, (i + 1) % 6)
        add_edge(graph, i, spoke)
        add_edge(graph, spoke, 6 + i % 2)
    matching = [(v, v + 1) for v in range(8, 20, 2)]
    for u, v in matching:
        add_edge(graph, u, v)
    check(all(len(neighbours) == 3 for neighbours in graph), "Block is not cubic")
    check_efficient_matching(graph, matching)
    chosen = {6, 7, 8, 10, 12}
    check(closed_union(graph, chosen) == set(range(20)), "Block witness coverage")
    check(4 * len(chosen) == len(graph), "Vertex counting lower bound")
    check(5 * len(matching) == 3 * len(graph) // 2, "Edge counting lower bound")
    print("Zero-threshold block: n=20, gamma=5, gamma_e=6")


def export_example(t, output):
    graph, dominating, matching = verify_family(t)
    contents = {
        "t": t,
        "order": len(graph),
        "vertices": list(range(len(graph))),
        "edges": [[u, v] for u, row in enumerate(graph) for v in sorted(row) if u < v],
        "dominating_set": sorted(dominating),
        "maximal_matching": matching,
    }
    output.write_text(json.dumps(contents, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=int, metavar="T",
                        help="generate the graph on 50*T vertices, T >= 3")
    parser.add_argument("--output", type=Path, help="output JSON path for --export")
    args = parser.parse_args()
    if args.export is not None or args.output is not None:
        if args.export is None or args.export < 3 or args.output is None:
            parser.error("--export T needs T >= 3 and --output PATH")
        export_example(args.export, args.output)
        return
    base = base_graph()
    check(all(len(row) == 3 for row in base), "Base graph is not cubic")
    check_three_connectivity(base)
    print("Base graph connected after each of 1225 two-vertex deletions.")
    check_fragment(base)
    for t in (3, 4, 5, 6):
        verify_family(t, verify_connectivity=(t == 3))
    check_zero_threshold_block()


if __name__ == "__main__":
    main()
