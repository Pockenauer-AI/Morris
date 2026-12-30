"""Single-thread Release comparison, rounds reported as raw operations/second."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import timeit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from reference import State

FIXTURES = json.loads((ROOT / "tests/perft.json").read_text())
NAMES = ["early", "late", "dense", "sparse", "fly", "heavy"]


def main():
    directory = ROOT / "build/Release"
    exe = directory / ("engine_bench.exe" if sys.platform == "win32" else "engine_bench")
    result = subprocess.check_output([exe, *(FIXTURES[name][0] for name in NAMES)], text=True)
    sizes, *rows, memory = map(json.loads, result.splitlines())
    print(sizes, memory)
    for name, row in zip(NAMES, rows, strict=True):
        text, actions, _, nodes = FIXTURES[name]
        state = State.parse(text)
        if (actions, nodes, state.text()) != (row["actions"], row["nodes"], row["position"]):
            raise ValueError(f"{name} fixture changed")
        timer = timeit.Timer(state.turns)
        n = 16
        while timer.timeit(n) < .025:
            n *= 2
        row["reference"] = [n / t for t in timer.repeat(7, n)]
        print(name, "median / min / max per second")
        for task, series in row.items():
            if isinstance(series, list):
                print(f"  {task:12} {statistics.median(series):12,.0f} {min(series):12,.0f} {max(series):12,.0f}")
    output = dict(sizes=sizes, measurements=dict(zip(NAMES, rows)), metadata=memory)
    target = directory / "engine-bench.json"
    target.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print("Raw rates:", target)


if __name__ == "__main__":
    main()
