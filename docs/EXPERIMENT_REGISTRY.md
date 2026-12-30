# Experiment registry

## E00 · Baseline

30 December 2026, revision 842f6e1, existing Release builds. Verified the 65 local M2B source digests including the private test fixture. Opening perft 5 reached 5,140,800 leaves. Ran test_rules (14), test_teacher (11), test_malom (7), test_malom_live (4). All passed. Local subprocess elapsed times 17.72, 0.82, 1.05 and 1.01 seconds. The latter requires the untracked live fixture. No claims of standalone agent strength follow.

## E01 · Portable rules and controls

Node 24.12, CPython 3.12.5. Run `node tests/web_rules.mjs`, `python -B tests/web_rules.py`, `python -B tests/test_controls.py` and `python -B experiments/controls.py --private-comparison`. Use the existing M1 native Release DLL and local teachers. Web perft 5 matched. Differential seed 148139, 6,000 artificial states, 156,175 complete turns and 160 games all matched M1, including literal history. The initial harness rejected a Python list versus tuple. Correcting the container type left the native values unchanged. Five control groups passed including budget failure, replay corruption, censorship and all ties.

Seed 4013 + pair offsets, empty start, both seats, std-match-v1, 600 ply cap, 20,000 permitted probes and 15 s per decision. Random split 1–1 with capture. Craft beat capture twice. WDL-only and Strong drew twice by clock. Strong and independent pressure drew twice by repetition. Pressure beat Craft twice by blockade. Private functional comparison against Strong drew once by clock and once by repetition. No other private records exported. The run took 1.56 s, 1.20 CPU s, peak process 93,175,808 bytes. Replayed all ten unrestricted games. These are smoke checks with one start. Pressure breaks Strong ties on draws using legal losing reply fraction, fast concessions and safe count. Standalone heuristic agents have no safety guarantee.

## E02 · F1 and measurement checks

[Design freeze](../configs/study.json) · [Receipt](research/campaign/e02.json). Bounded local runs use CPython 3.12.5 / NumPy 2.4.5 / psutil 7.2.2, M1 Release, the M2A egwy7 pin and Node 24.12. Run `python -B experiments/sample.py --pilot` and `python -B experiments/labels.py pilot`, then omit `--pilot` and use `dev`. Store files under the external data root in `experiment_artifacts/campaign`. Use `node tests/metrics.mjs` and `node experiments/metrics.mjs --controls <dev-roots.json>`.

Sampling seed 2017, 4,200 forward games from the start under random, capture and immediate-threat-aware policies. Four random 768-slot windows per sector across 25 sectors. Rejected 4,259 aliases. Deduplicated by lexicographically least mover and opponent masks over 16 maps with both reserves, packed low to high as 24/24/4/4. F1 uses ASCII `morris-f1-1009` followed by this eight-byte little-endian word. First eight SHA-256 bytes big-endian modulo 10,000, boundaries 8,000 and 9,000. Root split is independent of literal color, orientation and repetition history. Set labels may query neighboring splits for backups. Never use held-out successors as separate training inputs. Repeated opening prefixes are unavoidable in match trials.

275,672 unique families including 203,344 witnessed. Train 220,650, validation 27,562, sealed 27,460 with label sentinel −2. The 32.812 s run included setup, generation, deduplication, 248,212 retained labels and serialization, about 7,565 labels/s. Peak process 176,603,136 bytes. Validation action extraction took 2.00 s for 1,800 roots and 28,176 actions. 180 have one outcome-preserving action, 802 no child family in the training pool. Uniform legal expected harm 30.98%, worst mover 916/1,800, Strong 0. No claims of independent human frequencies. The position set mixes synthetic and forward samples. Keep raw labels and traces external.
