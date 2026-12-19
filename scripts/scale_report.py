"""Turns a scale test's replica samples into a short markdown report."""
import csv
import sys
from pathlib import Path

out = Path(sys.argv[1])
rows = list(csv.DictReader((out / "replicas.csv").open()))
t0 = int(rows[0]["t"])
first_two = next((int(r["t"]) - t0 for r in rows if int(r["ready_replicas"]) >= 2), None)
load_end = max(int(r["t"]) for r in rows if r["phase"] == "load") - t0
back_to_one = next((int(r["t"]) - t0 for r in rows if r["phase"] == "cooldown" and int(r["ready_replicas"]) <= 1), None)

print("### Autoscaling run\n")
print("| Event | Seconds from start |\n| --- | --- |")
print(f"| Second replica ready | {first_two if first_two is not None else 'never'} |")
print(f"| Load stopped | {load_end} |")
print(f"| Back to one replica | {back_to_one if back_to_one is not None else 'not within 5 min'} |")
print()
print((out / "burst.md").read_text())
print("Replica timeline (s: ready):", " ".join(f"{int(r['t']) - t0}:{r['ready_replicas']}" for r in rows[::3]))
