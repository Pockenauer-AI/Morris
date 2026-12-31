# Can an exact opening make Master stronger?

We found the same 60-turn loss from the empty board in both public browsers. A separate opening strategy kept the best graph result through **every first six opposing placements**. Switching from that strategy to Master reduced the practical score in a controlled comparison. Master remains the production choice.

This work started after freezing and testing G12. The extra strategy uses the MIT-marked [pinned egwy7 source](../LICENSING.md) to choose one action per reachable class. It is an offline mathematical experiment, excluded from fitting, contender selection, Git assets and production. It uses no Malom information.

## Where the public player fails

[First response tree](campaign/prefix.json) · [challenge games](campaign/challenges.json) · [loadable replay](../../tests/fixtures/master-loss.json)

Take the empty board. With a fixed 120,000-node ceiling and no time cutoff, expand Master's chosen turn in one color and every legal turn of the opponent. At each leaf stop immediately after Master's response to the opponent's second placement. A separate native traversal checked legal sets, transitions and counts. We evaluated 848 distinct player decisions over 1,059 decision occurrences. The first ply has one decision, the second has 24, and the next three have 23, 528 and 483 respectively. Orders of play can transpose. No response fell into a lost graph position. White gave up 27 of 246 wins on its third turn. Black gave up 24 of 106 wins on its second. A further 53 and 3 wins respectively took a longer route. These are counts of histories with this particular deterministic player.

Then start again, holding the graph draw at every step for both players. After the opposing third placement, rank distinct families using the independent [weighted danger measure](../../agents/pressure.py). Choose eight per color from 130 and 208 families respectively. Check the full prefix against Master anew. Continue with the graph reference using pressure on safe draws and shortest wins. Two direct games without targeted prefixes drew on the clock. The 16 deliberately selected challenges gave 15 draws and one loss, all adjudicated in M1 and again with the Python diagram. This is adversarial evidence, not an estimate of ordinary win rates.

In the loss White reached `0e5541/5122a4/00/w` with two quiet turns. At depth 11 it evaluated f4–g4 favorably (+95 internal units). Two of six legal moves held the graph draw, including d6–f6. The chosen move lost it, with a decisive distance of 74 including that move under best graph resistance. That distance alone cannot settle the match clock. Actual play ended on turn 60 with White reduced to two stones. Both Chrome and Firefox produced all 30 White moves through the [live interface](https://morris-ai.pages.dev/) while the test operated only Black. They played offline from the first White reply and round-tripped the export. On a slower machine the soft time limit may change a move.

## A finite, teacher-relative strategy

[Generation, independent validation, and emitted-reader receipts](campaign/opening.json)

Generate a separate tree for each assigned color. A row for `n` opposing turns ends after ply `2n+1` as White and `2n` as Black. A ply includes any compulsory capture. Reserves decrease each ply throughout, so all these games are acyclic. No repetition or quiet-clock decision occurs. During the covered prefix, the player always takes an action of optimal graph outcome and decisive distance, as scored by the verified reader.

1. At every depth merge transpositions using the lexicographically least mover and opponent masks over the 16 board maps. Sort the classes. The depth fixes both reserves and the mover. Carry an integer weight counting all histories that reach each class.
2. On the opponent's turns expand every complete legal action. At each player node back up every successor, checking against the stored parent. Choose the first rank optimum, trying captures before other moves, then higher degree, then numeric target and victim. This deterministic rule breaks ties. It establishes no superior first point, as all 24 initial placements draw.
3. [OP01](../../experiments/opening.py) stores a ten-byte header and choices in this implicit order. A zero bit selects the first action. A one bit introduces the index among the remaining actions, using the number of bits needed for that legal list. No position keys, opponent responses or outcome labels occur in this stream. Reconstruction has a startup cost.
4. [An independent checker](../../experiments/verify_opening.py) starts from only the header, bytes, identity digests and the diagram-based Python oracle. It derives geometric permutations from coordinates, orders moves by diagram degree and decodes each action. It checks every chosen and every opposing edge against egwy7, including outcome backup, decisive progress, frontier sizes, path counts, bit length and zero padding. Invalid or absent values abort verification. The boundary valuations still rely on the reference.
5. [The actual minified JavaScript reader](../../tests/opening.mjs) verifies each artifact fingerprint and reconstructs the strategy without the reference. Its ordered digest of canonical keys and chosen actions must equal the independent checker's. On every transformed input it must choose a legal action reaching the same child orbit, including cases with a nontrivial stabilizer. Corruption and truncation were rejected. A request outside the player's covered layers or families produces no move.

| Opponent placements | White histories | Black histories | Decisions both colors | Edges checked | White / Black payload B | Total Brotli B |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 483 | 528 | 145 | 448 | 36 / 21 | 65 |
| 3 | 9,193 | 10,580 | 1,159 | 3,351 | 309 / 206 | 523 |
| 4 | 158,477 | 192,104 | 9,470 | 24,266 | 3,098 / 2,025 | 4,887 |
| 5 | 2,496,099 | 3,170,124 | 74,831 | 181,308 | 26,225 / 16,995 | 39,052 |
| 6 | 36,046,516 | 47,929,684 | 476,449 | 1,158,372 | 162,974 / 118,815 | 248,230 |

The largest proof covers 83,976,200 move histories, 464,020 winning decisions, 12,429 drawing decisions and 7,623,184 image checks. There are 119,452 and 92,994 distinct boundary families respectively. The reader with required rules costs 3,050 B minified or 1,617 B Brotli. Two expected SHA-256 digests add 64 B in binary. With raw OP01 data, the total for two colors is 3,629 B at depth three or 284,903 B at six. Those figures cover a finite opening player only. Ordinary zlib compression of one byte per ordinal gave 235,322 B at six, smaller than the custom 281,789 B. The same classes' root ranks took 186,971 B under zlib but lack the child values needed to choose a move. This test provides no evidence of a universal space advantage for storing one action.

At six, generation took 100.1 s, independent checking 74.3 s. Reconstructing both color maps took 833 and 814 ms in Node 24.12. Verifier peak RSS including all orientation checks was 172,268 KiB. These estimates include language runtime and QA overhead. This growth and the actual match results argue against further expansion here.

**Scope.** Any admitted opposing move leads to the next verified layer up to the boundary. All decisive choices advance by the optimum distance while it is the player's turn. Opponent mistakes can make the win shorter. No claim follows for the strategy after its last chosen action, for unseen starts, or for converting a long graph win inside the match clock. Only the [independently solved endings](FIVE_ENDINGS.md) have a self-contained proof to termination or indefinite drawing safety.

## Handoff to search

[Locked protocol](../../configs/opening-study.json) · [results](campaign/bridge.json). A counterfactual takes the recorded action for all covered turns, then plays the identical fixed-budget G12. Sixteen seed groups, both colors, two opponents, 64 games per row. Each opponent varies opening orientation and node budget for its first six decisions. The classical opponent then searches 20,000 nodes, the neural opponent 120,000. The decision processes never read the full tables. The pilot seed is counted once. No game hit the censor limit.

| Choice from start | Against classical W / D / L | Against varied G12 | Overall | Points | Paired change vs Master (95%) | Graph drops / moves |
|---|---:|---:|---:|---:|---:|---:|
| Master | 32 / 0 / 0 | 10 / 19 / 3 | 42 / 19 / 3 | 80.47% | — | 7 / 1,397 |
| Three, then Master | 32 / 0 / 0 | 2 / 18 / 12 | 34 / 18 / 12 | 67.19% | −13.28 pp (−19.53 to −7.03) | 41 / 1,574 |
| Six, then Master | 29 / 3 / 0 | 1 / 25 / 6 | 30 / 28 / 6 | 68.75% | −11.72 pp (−18.75 to −6.25) | 37 / 1,761 |

All 224 and 416 prescribed decisions passed exact checks. All 41 and 37 drops happened after the switch. In the six-turn case 31 were lost draws and six were wins turned into losses. A safe opening can end at a position the bounded player finds difficult. Choice among theoretically equal moves matters for this deployment. The test does not identify a unique cause or rule out a better tie policy. There were 47, 52 and 53 distinct paths respectively. Resampling used 10,000 paired seed draws with both colors and opponents retained. Intervals describe these randomized opponent settings, with repeated games possible.

## Reproduction

Use the approved external data installation and local release toolchain. Check available resources. Each strategy remains in the external campaign directory. The OP01 reader is excluded from the production allowlist. Archived numbers include source hashes. The generator gained support for six after the first four lengths. Its encoding and move ordering were unchanged.

```powershell
python -B experiments/prefix.py 1
python -B experiments/prefix.py 2
python -B experiments/challenges.py
node tests/challenge.mjs
node tests/challenge.mjs --firefox
$art = python -B -c "import sys; sys.path.insert(0,'experiments'); from common import OUT; print(OUT)"
foreach ($n in 2,3,4,5,6) {
  python -B experiments/opening.py $n
  python -B experiments/verify_opening.py $n
  node tests/opening.mjs $art $n
}
python -B experiments/bridge.py --trial --jobs 3
python -B experiments/bridge.py --jobs 3
```

The two challenge commands target the [original deployment](https://2e46709d.morris-ai.pages.dev/) at `e8dcaf5`. Append `--live` to test the [M15.1 public site](https://morris-ai.pages.dev/) at `a42f6b0`. Both versions check their revision before play. A future release may change the line. The paired harness resumes from completed seed groups only if their token still matches the source and protocol. Preserve the original receipts when reproducing in a different environment.
