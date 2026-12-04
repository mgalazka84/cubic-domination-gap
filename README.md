# Encoding exact cover in the gap between domination and edge domination in cubic graphs

Reproducibility material for the manuscript by Marek Gałązka and Hanna Wdowicka. Two exact integer searches check the finite lemma used in the proof. The first takes closed neighbourhoods as input. The second partitions the search by the selected clause vertices. Both run with Python 3.10 or later using only the standard library.

## Reproduce the verification

From this directory run

```sh
python verify_cubic_domination_gap.py
python check_by_clauses.py
```

The expected outputs are [graph_results.txt](graph_results.txt) and [clause_results.txt](clause_results.txt). Each program exits with an error if a forbidden solution is found. The first also checks the two dominating sets, all 1,225 two-vertex deletions of the base graph and the constructed examples. The second checks all 524,288 choices of clause vertices in each of four cases. Forcing a literal means that it counts toward the stated budget.

## Finite lemma

Delete clause vertex 33 from the 50-vertex base graph. Its three neighbours have labels 3, 11 and 27. The other 46 vertices in the fragment are called internal. Every set in the fragment dominating the internal vertices has size at least 15. If it contains any terminal, it has size at least 16. The two displayed witnesses in the first script dominate all 49 vertices. The size-15 witness uses no terminal, and the size-16 witness uses all three.

## Generate a graph

```sh
python verify_cubic_domination_gap.py --export 3 --output G_t3.json
```

Replace 3 by any integer `t >= 3`. Output contains a sorted edge list, a minimum dominating set and a minimum maximal matching. An edge is an unordered pair of integer vertex labels. The base labels are 0 through 49. In copy `i` the local label `v` becomes `50*i + v`. The external vertex `y_i` uses label `50*i + 33`. The ordered terminals of copy `i` attach to `y_(i-1)`, `y_i` and `y_(i+1)`, respectively, with subscripts modulo `t`.

The included [150-vertex example](example_t3.json) is the instance `t = 3`. The manuscript denotes the cyclic graph with these fixed attachments by `G_t`. The manuscript proves edge domination number `15*t` and domination number `15*t + ceil(t/3)` for the whole family. The finite examples check the constructions of witnesses. The matching lower bound and the passage to every value of `t` are proved in the manuscript.

## The two exact cover examples

The final figure uses two families of triples on the elements 1 through 6. Each element occurs three times.

| Instance | Triples in row order | Minimum cover |
| --- | --- | --- |
| Exact cover | 123, 125, 156, 246, 345, 346 | Rows 2 and 6 partition the universe. |
| No exact cover | 123, 124, 156, 256, 345, 346 | Every two rows intersect. Rows 1, 2 and 3 cover all six elements. |

Here 125 denotes the set {1, 2, 5}. The covering formula gives cubic graphs on 300 vertices with edge domination number 90 in both cases and domination numbers 92 and 93, respectively.

## Data provenance

The original labelled graph is the TxGraffiti example in *TxGraffiti Conjecture 15/3 resolution*, release contributors, version 4.0.0-rc1, 2026. The release identifies its data as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Original release](https://doi.org/10.5281/zenodo.21852504).

The ordered signed triples and vertex numbering are as in Appendix A of Koyar Afrasyab, *A 50-Vertex Cubic Counterexample to the Domination-versus-Edge-Domination Conjecture* (2026). The present construction deletes the fourth clause and reconnects copies through the neighbours of that clause. [Preprint](https://arxiv.org/abs/2609.10783).
