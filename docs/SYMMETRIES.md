# Symmetry group and canonicalization

## Derivation from the board

The Python [geometry test](../tests/test_rules.py) starts from independently specified horizontal and vertical triples. It constructs the graph, then searches all degree-compatible bijections by backtracking. At every extension, adjacency **and nonadjacency** to every already mapped vertex must match. These are necessary conditions for any automorphism, so pruning cannot discard a valid one. A complete image must also preserve the set of unordered mill triples. No ring, angle or expected group size is used to generate candidates. The resulting set consists of **16 permutations** and equals the engine's entire set.

The 16 can also be understood from the degree-four middle midpoints. The middle ring connects them through corners in a square. Any image preserves this cyclic arrangement up to square symmetries. The adjacent outer and inner midpoint layers can be exchanged globally. A choice at one midpoint forces choices along the connected corner paths. The enumeration above checks this directly. The resulting group is the square dihedral group of order eight times a commuting two-element exchange.

## Stable geometric ID

Number a point as 8r+i, with ring r in 0..2 and clockwise slot i in 0..7. The [native map](../engine/symmetry.hpp) uses bits 0–1 for k quarter-turns, bit 2 to reflect and bit 3 to exchange the outside and inside. The image is (2−r if exchanged, otherwise r) at slot (s·i+2k) mod 8, s=−1 for a reflection and +1 otherwise. Apply reflection before rotation. ID 0 is identity. Transforming a mask uses a compile-time 8×256 byte ring table then an optional swap of transformed bytes.

`a.then(b)` means apply a **first** and b second. Signs multiply, k becomes s_b·k_a+k_b modulo four and swaps combine by XOR. The inverse uses −s·k and the same sign and swap. A move maps origin, destination and victim with the same permutation. Preserve sentinel 31. Every action is returned from a canonical frame with the inverse of the *chosen* map.

## Canonical forms

- `canonical(p)` minimizes the unsigned numeric tuple (White mask, Black mask), keeping reserves and side fixed. This order differs from minimizing the packed integer. Try IDs 0 through 15 in ascending order, retain the first minimum and return both position and map. Canonicalizing a representative therefore returns ID 0. Stabilizers can produce different legal moves with the same canonical child.
- `relative(p)` swaps roles for a Black mover, including the reserves. `canonical_relative(p)` minimizes (mover mask, other mask) under the geometric group and retains the two relative reserves. A color relabeling with corresponding side change is a perspective conversion, outside the group. In placement, a relative state may violate White-first chronology when reinterpreted as a literal position.
- Repetition never uses either canonical form. A single global permutation preserves physical repetition equality throughout a trace. Independently minimizing each ply can collapse different boards into a false draw. A history-aware search must transform the entire relevant history together or keep literal keys.

## Verification scope

All point maps, all 256 ordered compositions, all inverses, and all edges and mills are checked. The native suite compares transformed legal action sets including victims, inverse round trips, transition commutation and position-only terminal results. It checks every geometric representative of mover-relative 3-vs-3 against all 16 maps, plus samples from randomized standard trajectories. This validates geometric equivariance for that bounded domain. It does not test any specific teacher's symmetry IDs, ordering, aliases or index formulas.
