"""Reproduce the research notes in Network Mathematics with Python 3.10+.

Place this script beside the article's experiments.js and run
python3 research-checks.py. Only the first line of that file is read as data.
Checks are finite and do not establish research priority.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from math import comb, factorial, prod
from itertools import combinations, product, permutations
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Assertions must be enabled. Run without -O.")
with Path(__file__).with_name("experiments.js").open(encoding="utf-8") as _data:
    (club, labels, samples), embedding, *_ = json.loads(
        _data.readline().split("=", 1)[1].strip().rstrip(";"))
V = set(range(34))
E = club[1]
adj = {v: set() for v in V}
for u, v in E:
    adj[u].add(v)
    adj[v].add(u)


def components(vertices, edges):
    left = set(vertices)
    neighbors = {v: set() for v in left}
    for u, v in edges:
        if u in left and v in left:
            neighbors[u].add(v)
            neighbors[v].add(u)
    parts = []
    while left:
        queue = [left.pop()]
        for u in queue:
            for v in neighbors[u] & left:
                queue.append(v)
                left.remove(v)
        parts.append(set(queue))
    return sorted(parts, key=len, reverse=True)


def loss(parts):
    return (sum(map(len, parts))**2 - sum(len(c)**2 for c in parts)) // 2


def check1():
    seq = [sum(max(i, j) == t for i, j in samples[2][1]) for t in range(1, 25)]
    states = {()}
    for r in seq:
        next_states = set()
        for state in states:
            if r == 1:
                next_states.add(tuple(sorted(state + ((1, 1),))))
            for i, (size, high) in enumerate(state):
                if r <= high + 1:
                    changed = state[:i] + ((size + 1, max(high, r)),) + state[i+1:]
                    next_states.add(tuple(sorted(changed)))
        states = next_states
    profiles = {tuple(x for x, _ in state) for state in states}
    counts = {(24**2 - sum(x*x for x in p))//2 for p in profiles}
    assert (len(profiles), len(counts), min(counts), max(counts)) == (1073, 154, 0, 254)
    groups = [(1,2,3,4),(5,8,10),(6,11,12),(7,13,14),(9,16,17),
              (15,18),(19,20),(21,23),(22,24)]
    assert sorted(i for part in groups for i in part) == list(range(1, 25))
    for maximize in (False, True):
        edges, core, parents, sizes = [], {0}, set(), []
        for t, r in enumerate(seq, 1):
            if maximize:
                allowed = {0, *next(p for p in groups if t in p)} & set(range(t))
            elif t > 1 and r == 1:
                sizes.append(len(core))
                allowed = core - parents
            else:
                allowed = core
            clique = next(C for C in combinations(sorted(allowed), r)
                          if all((i, j) in edges for i, j in combinations(C, 2)))
            edges.extend((v, t) for v in clique)
            if r == 1 and t > 1:
                parents.update(clique)
            else:
                core.add(t)
        if not maximize:
            assert sizes == [5, 5, 5, 6, 11, 14, 15, 15]
        damage = [loss(components(set(range(25)) - {v}, edges)) for v in range(25)]
        assert max(damage) == (254 if maximize else 23)
    print("Chapter 1 passed. 1,073 profiles, 154 losses. Worst loss extrema 23 and 254.")


def club_examples():
    for subset, sizes in [((0, 1, 4, 5), [4]*6), ((0, 1, 2, 14), [2]*6+[6]*2)]:
        pairs = [(i, j) for i, j in combinations(subset, 2) if j not in adj[i]]
        dist = Counter(tuple(w.index(i) < w.index(j) for i, j in pairs)
                       for w in permutations(subset))
        assert sorted(dist.values()) == sizes
        assert 6 * sum(v*v for v in sizes) == 24**2
    for v in (5, 6, 30):
        missing = sorted(len(adj[v] - adj[i] - {i}) for i in adj[v])
        assert missing == ([1, 1, 1, 3] if v == 30 else [1, 1, 2, 2])


def check4():
    A, B, C = components(V - {0}, E)
    assert len(A) == 27 and B == {4, 5, 6, 10, 16} and C == {11}
    leaves = {v: next(iter(adj[v] & A)) for v in A if len(adj[v] & A) == 1}
    assert leaves == {12: 3, 17: 1, 21: 1}
    core = A - leaves.keys()
    assert all(len(components(G - {v}, E)) == 1 for G in (core, B) for v in G)
    scores = Counter()
    for L, R in combinations((A, B, C), 2):
        for x, y in product(L, R):
            failures = [loss(components(V - {0, v}, E + [(x, y)])) for v in V - {0}]
            score = max(failures), sum(failures)
            scores[score] += 1
            if x in core and y in B:
                s = Counter(leaves.values())[x]
                assert score == (161 + 26*s - s*(s+1)//2, 1319 - 5*s)
    assert sum(scores.values()) == 167
    efficient = {v: n for v, n in scores.items() if not any(
        u != v and u[0] <= v[0] and u[1] <= v[1] for u in scores)}
    assert efficient == {(161, 1319): 110, (186, 1314): 5, (210, 1309): 5}
    print("Chapter 4 passed. Efficient scores and multiplicities:", efficient)


def check6():
    # Invert the grounded Laplacian by rational Gauss-Jordan elimination.
    n = len(V)-1
    matrix = [[Fraction(len(adj[i]) if i == j else -int(j in adj[i]))
               for j in range(n)] + [Fraction(int(i == j)) for j in range(n)]
              for i in range(n)]
    for i in range(n):
        pivot = matrix[i][i]
        matrix[i] = [x / pivot for x in matrix[i]]
        for j in range(n):
            if j != i and matrix[j][i]:
                factor = matrix[j][i]
                matrix[j] = [x - factor*w for x, w in zip(matrix[j], matrix[i])]
    G = [row[n:] + [Fraction()] for row in matrix] + [[Fraction()] * (n+1)]
    R = [[G[i][i]+G[j][j]-2*G[i][j] for j in range(n+1)] for i in range(n+1)]
    A = {i for i in V if labels[i] == 0}
    B = V - A
    assert len(A) == len(B) == 17
    errors, ties = {}, []
    spectral = [p[0] > 0 for p in embedding]
    assert {i for i in V if spectral[i] != labels[i]} == {2, 8}
    scores = Counter()
    for a, b in product(A, B):
        h = [(R[x][a] + R[a][b] - R[x][b])/(2*R[a][b]) for x in range(n+1)]
        assert h[a] == 0 and h[b] == 1
        assert all(len(adj[i])*h[i] == sum(h[j] for j in adj[i]) for i in V - {a, b})
        err = frozenset(i for i in V if (h[i]*2 > 1) != labels[i])
        errors[a, b] = err
        ties.extend((a, b, i) for i in V if h[i]*2 == 1)
        if spectral[a] == spectral[b]:
            scores["same"] += 1
        else:
            assert not spectral[a] and spectral[b]
            scores[(len(err)>2)-(len(err)<2)] += 1
    assert ties == [(2, 33, 9)]
    assert scores == {"same": 34, -1: 49, 0: 25, 1: 181}
    assert {p for p, e in errors.items() if not e} == {(4, 26), (10, 26), (12, 26)}
    minimal = [errors[p] for p in ((0, 32), (7, 27), (8, 32), (0, 30))]
    assert minimal == [{8}, {30}, A-{8}, B-{30}]
    assert [sum(z <= e for e in errors.values()) for z in minimal] == [172, 108, 2, 4]
    assert all(sum(z <= e for z in minimal) == bool(e) for e in errors.values())
    assert sum(all(set(t) & z for z in minimal) for t in combinations(V, 4)) == 256
    print("Chapter 6 passed. 289 exact solutions, 3 perfect predictions, 256 minimum tests.")

def check_boundary():
    # Specialize the proof to unit resistances, combining the parallel paths.
    for k in range(1, 51):
        R = Fraction(4*k-2, 6*k)
        C = Fraction(1, 2) + Fraction(k-1, k+2)
        def voltage(g):
            return (R*C + g) / (1 + R*C)
        low, high = voltage(0), voltage(Fraction(3, k+2))
        u = [voltage(Fraction(1,2))] + [voltage(Fraction(1,k+2))]*(k-1)
        v = [Fraction(1)] + [voltage(Fraction(2,k+2))]*(k-1)
        assert low/R == sum(z-low for z in u)
        assert k*high == sum(v)
        assert all(2*u[j] == low+v[j] for j in range(k))
        assert all(2*v[j] == high+u[j] for j in range(1,k))
        assert low*2 < 1 < high*2 and all(z*2 > 1 for z in v)
        assert u[0]*2 > 1 and all(z*2 < 1 for z in u[1:])
    print("Chapter 6 passed. Single-error witnesses for cut sizes 1 through 50.")


def _subsets(edges):
    for size in range(len(edges) + 1):
        yield from combinations(edges, size)


def _pieces(edges):
    """Connected edge sets, excluding isolated vertices."""
    remaining = set(edges)
    while remaining:
        start = remaining.pop()
        vertices = set(start)
        piece = {start}
        while True:
            add = {e for e in remaining if vertices.intersection(e)}
            if not add:
                break
            remaining.difference_update(add)
            piece.update(add)
            vertices.update(v for e in add for v in e)
        yield vertices, piece


def _check_collisions(n, edges, ranks):
    # Group permutations by all relative orders on the dependence edges.
    classes = Counter(tuple(rank[i] < rank[j] for i, j in edges) for rank in ranks)
    a = Fraction(2 ** len(edges) * sum(x*x for x in classes.values()), factorial(n)**2)
    max_order = max((len(v) for v, _ in _pieces(edges)), default=1)
    r4 = Fraction(0)
    correction = Fraction(0)
    paths = squares = trees = 0
    for chosen in _subsets(edges):
        pack = 0
        large = 0
        for vertices, part in _pieces(chosen):
            order = len(vertices)
            if order == 3 and len(part) == 2:
                paths += len(chosen) == 2
            elif (order == 4 and len(part) == 4
                  and all(sum(v in e for e in part) == 2 for v in vertices)):
                squares += len(chosen) == 4
            elif order == 5 and len(part) == 4 and not large:
                trees += len(chosen) == 4
                large = 1
                continue
            else:
                break
            pack += 1
        else:
            # The correction allows one tree of order five plus a disjoint packing.
            if large:
                correction += Fraction(1, 225 * 9**pack)
            else:
                r4 += Fraction(1, 9**pack)
    assert correction >= Fraction(trees, 225)
    assert a >= r4 + correction
    assert (a == r4) == (max_order <= 4)
    assert a >= 1 + Fraction(paths, 9)
    assert (a == 1) == (max_order <= 2)
    if n <= 4:
        assert a == 1 + Fraction(paths + squares, 9)
    return a, r4, correction


def check2():
    """Exhaust labeled graphs of orders 1 through 5 and test larger sharp examples."""
    total = 0
    for n in range(1, 6):
        ranks = list(permutations(range(n)))
        for edges in _subsets(tuple(combinations(range(n), 2))):
            _check_collisions(n, edges, ranks)
            total += 1
    # The fork, with an optional triangle on a disjoint alphabet, realizes equality.
    fork = ((0, 1), (1, 2), (1, 3), (2, 4))
    for n, extra in [(5, ()), (8, ((5, 6), (6, 7), (5, 7)))]:
        a, r4, correction = _check_collisions(n, fork + extra, permutations(range(n)))
        assert a - r4 == correction == Fraction(1, 225) * (1 if n == 5 else Fraction(4, 3))
    # On a (2s+1)-vertex hairbrush only the full edge set is too large for R_{2s}.
    for s in range(1, 5):
        edges = [(i-1, i) for i in range(1, s+1)] + [(i, s+i) for i in range(1, s+1)]
        signed_sum = sum((-1)**sum(rank[i] < rank[j] for i, j in edges)
                         for rank in permutations(range(2*s+1)))
        assert abs(signed_sum) == 2**s * factorial(s)
    print(f'Ch. 2: {total} labeled graphs through order 5, fork with and without '
          'a disjoint triangle, and hairbrushes through order 9 passed.')


def _graphs(d, least=1):
    """Integer partitions into component orders before choosing path or cycle."""
    for j in range(least, d+1):
        for tail in _graphs(d-j, j):
            yield (j,) + tail
    if d == 0:
        yield ()


def _types(d):
    """All max-degree-two isomorphism types. +j denotes P_j and -j denotes C_j."""
    # Repeated component sizes must be split into paths and cycles only once.
    def expand(counts):
        if not counts:
            yield ()
            return
        (j, m), *rest = counts
        for cycles in range(m + 1 if j >= 3 else 1):
            for tail in expand(rest):
                yield tuple(sorted((-j,)*cycles + (j,)*(m-cycles) + tail))
    for partition in _graphs(d):
        yield from expand(list(Counter(partition).items()))


def _edges(card):
    start = 0
    for part in card:
        end = start + abs(part)
        yield from ((i, i+1) for i in range(start, end-1))
        if part < 0:
            yield (start, end-1)
        start = end


def _adjacency(d, edges):
    adj = [0]*d
    for i, j in edges:
        adj[i] |= 1 << j
        adj[j] |= 1 << i
    return adj


def _card_type(adj, mask):
    parts = []
    remaining = mask
    while remaining:
        frontier = remaining & -remaining
        n = 0
        cycle = True
        while frontier:
            v = frontier & -frontier
            remaining ^= v
            neighbors = adj[v.bit_length()-1] & mask
            cycle = cycle and neighbors.bit_count() == 2
            frontier = (frontier | neighbors) & remaining
            n += 1
        parts.append(-n if cycle else n)
    return tuple(sorted(parts))


@lru_cache(None)
def _spanning(card):
    """Ordinary spanning subgraph counts, including isolated vertices."""
    n = sum(map(abs, card))
    return Counter(_card_type(_adjacency(n, subset), (1 << n)-1)
                   for subset in _subsets(tuple(_edges(card))))


def _size(card):
    return sum(abs(j) - (j > 0) for j in card)


def check3():
    """Test the two statistics and the disconnected-count argument, order <= 10."""
    total = linear = pairs = 0
    for d in range(1, 11):
        prefixes = {}
        decks = {}
        preceding = {}
        forests = defaultdict(list)
        for graph in _types(d):
            total += 1
            adj = _adjacency(d, _edges(graph))
            by_order = [Counter() for _ in range(d+1)]
            for mask in range(1 << d):
                by_order[mask.bit_count()][_card_type(adj, mask)] += 1
            assert by_order[d] == {graph: 1}
            prefix = ()
            previous = ()
            for k in range(1, d+1):
                deck = tuple(sorted(by_order[k].items()))
                f = Counter()
                ordinary = Counter()
                for card, count in deck:
                    f[_size(card)] += count
                    for subgraph, occurrences in _spanning(card).items():
                        ordinary[subgraph] += count * occurrences
                prefix += ((f[0], f[1]),)
                assert prefixes.setdefault(prefix, deck) == deck
                assert decks.setdefault(deck, prefix) == prefix
                disconnected = {g:c for g,c in ordinary.items() if len(g) > 1}
                path, cycle = ordinary[(k,)], ordinary[(-k,)]
                old_disc, old_path, old_cycle, old_f = preceding.setdefault(
                    (k, previous), (disconnected, path, cycle, f))
                assert old_disc == disconnected
                for j in range(k+1):
                    difference = ((path-old_path)*comb(k-1, j)*(-1)**(k-1-j)
                                  if j < k else 0)
                    difference += (cycle-old_cycle)*comb(k, j)*(-1)**(k-j)
                    assert f[j] - old_f[j] == difference
                previous = deck
            if min(graph) > 0:
                linear += 1
                # Multiply by (1+t) to add the ego vertex.
                independent = [1] + [i for i, _ in prefix] + [0]
                betti = [1] + [a+b for a,b in zip(independent, independent[1:])]
                forests[_size(graph)].append((Counter(graph), betti))
        for h, group in forests.items():
            last = 0
            for (p, b), (other_p, other_b) in combinations(group, 2):
                pairs += 1
                r = next(j for j in range(1, d+1) if p[j] != other_p[j])
                k = next(j for j in range(d+2) if b[j] != other_b[j])
                assert k == r + 2
                assert b[k] - other_b[k] == (-1)**(r+1)*(p[r] - other_p[r])
                last = max(last, k)
            if h >= 2 and d-h >= 2:
                assert last == h//2 + 2
            else:
                assert len(group) == 1
    print(f'Ch. 3: {total} max-degree-two types through order 10, including '
          f'{linear} linear forests and {pairs} fixed-order, fixed-size forest pairs passed.')


def check5():
    """Certify all finite cases by counting real roots over rational intervals."""

    def variations(values):
        signs = [v > 0 for v in values if v]
        return sum(a != b for a, b in zip(signs, signs[1:]))

    def above(poly, a, d):
        # Coefficients in ascending powers. First form d^m p(x/d).
        # Integer Taylor shift by a then gives d^m p((x+a)/d).
        # All roots are real, so Descartes gives an exact count above a/d.
        m = len(poly) - 1
        q = [v * d**(m - i) for i, v in enumerate(poly)]
        for start in range(m):
            for i in range(m - 1, start - 1, -1):
                q[i] += a * q[i + 1]
        return variations(q)

    def ceiling(poly, rank, d):
        # The indicated eigenvalue belongs to ((hi-1)/d, hi/d].
        lo, hi = 0, 3 * (len(poly) - 1) * d
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if above(poly, mid, d) >= rank:
                lo = mid
            else:
                hi = mid
        return hi

    def evaluate(poly, a, d):
        # d^degree times the value at a/d, using homogeneous Horner evaluation.
        v, scale = poly[-1], d
        for coefficient in poly[-2::-1]:
            v = v * a + coefficient * scale
            scale *= d
        return v

    # Independently verify the two trace identities using explicit walks.
    def trace(m, k):
        # Index vertices 0,...,m-1. To return in r remaining steps, a
        # walk cannot fall more than r below its start (up-steps are <= 1).
        total = 0
        for start in range(m):
            states = {start: 1}
            for r in range(k - 1, -1, -1):
                dest = {}
                for i, w in states.items():
                    for j in range(max(0, start - r), min(m, i + 2)):
                        dest[j] = dest.get(j, 0) + w * comb(i + 1, j)
                states = dest
            total += states[start]
        return total

    polynomials = [[1]]
    counts = []
    d = 10_000
    for m in range(1, 101):
        old = polynomials[-1]
        p = [-old[0]] + [old[j - 1] - (j + 1) * old[j]
                         for j in range(1, m)] + [1]
        assert p[-1] == 1 and p[0] == (-1)**m
        polynomials.append(p)
        # Independently check the eigenvector recurrence coefficientwise.
        row = [comb(m, j) for j in range(m + 1)]
        assert [sum(row[j] * polynomials[j][i] for j in range(i, m + 1))
                for i in range(m + 1)] == [0] + old
        A, B = trace(m, 2), trace(m, 3)
        assert 6 * A == 4 * m**3 + 3 * m**2 - m
        assert 8 * B == 9 * m**4 + 2 * m**3 - 5 * m**2 + 2 * m
        U = Fraction(30 * m, 11)
        bound = 2 * B / U**3 - A / U**2
        assert 108000 * m**2 * bound == 2299 * m**3 - 4598 * m**2 - 4235 * m + 2662
        assert m < 50 or 50 * bound > m
        b = ceiling(p, 1, d)
        assert above(p, b - 1, d) > 0 and above(p, b, d) == 0
        q = above(p, b, 2 * d)
        assert q == above(p, b - 1, 2 * d)
        # Second count via the sign changes in the interlacing sequence.
        for a in (b - 1, b):
            assert variations(evaluate(t, a, 2 * d) for t in polynomials) == q
        assert q >= bound and 50 * q > m
        assert q == 1 if m <= 5 else q == 2 if m <= 11 else q >= 3
        counts.append(q)

    starts = [i + 1 for i, q in enumerate(counts) if not i or counts[i - 1] != q]
    assert starts == [1, 6, 12, 19, 25, 32, 39, 47, 54, 61, 68, 75, 83, 90, 97]
    assert [counts[i - 1] for i in starts] == list(range(1, 16))

    # Confirm the rounded ratios for the second and third crossings.
    for m, rank, rounded in [(5, 2, 485), (6, 2, 542), (11, 3, 485), (12, 3, 512)]:
        p = polynomials[m]
        top = ceiling(p, 1, 10**7)
        kth = ceiling(p, rank, 10**7)
        assert 2000 * (kth - 1) > (2 * rounded - 1) * top
        assert 2000 * kth < (2 * rounded + 1) * (top - 1)
    print("Chapter 5 passed. First m at counts 1 through 15:", *starts)


_CARDINAL = (1, -1, 1j, -1j)
_KING = _CARDINAL + (1+1j, 1-1j, -1+1j, -1-1j)


def _components(sites, steps):
    left = set(sites)
    while left:
        queue = [left.pop()]
        for v in queue:
            for step in steps:
                if v + step in left:
                    left.remove(v + step)
                    queue.append(v + step)
        yield set(queue)


def _grid(ink, width, height):
    """Compute local counts and 8-neighbor background components with padding."""
    blank = {x + 1j*y for x in range(-1, width+1) for y in range(-1, height+1)} - ink
    holes = [h for h in _components(blank, _KING) if -1-1j not in h]
    paired = sum(any(v+1 in h or v+1j in h for v in h) for h in holes)
    squares = sum(v+1 in ink and v+1j in ink and v+1+1j in ink for v in ink)
    e4 = sum(v+d in ink for v in ink for d in (1, 1j))
    e8 = e4 + sum(v+d in ink for v in ink for d in (1+1j, 1-1j))
    triangles = sum(v+d in ink and v+d*1j in ink for v in ink for d in _CARDINAL)
    counts = (len(ink), e4, e8, triangles, squares)
    return counts, holes, paired


def _ranks(ink, target, *sources):
    """For each source, rank([B_target, Z_source]) - rank(B_target) over F₂.

    Here B_target lists all triangle boundaries and Z_source is generated
    by fundamental cycles relative to a spanning forest. A binary vector
    of edge coefficients is stored as one Python integer.
    """
    points = sorted((int(z.real), int(z.imag)) for z in ink)
    graph = [{} for _ in points]
    bit = 1
    for i, (x, y) in enumerate(points):
        for j in range(i+1, len(points)):
            u, v = points[j]
            d2 = (x-u)**2 + (y-v)**2
            if d2 <= target:
                graph[i][j] = graph[j][i] = (bit, d2)
                bit <<= 1

    def include(basis, col):
        while col:
            p = col.bit_length()
            if p not in basis:
                basis[p] = col
                return
            col ^= basis[p]

    boundaries = {}
    for i, row in enumerate(graph):
        for j, k in combinations((j for j in row if i < j), 2):
            if k in graph[j]:
                include(boundaries, row[j][0] ^ row[k][0] ^ graph[j][k][0])

    ranks = []
    for source in sources:
        assert source <= target
        basis = boundaries.copy()
        paths = {}
        for start in range(len(points)):
            if start in paths:
                continue
            paths[start] = 0
            queue = [start]
            for i in queue:
                for j, (edge, d2) in graph[i].items():
                    if d2 <= source:
                        if j in paths:
                            include(basis, paths[i] ^ edge ^ paths[j])
                        else:
                            paths[j] = paths[i] ^ edge
                            queue.append(j)
        ranks.append(len(basis)-len(boundaries))
    return tuple(ranks)


def check7():
    with Path(__file__).with_name("experiments.js").open(encoding="utf-8") as source:
        # Parse the embedded data only. Do not execute the site's JavaScript.
        records = json.loads(source.readline().split("=", 1)[1].strip().rstrip(";"))[3]
    assert Counter(y for _, y, _ in records) == {0: 178, 8: 174}
    assert len({i for i, _, _ in records}) == 352
    witnesses = {1414: {3+5j, 3+6j}, 264: {4+1j, 3+2j}}
    assert witnesses.keys() <= {i for i, label, _ in records if label == 8}
    positive = set()
    for cutoff, one, two, both, n_two in [(5, 75, 15, 50, 67),
                                           (6, 62, 7, 31, 76),
                                           (7, 49, 6, 18, 77)]:
        losses = Counter()
        two_loops = Counter()
        for row, label, pixels in records:
            ink = {i % 8 + 1j*(i//8) for i, v in enumerate(pixels) if int(v, 17) >= cutoff}
            counts, holes, paired = _grid(ink, 8, 8)
            beta, = _ranks(ink, 1, 1)
            first, beta_diag = _ranks(ink, 2, 1, 2)
            second, beta_two = _ranks(ink, 4, 1, 4)
            assert (beta, first, second) == (counts[-1]+len(holes), len(holes), paired)
            if first > second:
                assert label == 8
                positive.add(row)
                losses[first-second] += 1
            if beta_diag == 2 and label == 8:
                two_loops[first] += 1
            if cutoff == 6 and row in witnesses:
                assert holes == [witnesses[row]]
                assert (beta, beta_diag, beta_two, first, second) == (3, 3, 1, 1, int(row == 1414))
        assert losses == {1: one, 2: two}
        assert two_loops[2] == both and sum(two_loops.values()) == n_two
        print(f"Chapter 7, cutoff {cutoff}: loss 1 in {one}, loss 2 in {two}, all eights. "
              f"Rank two at √2 among two-loop eights: {both}/{n_two}.")
    assert len(positive) == 104
    print("Chapter 7: verified 352 masks at each cutoff. Union of positive losses: 104.")


def _blocks(word, k=None):
    """0 selects A, 1 selects B. With k omitted use the 5×5 construction."""
    width, height = (5, 5) if k is None else (6*k, 3*k)
    board = {x + 1j*y for x in range(len(word)*width) for y in range(height)}
    for j, b in enumerate(word):
        if k is None:
            missing = {0, 1+1j, 3+3j, 2+1j*(1+2*b)}
        else:
            missing = {i+3*k*c+1j*i for i in range(1, k+1) for c in (0, 1)}
            missing.update([0, k+1+3*k*b+1j*k])
        board.difference_update(j*width+z for z in missing)
    return board, len(word)*width, height


def _windows(ink, width, height, side, padded):
    margin = side - 1 if padded else 0
    offsets = [x + 1j*y for y in range(side) for x in range(side)]
    return Counter(tuple(x + 1j*y + d in ink for d in offsets)
                   for x in range(-margin, width-side+1+margin)
                   for y in range(-margin, height-side+1+margin))


def _check_new_edges(ink):
    """Find for each edge of length ≥2 an ink vertex strictly closer to both ends."""
    for a, b in combinations(ink, 2):
        dx, dy = int((a-b).real), int((a-b).imag)
        d2 = dx*dx + dy*dy
        if d2 < 4:
            continue
        # Try sites around the midpoint. An ink midpoint is always enough.
        c = (a+b)/2
        if c in ink:
            continue
        u = int(c.real)+1j*int(c.imag)
        for x, y in product(range(-1, 3), repeat=2):
            p = u+x+1j*y
            if p in ink and all((p-z).real**2 + (p-z).imag**2 < d2 for z in (a, b)):
                break
        else:
            raise AssertionError((a, b))


def check8():
    cases = [(None, m) for m in range(1, 6)] + [(2, 1), (2, 2), (3, 1), (3, 2), (4, 1), (5, 1)]
    for k, m in cases:
        side = k or 2
        expected = None
        for word in product((0, 1), repeat=m):
            ink, w, h = _blocks(word, k)
            assert len(list(_components(ink, _CARDINAL))) == 1
            counts, holes, paired = _grid(ink, w, h)
            assert (len(holes), paired) == (m, sum(word))
            signature = (counts, _windows(ink, w, h, side, False),
                         _windows(ink, w, h, side, True))
            if expected is None:
                expected = signature
            assert signature == expected
            if k is None:
                assert counts == (21*m, 27*m+4*(m-1), 47*m+11*(m-1),
                                  31*m+13*(m-1), 6*m+3*(m-1))
                beta, beta_diag = 10*m-3, 2*m
            else:
                beta, beta_diag = (w-1)*(h-1)-m*(6*k+4)+1, 2*k*m
            assert _ranks(ink, 1, 1) == (beta,)
            assert _ranks(ink, 2, 1, 2) == (m, beta_diag)
            assert _ranks(ink, 4, 1, 2, 4) == (sum(word), m, m)
            assert _ranks(ink, 5, 5) == (0,)
            _check_new_edges(ink)
    print(f"Chapter 8: verified {sum(2**m for _,m in cases)} masks, including every "
          "5×5 block word of lengths 1–5 and selected larger windows.")


if __name__ == "__main__":
    check1()
    check2()
    check3()
    club_examples()
    check4()
    check5()
    check6()
    check_boundary()
    check7()
    check8()
