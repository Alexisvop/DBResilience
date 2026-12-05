"""Build results/ from committed evidence. With --check, fail if the committed files differ."""

import argparse
import sys

from dbresilience.results import ROOT, build, stale

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true", help="verify only; write nothing")
args = parser.parse_args()
files = build()
if args.check:
    outdated = stale(files)
    if outdated:
        print("Out of date (run scripts/build_results.py):", *outdated, sep="\n  ")
        sys.exit(1)
    print(f"results/ is up to date: {len(files)} files validated against results/schema.json")
    sys.exit(0)
for path, text in files.items():
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
print(f"Wrote {len(files)} validated files under results/")
