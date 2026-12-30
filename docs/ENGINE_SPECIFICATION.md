# M1 engine specification

[Rules and variations](GAME_RULES.md) · [Wire format](POSITION_ENCODING.md) · [Transformations](SYMMETRIES.md) · [Path counts](PERFT_RESULTS.md)

## Coordinate contract

White starts. The diagram shows all playable points and every permitted slide edge. Horizontal or vertical **segments between adjacent points** are single steps. The middle of the board is open.

    a7────────────d7────────────g7
    │             │             │
    │   b6────────d6────────f6  │
    │   │         │         │   │
    │   │   c5────d5────e5  │   │
    │   │   │           │   │   │
    a4──b4──c4          e4──f4──g4
    │   │   │           │   │   │
    │   │   c3────d3────e3  │   │
    │   │         │         │   │
    │   b2────────d2────────f2  │
    │             │             │
    a1────────────d1────────────g1

The stable native numbering matches the [Malom diagram](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/Bitboard.png). [egwy7](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/board.hpp#L9-L37) uses another order. The conversion in [coordinates.hpp](../tablebase/coordinates.hpp) is separate from the core. Translate every set bit, source, destination and victim. This verifies coordinates only.

All masks in the next table are hexadecimal and refer to native indices. Each point belongs to exactly two lines. [geometry.hpp](../engine/geometry.hpp) constructs both the edges and line incidence at compile time. [GAME_RULES](GAME_RULES.md#geometry) lists each unique triple. The independent Python oracle reads the eight horizontal and eight vertical triples from the diagram. Its tests compare every neighbor and both masks for every point via `morris geometry`.

| Native / Malom | Point | egwy7 | Neighbors | Adjacent | Mill A | Mill B |
|---:|---|---:|---|---|---|---|
| 0 | a4 | 9 | 1 7 8 | `000182` | `000083` | `010101` |
| 1 | a7 | 0 | 0 2 | `000005` | `000083` | `00000e` |
| 2 | d7 | 1 | 1 3 10 | `00040a` | `00000e` | `040404` |
| 3 | g7 | 2 | 2 4 | `000014` | `00000e` | `000038` |
| 4 | g4 | 14 | 3 5 12 | `001028` | `000038` | `101010` |
| 5 | g1 | 23 | 4 6 | `000050` | `000038` | `0000e0` |
| 6 | d1 | 22 | 5 7 14 | `0040a0` | `0000e0` | `404040` |
| 7 | a1 | 21 | 0 6 | `000041` | `000083` | `0000e0` |
| 8 | b4 | 10 | 0 9 15 16 | `018201` | `008300` | `010101` |
| 9 | b6 | 3 | 8 10 | `000500` | `008300` | `000e00` |
| 10 | d6 | 4 | 2 9 11 18 | `040a04` | `000e00` | `040404` |
| 11 | f6 | 5 | 10 12 | `001400` | `000e00` | `003800` |
| 12 | f4 | 13 | 4 11 13 20 | `102810` | `003800` | `101010` |
| 13 | f2 | 20 | 12 14 | `005000` | `003800` | `00e000` |
| 14 | d2 | 19 | 6 13 15 22 | `40a040` | `00e000` | `404040` |
| 15 | b2 | 18 | 8 14 | `004100` | `008300` | `00e000` |
| 16 | c4 | 11 | 8 17 23 | `820100` | `830000` | `010101` |
| 17 | c5 | 6 | 16 18 | `050000` | `830000` | `0e0000` |
| 18 | d5 | 7 | 10 17 19 | `0a0400` | `0e0000` | `040404` |
| 19 | e5 | 8 | 18 20 | `140000` | `0e0000` | `380000` |
| 20 | e4 | 12 | 12 19 21 | `281000` | `380000` | `101010` |
| 21 | e3 | 17 | 20 22 | `500000` | `380000` | `e00000` |
| 22 | d3 | 16 | 14 21 23 | `a04000` | `e00000` | `404040` |
| 23 | c3 | 15 | 16 22 | `410000` | `830000` | `e00000` |

## Input domain

- **Board** is a pair of disjoint 24-bit masks. **Position** adds two reserves and fixed-color mover. **Match** adds policy and an initial frame followed by one frame per completed turn. An incomplete victim choice is never a position.
- `structural()` checks side 0/1, high bits, disjoint occupancy and totals ≤9. Hands are unsigned counts. `consistent()` also requires alternating reserves during placement, a mover with at least two stones including reserve and an opponent with at least three. A lost turn immediately after a capture can have two. No already-defeated opponent, post-loss continuation or one-stone mover is accepted. These are local constraints.
- Parsing, unpacking, Match construction, checked move generation, status, legality, position transformations, canonicalization and C inputs validate their positions. Symmetry mask lookup rejects high bits. Aggregate initialization permits inspection of invalid candidate fields. Call `validate()` before using raw accessors or any fast function. Malformed fields and formats throw `std::invalid_argument` at checked C++ boundaries. A well-formed action can still be illegal. `legal` and `try_make` return false for it and leave the position untouched.
- **Witnessed** means the position was obtained by legal replay from the empty board. **Synthetic** is an input origin, not a disjoint mathematical state class. For example, static validation accepts boards whose capture counts cannot arise. Store replay and provenance separately. Neither representation solves reachability.

## Turn algorithm

1. A player with fewer than three total pieces including hand loses. Otherwise choose placement while holding reserves, flying at three without reserves, or sliding. With standard reserve order there is no mixed phase. A slider with no adjacent empty destination loses. The mover alone determines flying eligibility.
2. Enumerate in ascending source, destination and victim index. Remove the origin before testing both incident lines through the empty destination. An already completed line elsewhere gives no removal. Reclosing a line on a later turn is allowed.
3. On a closure use enemy stones outside the union of complete enemy mills. If that set is empty, use all enemy stones. Expand one action for each victim. Even two new lines permit only one removal. With zero enemy stones on board, permit the placement and record the mill without removal in synthetic tests. Such a closure has no standard opening witness and is outside the teacher compatibility claim.
4. Decrement the reserve for placement, otherwise clear the source. Occupy the destination, remove the victim if present and expose the opposite side to move. The entire operation is a single ply. A UI can group generated turns by source and destination and wait for the user to select among victims before committing.
5. The fixed buffer capacity of 324 follows from at most nine sliders times four neighbors times nine victims. At most 24 placements times nine victims fit too. A flyer has at most 3×18 primary choices. For each origin the remaining pair determines at most one completing destination, hence at most 54+3×8 actions. The buffer stores only a count and moves. Read only the live prefix.

## Native usage and contracts

Include `engine/rules.hpp` for the search path and `engine/history.hpp` for matches. Use `engine/notation.hpp`, `engine/symmetry.hpp` and `engine/perft.hpp` as needed. C++20 with a CMake interface target avoids binary library coupling. No teacher or framework dependency.

```cpp
morris::Position p;
morris::Moves moves;
morris::generate(p, moves);
for (auto turn : moves) {
    auto u = morris::make(p, turn);
    auto child_key = p.key();
    // Inspect the child, then restore this exact parent.
    morris::unmake(p, u);
}
```

- `generate_valid`, `status_valid` and `canonical_valid` require validated states. `make` and `Match::push_generated` require a generated action from the current nonterminal state. `unmake` requires its matching undo in reverse order. Violating fast-path preconditions is a caller error. Neither board generation nor transitions allocate. `successor` is the checked copy-returning alternative.
- `Match::play` checks game termination and legality. `pop` restores the board and removes the last history frame. Each frame stores exact key, quiet length and undo. Counting repeats scans just the reversible suffix, including the current position. This works because any placement reduces reserves and any capture reduces total material. The frame vector can grow, unlike the scalar position. Keep the match policy fixed within a replay.
- `Profile{0,0}` is graph analysis. `{50,3}` is the provisional human profile. Zero disables a limit. A repetition limit of one is invalid. With nonzero limits, check material, blockage, repetition, then quiet threshold after the complete turn. The initial occurrence counts once. Quiet starts at zero and resets on any placement, including the last, and on any capture. A quiet slide or flight increments once. Draws are reported only by Match. `status` alone leaves playable cyclical positions ongoing.
- For a snapshot with existing history replay the original starting position and turns. Starting a new Match from a position starts fresh counters. To enumerate legal match choices, check `result()` before calling position-only generation.

## Developer interface

The [CLI](../engine/cli.cpp) accepts `inspect`, `validate` and `serialize` as synonyms returning the same JSON record after validation and optional replay. `moves` adds all complete actions and successor positions. `geometry` exports points and permutations. `perft DEPTH` supports `--divide` and `--leaf`. All position commands accept `--pos`, `--play` and `--profile graph|match|Q,R`, defaulting to empty, no replay and graph. The native Match constructor instead defaults to the human profile. Invalid CLI inputs produce stderr and exit 2. A successful response is one JSON document.

The two [C functions](../engine/api.h) are a versioned bridge for batch callers and differential tests. `morris_probe_v1` accepts one position key, two caller-owned arrays with a common capacity in elements and pointers for status and phase (0 placement, 1 sliding, 2 flying, −1 material loss). Capacity 324 suffices. Return count zero means a terminal position. `morris_replay_v1` takes a fresh root plus n complete move words and produces n+1 keys, statuses, quiet clocks and occurrence counts. It verifies restoration by popping the full trace. Supply non-null buffers of the documented size. Negative codes mean invalid input or exception (−1), insufficient probe space (−2), or restoration failure (−3). Discard outputs on error. No native ownership crosses the boundary. [Future teacher contract](ARCHITECTURE.md#exchange-contract-for-later-milestones) remains separate.
