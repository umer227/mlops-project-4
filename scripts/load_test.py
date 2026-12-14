"""Send real transactions from the dataset to the API (for the Grafana dashboard and load-balancing demo).

    .venv\\Scripts\\python.exe scripts\\load_test.py --url http://127.0.0.1:30080 --seconds 120 --rps 10

About 3% of the requests are known frauds (much more than the real 0.17%, so they show up on the dashboard).
Prints how many requests each pod answered.
"""
import argparse
import collections
import json
import random
import time
import urllib.request

import pandas as pd

FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:30080")
    ap.add_argument("--data", default="data/creditcard.csv")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--rps", type=float, default=10)
    ap.add_argument("--fraud-share", type=float, default=0.03)
    a = ap.parse_args()

    df = pd.read_csv(a.data)
    fraud = df[df.Class == 1][FEATURES].to_dict("records")
    legit = df[df.Class == 0].sample(5000, random_state=7)[FEATURES].to_dict("records")
    rng = random.Random(1)
    pods, results, correct, errors, n = collections.Counter(), collections.Counter(), 0, 0, 0
    end = time.time() + a.seconds
    while time.time() < end:
        is_fraud = rng.random() < a.fraud_share
        tx = rng.choice(fraud if is_fraud else legit)
        req = urllib.request.Request(a.url + "/predict", data=json.dumps(tx).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            body = json.loads(urllib.request.urlopen(req, timeout=5).read())
            pods[body["served_by"]] += 1
            results[body["prediction"]] += 1
            correct += body["is_fraud"] == is_fraud
        except Exception as e:  # noqa: BLE001
            errors += 1
            print("error:", e)
        n += 1
        time.sleep(1 / a.rps)
    print(f"sent {n} requests in {a.seconds:.0f}s, errors: {errors}, correct: {correct}/{n - errors}")
    print("predictions:", dict(results))
    print("requests per pod:")
    for pod, c in sorted(pods.items()):
        print(f"  {pod:32s} {c:5d}")


if __name__ == "__main__":
    main()
