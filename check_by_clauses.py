"""Exact check by enumerating the selected clause vertices of the fragment.

This implementation shares only the published list of input triples with
the graph search. It uses no graph construction, graph traversal or solver.
"""
from functools import lru_cache

from verify_cubic_domination_gap import CLAUSES


def literal_label(literal):
    return 2 * (abs(literal) - 1) + int(literal > 0)


def prepare():
    # Keep the original order, omitting c4. Each bit is one surviving clause.
    surviving = [clause for index, clause in enumerate(CLAUSES) if index != 3]
    clause_literals = [tuple(literal_label(z) for z in clause) for clause in surviving]
    occurrences = [0] * 30
    for index, labels in enumerate(clause_literals):
        for v in labels:
            occurrences[v] |= 1 << index
    ports = {literal_label(z) for z in CLAUSES[3]}
    return clause_literals, occurrences, ports


def check_bounds():
    clauses, occurrences, ports = prepare()
    all_clauses = (1 << len(clauses)) - 1
    # Requirements 0..18 represent clauses. Requirements 19..33 represent
    # variable pairs that must contribute at least one selected literal.
    pair_offset = len(clauses)
    choices = list(clauses) + [(2*j, 2*j+1) for j in range(15)]
    covers = [occurrences[v] | (1 << (pair_offset + v//2)) for v in range(30)]
    cases = [(None, 14)] + [(port, 15) for port in sorted(ports)]
    counts = {port: [0, 0] for port, _ in cases}

    @lru_cache(maxsize=200000)
    def coverable(requirements, budget):
        if not requirements:
            return True
        if budget <= 0 or requirements.bit_count() > 3 * budget:
            return False
        # Branch on the first required pair (two choices), then on a clause.
        pending_pairs = requirements >> pair_offset
        if pending_pairs:
            row = pair_offset + (pending_pairs & -pending_pairs).bit_length() - 1
        else:
            row = (requirements & -requirements).bit_length() - 1
        return any(coverable(requirements & ~covers[v], budget-1) for v in choices[row])

    for selected_clauses in range(all_clauses+1):
        clause_count = selected_clauses.bit_count()
        if clause_count > 15:
            continue
        required_pairs = 0
        for v in range(30):
            if v not in ports and not (occurrences[v] & selected_clauses):
                required_pairs |= 1 << (v//2)
        original = (all_clauses ^ selected_clauses) | (required_pairs << pair_offset)
        for port, limit in cases:
            requirements = original
            budget = limit - clause_count
            if port is not None:
                requirements &= ~covers[port]
                budget -= 1
            clause_min = ((requirements & all_clauses).bit_count() + 1) // 2
            pair_min = (requirements >> pair_offset).bit_count()
            if max(pair_min, clause_min) > budget:
                continue
            counts[port][0] += 1
            if coverable(requirements, budget):
                counts[port][1] += 1
    print(f"Clause subsets per case: {all_clauses+1}")
    for port, budget in cases:
        remaining, feasible = counts[port]
        label = "none" if port is None else str(port)
        print(f"forced={label:>4}, budget={budget}, residual={remaining}, feasible={feasible}")
        if feasible:
            raise AssertionError("A forbidden solution exists")


if __name__ == "__main__":
    check_bounds()
