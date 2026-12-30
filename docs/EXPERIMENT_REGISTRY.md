# Experiment registry

## E00 · Baseline

30 December 2026, revision 842f6e1, existing Release builds. Verified the 65 local M2B source digests including the private test fixture. Opening perft 5 reached 5,140,800 leaves. Ran test_rules (14), test_teacher (11), test_malom (7), test_malom_live (4). All passed. Local subprocess elapsed times 17.72, 0.82, 1.05 and 1.01 seconds. The latter requires the untracked live fixture. No claims of standalone agent strength follow.

## E01 · Portable rules and controls

Node 24.12, CPython 3.12.5. Run `node tests/web_rules.mjs`, `python -B tests/web_rules.py`, `python -B tests/test_controls.py` and `python -B experiments/controls.py --private-comparison`. Use the existing M1 native Release DLL and local teachers. Web perft 5 matched. Differential seed 148139, 6,000 artificial states, 156,175 complete turns and 160 games all matched M1, including literal history. The initial harness rejected a Python list versus tuple. Correcting the container type left the native values unchanged. Five control groups passed including budget failure, replay corruption, censorship and all ties.

Seed 4013 + pair offsets, empty start, both seats, std-match-v1, 600 ply cap, 20,000 permitted probes and 15 s per decision. Random split 1–1 with capture. Craft beat capture twice. WDL-only and Strong drew twice by clock. Strong and independent pressure drew twice by repetition. Pressure beat Craft twice by blockade. Private functional comparison against Strong drew once by clock and once by repetition. No other private records exported. The run took 1.56 s, 1.20 CPU s, peak process 93,175,808 bytes. Replayed all ten unrestricted games. These are smoke checks with one start. Pressure breaks Strong ties on draws using legal losing reply fraction, fast concessions and safe count. Standalone heuristic agents have no safety guarantee.
