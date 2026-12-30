# An exact player for 3–5 stones per side

**Result.** With both reserves empty and each player holding three, four or five stones, the game graph can be solved from the rules in a browser. Its rank strategy also achieves the game-theoretic result under the project's match rules when started with zero quiet turns and no previous positions. The longest win takes 57 turns. No optimal winning strategy chosen by rank needs more than 43 turns to reach a capture or terminal.

This covers the nine material combinations in the table, either color to move. A setup can be valid in this movement game even if its reachability from the ordinary opening is unknown. We give no opening-to-end guarantee. The claim for the historical match is narrower than the graph claim.

[Native solution and independent check](campaign/native-five.json) · [JavaScript audit and reset bounds](campaign/browser-five.json) · [Performance, pressure test and release checks](campaign/qualification-five.json) · [Earlier four sectors](CLOSED_ENDINGS.md)

## Domain and evidence

Use [std-graph-v1 and std-match-v1](../GAME_RULES.md). A turn includes the compulsory removal after a newly completed mill. Exactly three stones may fly. Otherwise a stone slides on one edge. Loss by material or blockade takes precedence over a draw. Capturing into two is an immediate win. Every other child remains in the domain. At an opponent node cover **every** legal reply, including alternative captures.

Counts refer to mover-relative pairs of disjoint 24-bit masks modulo all 16 automorphisms. A sector name lists mover material first. Wins and losses are from the side to move. Distances are complete turns. A dash means no such result. The final column bounds the wait to either a capture or the end of the game on a decisive line.

| Sector | Classes | Wins | Draws | Losses | Blocked | Longest win / loss | Legal turns | To reset or end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 33 | 169,626 | 140,621 | 269 | 28,736 | 0 | 25 / 26 | 9,304,570 | 26 |
| 34 | 760,398 | 102,281 | 658,117 | 0 | 0 | 33 / — | 39,666,438 | 11 |
| 43 | 760,398 | 75,397 | 681,906 | 3,095 | 0 | 1 / 32 | 6,151,495 | 10 |
| 44 | 3,225,597 | 159 | 3,225,409 | 29 | 6 | 9 / 8 | 24,833,258 | 9 |
| 35 | 2,580,390 | 6,301 | 2,564,412 | 9,677 | 0 | 31 / 2 | 127,513,646 | 2 |
| 53 | 2,580,390 | 580,660 | 1,999,730 | 0 | 0 | 3 / — | 25,179,258 | 3 |
| 45 | 10,310,496 | 51 | 10,308,935 | 1,510 | 87 | 5 / 28 | 75,189,450 | 28 |
| 54 | 10,310,496 | 9,889 | 10,300,599 | 8 | 3 | 29 / 4 | 96,376,989 | 29 |
| 55 | 30,914,424 | 28,819 | 30,881,316 | 4,289 | 53 | 57 / 56 | 275,120,422 | 43 |
| **Total** | **61,612,215** | **944,178** | **60,620,693** | **47,344** | **149** | **57 / 56** | **679,335,526** | **43** |

Counting colors and distinct physical orientations gives 1,969,004,884 turn positions, the sum of `2 × choose(24,a) × choose(24−a,b)`. The forward checker performs 1,971,590,880 image/color checks including duplicated images under stabilizers. History is excluded from both numbers.

## Why this proves the graph result

1. [Native retrograde analysis](../../agents/endings.cpp) seeds blocked states and captures. Quiet edges connect both orientations of a material pair. Capture edges to strictly lower total material have already been solved. Processing propagation in distance order finds the fastest win and forces every loss to account for the slowest escape. The underlying [three versus three certificate](THREE_VS_THREE_VERIFICATION.md) matches byte for byte.
2. Store a signed rank. Zero denotes a graph draw, `+(d+1)` a win, `−(d+1)` a loss. A blocked mover has rank −1. A direct material win treats the child as −1. A child rank `c` gives the parent action `−c−sign(c)`. Prefer a win in the fewest turns, then a draw, then the longest loss. The first legal ordinal attaining that value is a witness. An actual player may select any equal-rank action.
3. [A separate forward checker](../../tests/verify_endings.cpp) uses the validated M1 rules and its own index, enumerates every legal move, and checks the four serialized streams, both color assignments and all spatial images. No egwy7 or Malom query is involved. Single-byte damage to each of the four final-sector streams and truncation were rejected. Earlier-sector hashes were checked for regressions.
4. The decisive proof is induction on absolute rank. A winning mover has a witness with a strictly smaller losing child. At a loss every legal successor wins for the opponent at lower absolute rank. A graph draw has at least one drawing move and no winning move. Either player can avoid losing by remaining in draws or taking a win after an opponent error. An endless draw cycle cannot provide a finite forced win. This last condition and strict descent exclude circular evidence for decisive states.

The native solver took 51.652 s with peak sampled working set 938,573,824 B. Forward checking took 347.314 s and 325,357,568 B. Measurements concern local research tooling. They do not describe the browser's startup cost.

## How the small player gets the same answer

[Three](../../agents/three.mjs) uses a symmetry quotient and reverse flight propagation. [Four](../../agents/four.mjs) adds mixed flight and sparse sliding solutions. [Five](../../agents/five.mjs) tests for a winning 3v5 capture into an already solved 4v3 loss. If a quiet flight or capture can prevent an immediate mill, the remaining nonwinning cases draw. A 5v3 mover can win immediately, create an unavoidable threat to win in three, or draw. These simplifications are verified over the entire sector in both directions.

For 4v5, 5v4 and 5v5, reconstruct just **44,566** decisive classes. Reverse a legal capture from a lost lower-sector child, checking mill completion and victim protection. Seed blocked or all-capturing losses. Propagate over reversed quiet slides, and classify a loss only when every legal action leads to a known opponent win. Finish both mixed sectors before 5v5. A missing sparse entry is interpreted as a draw only after completing this generation and checking the construction exhaustively. An incomplete external lookup is always an error.

[JavaScript verification](../../tests/five.mjs) checks the fresh reconstruction against the certified native bytes. For each representative it checks rank, legal actions, best ordinal, absence of any superior action and rank under all 16 images. The [four-sector check](../../tests/four.mjs) covers the earlier component.

### Checking the actual release

[E28 receipts](campaign/emitted.json) · [stream driver](../../experiments/pipe.py) · [emitted module checks](../../tests/emitted.mjs)

The forward verifier streamed each representative and all its actions directly to Node 24.12. We checked the public SHA-256 digests of the minified worker and rules first. A local module hook appended only an export list for inspection. It left each executable operation intact. Across **61,612,215 representatives and 679,335,526 turns** the shipped solver agreed on the signed rank, complete ordered action codes, merit of every action and first optimal ordinal, including all 149 blockades. The two processes exchanged 2,592,516,513 bytes through a pipe. These records are absent from the player.

We ran the shipped match choice at every nonterminal representative with fresh history and alternating absolute colors. Where possible we proposed an inferior move, corrected in all 2,318,363 cases. We also proposed the final action where it was optimal and had alternatives, preserving all 59,906,212 such choices. The direct 3v3 path passed on every representative. Integration through the full guard was sampled on 61,798 roots. [Bundle tests](../../tests/bundle.mjs) and [live browser tests](../DEPLOYMENT.md) exercise the surrounding worker, messages, replay and interface on samples. The exhaustive test concerns the mathematical routines of this specific build under Node. It does not cover every browser execution or arbitrary incoming history.

| Representation | Uncompressed B | gzip B | Brotli quality 9 B |
|---|---:|---:|---:|
| Rank | 61,612,215 | 296,596 | 206,246 |
| First best ordinal | 61,612,215 | 615,196 | 433,516 |
| Win/draw marker or half loss distance | 61,612,215 | 242,324 | 170,469 |
| Outcome only | 61,612,215 | 225,315 | 157,124 |

Compress each sector separately. The reduced representation stores 0 for a win, 1 for a draw, `2+d/2` for a loss. Recover winning distance with one ply of losing child lookups. The nine corresponding pinned egwy7 files occupy 307,244 B with their own layout. File comparisons exclude decoder and index code. The policy stream is larger than the rank stream. Reconstructing from geometry costs **zero stored table records**. The full release worker and shared rules, including search, inference, weights and all endgame code, cost 23,200 B before transfer compression. The extra five-stone logic and history safeguards increased the prior 19,026 B build by 4,174 B.

## Why a 57-turn win can beat the clock

A match counts 50 consecutive quiet turns after placement, drawing earlier on the third **literal** occurrence. A capture clears this suffix. For a decisive position define `T` as the maximum time until the next capture or terminal. A blocked position has `T=0`. For each shortest winning action, or **every** action at a loss, charge one for a capture and `1+T(child)` for a quiet move. Take the maximum. All these quiet children have smaller absolute rank, so [one ascending pass](../../experiments/phasebound.mjs) suffices. For 3v3 the full distance already bounds the wait by 26. The other eight sectors give the last column above.

From a fresh suffix the forced line cannot repeat a position because ranks descend. Every phase ends within 43 turns, well before 50. A capture resets both the clock and the possible repetitions. Induction across phases preserves every graph win against every defense. Draw defenses remain safe because the extra match rules can only end a nonterminal game in a draw. In the 57-turn study `005502/3c0010/00/w`, White begins d2–d3. One verified line captures on turn 31 and wins by blockade on turn 57. Both browser engines reproduced and exported this line.

### Earlier history

[The match check](../../agents/clock.mjs) keeps the side and masks literal. For a decisive root it first asks whether rank descent and remaining time already settle the result. A previous double occurrence with the same eventual winner can interrupt a descending line only if its rank magnitude is strictly lower. Unresolved cases are finite reachability problems for a winning capture or terminal before the deadline. The winner needs one successful action, the defender must have no escape. Prior double occurrences are draw exits. New repeats cannot create a faster winning strategy, since a minimum-time forcing policy in this finite graph descends to an exit without a loop. A draw defense in the relaxed problem also works with more draw exits. Terminal results take precedence.

There is a 4,096-state work limit for this additional search. On exhaustion the player keeps a graph witness and withholds a match result. [History regressions](../../tests/history.mjs) compare against full short-horizon play for 414 backward-constructed legal histories, 161 containing repeats, covering 602,910 recursive visits. In 319 cases the match result differed from the graph result. These are targeted near-clock tests. No exhaustive certification is claimed for arbitrary incoming histories.

## Reproduction

Follow [the earlier independent build](CLOSED_ENDINGS.md#reproduce) first. Use a configured external scratch root and verify available memory and disk. Level 4 provides the first mixed flight streams. Level 6 solves and verifies all nine sectors and compares earlier bytes. The local driver applies time and resource limits.

```powershell
python -B experiments/closed.py 4
python -B experiments/closed.py 6
$art = python -B -c "import sys; sys.path.insert(0,'experiments'); from common import OUT; print(OUT)"
foreach ($s in '35','53','45','54','55') { node tests/five.mjs $art $s }
node experiments/phasebound.mjs $art
node tests/history.mjs
node tests/study.mjs
node tests/bundle.mjs
# For E28, use the matching e8dcaf5 public build, Node 24.12 and updated native verifier.
scripts\build.cmd
python -B experiments/pipe.py 1
python -B experiments/pipe.py 6
```

The local [rebuild](../../scripts/reproduce_release.py) verifies the historical release against its manifest. The stream check expects its two emitted modules under the original [public build directory](../DEPLOYMENT.md). Any different build requires new manifest pins and a review of its exported symbol names.
