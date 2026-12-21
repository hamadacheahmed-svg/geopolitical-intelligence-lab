"""Re-check the programme's stored evidence. Standard library only; run from any folder:

    python docs/gil/history/evidence/verify.py

1. every stored file matches SHA256SUMS.txt;
2. each results file equals the results block in the stored job log of the same run;
3. the repeated runs of each experiment agree within the protocols' 1e-6 tolerance;
4. all experiments used the same version of each shared input file;
5. the original HX003 archive has the checksum GitHub recorded, its unpacked copies are
   unchanged, and its results agree with the job log.
"""
import gzip
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIRS = {"HX001": ("50317443761", "50319295357"), "HX002": ("50324118406", "50324160923"),
         "HX003": ("50742428866", "50742442419"), "HX004": ("50890310200", "50891733242"),
         "HX005": ("50894244314", "50894263103")}

ARCHIVE = "hx003-run-50742442419"
ARCHIVE_SHA256 = "5e470f0bf467b8965bb4bb82f98f39a80fd94fa940c268a67d89820220111e60"


def from_log(exp, run):
    text = gzip.decompress((HERE / "logs" / f"{run}.log.gz").read_bytes()).decode("utf-8-sig")
    lines = [re.sub(r"^\S+Z ", "", line) for line in text.splitlines()]
    a, b = (lines.index(f"====={exp} RESULTS JSON {w}=====") for w in ("BEGIN", "END"))
    return json.loads("\n".join(lines[a + 1:b]))


def flat(o, path=""):
    if isinstance(o, (dict, list)):
        for k, v in (o.items() if isinstance(o, dict) else enumerate(o)):
            yield from flat(v, f"{path}/{k}")
    else:
        yield path, o


def main():
    ok = True
    for line in (HERE / "SHA256SUMS.txt").read_text().splitlines():
        want, name = line.split("  ")
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != want:
            ok = False
            print("CHECKSUM MISMATCH", name)
    for f in sorted((HERE / "results").glob("*.json")):
        exp, run = f.name[:5].upper(), f.stem.split("-")[-1]
        same = json.loads(f.read_text()) == from_log(exp, run)
        ok &= same
        print(f"{f.name}: {'matches its log' if same else 'DIFFERS FROM ITS LOG'}")
    inputs = {}
    for exp, runs in PAIRS.items():
        a, b = (dict(flat(from_log(exp, r))) for r in runs)
        skip = lambda k: "attempts" in k or "elapsed" in k
        # Compare results only; download metadata such as the number of retries may differ.
        keys = [k for k in a if not k.startswith("/data/") and not skip(k)]
        worst, other = 0.0, len({k for k in b if not k.startswith("/data/")} ^ set(keys))
        for k in keys:
            x, y = a[k], b.get(k)
            if x == y:
                continue
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                worst = max(worst, abs(x - y))
            else:
                other += 1
        good = worst <= 1e-6 and other == 0
        ok &= good
        print(f"{exp}: {len(keys)} reported values, largest difference between runs {worst:.1e}, other mismatches {other}")
        for values in (a, b):
            for k, v in values.items():
                if k.endswith("sha256"):
                    inputs.setdefault(k.replace("/data/inputs/", "/data/"), set()).add(v)
    for k, v in sorted(inputs.items()):
        ok &= len(v) == 1
        print(f"{k}: {'one version in every run' if len(v) == 1 else 'MORE THAN ONE VERSION'}")
    path = HERE / "archives" / f"{ARCHIVE}-lab-history-results.zip"
    good = hashlib.sha256(path.read_bytes()).hexdigest() == ARCHIVE_SHA256
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            good &= z.read(name) == (HERE / "archives" / ARCHIVE / name).read_bytes()
        full = dict(flat(json.loads(z.read("hx003/hx003_results.json"))))
    good &= all(full.get(k) == v for k, v in flat(from_log("HX003", "50742442419")))
    ok &= good
    print(f"HX003 original archive: {'verified' if good else 'PROBLEM'}")
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
