"""Post-deployment smoke test of the fraud API running in Kubernetes.

    python scripts/smoke_test.py http://127.0.0.1:30080 [--expect-version 4]

Checks: /health is ok, a known legitimate and a known fraudulent transaction are classified
correctly, and requests through the Service are answered by all replicas (load balancing).
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

SAMPLES = json.loads((Path(__file__).resolve().parents[1] / "tests" / "sample_transactions.json").read_text())


def call(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--expect-version")
    ap.add_argument("--replicas", type=int, default=3)
    a = ap.parse_args()
    base = a.url.rstrip("/")

    for _ in range(30):
        try:
            h = call(base + "/health")
            break
        except Exception:  # noqa: BLE001
            time.sleep(2)
    else:
        sys.exit("API not reachable")
    print("health:", h)
    if a.expect_version and h["model_version"] != a.expect_version:
        sys.exit(f"expected model version {a.expect_version}, got {h['model_version']}")

    ok = True
    for label, expected in (("legitimate", "Legitimate"), ("fraudulent", "Fraudulent")):
        for tx in SAMPLES[label]:
            r = call(base + "/predict", tx)
            good = r["prediction"] == expected
            ok &= good
            print(f"{'PASS' if good else 'FAIL'}  expected {expected:10s} got {r['prediction']:10s} "
                  f"p={r['fraud_probability']:.4f}  pod={r['served_by']}")

    pods = {call(base + "/predict", SAMPLES["legitimate"][0])["served_by"] for _ in range(30)}
    print(f"30 requests answered by {len(pods)} pod(s): {sorted(pods)}")
    if len(pods) < a.replicas:
        print(f"WARN: expected {a.replicas} replicas to answer")
    if not ok:
        sys.exit("smoke test FAILED")
    print("smoke test PASSED")


if __name__ == "__main__":
    main()
