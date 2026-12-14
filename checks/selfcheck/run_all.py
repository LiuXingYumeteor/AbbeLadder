#!/usr/bin/env python3
"""跑全部环境自检。

    python checks/selfcheck/run_all.py
    python checks/selfcheck/run_all.py --json /logs/selfcheck.json
    python checks/selfcheck/run_all.py --only check_units,check_fresnel
"""
import argparse
import importlib
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CHECKS = [
    "check_units",
    "check_fresnel",
    "check_grating_k",
    "check_evanescent_decay",
    "check_convergence",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    ap.add_argument("--only", default=None)
    args = ap.parse_args()

    names = CHECKS if not args.only else [n.strip() for n in args.only.split(",") if n.strip()]

    results = []
    for name in names:
        t0 = time.time()
        try:
            mod = importlib.import_module(f"checks.selfcheck.{name}")
            r = mod.run()
        except Exception:  # noqa: BLE001
            r = {"name": name, "passed": False,
                 "detail": traceback.format_exc(limit=4).splitlines()[-1]}
        r.setdefault("name", name)
        r["elapsed_s"] = round(time.time() - t0, 1)
        results.append(r)

        status = "PASS" if r.get("passed") else "FAIL"
        metric = r.get("metric", {})
        print(f"[{status}] {r['name']:<24} {r['elapsed_s']:>6.1f}s  {json.dumps(metric, ensure_ascii=False)}")
        if not r.get("passed") and r.get("detail"):
            print(f"         {r['detail']}")

    ok = all(r.get("passed") for r in results)
    summary = {
        "passed": ok,
        "n_total": len(results),
        "n_passed": sum(bool(r.get("passed")) for r in results),
        "results": results,
    }
    print()
    print(f"== selfcheck: {summary['n_passed']}/{summary['n_total']} passed ==")

    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
        print(f"   -> {args.json}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
