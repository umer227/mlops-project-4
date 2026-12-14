"""Download the public credit-card fraud dataset (OpenML id 1597, no login needed).

python src/get_data.py [--out data/creditcard.csv]
"""
import argparse
from pathlib import Path

from sklearn.datasets import fetch_openml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/creditcard.csv")
    ap.add_argument("--cache", default="data/openml_cache")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        print(f"{out} already exists ({out.stat().st_size / 1e6:.1f} MB)")
        return
    ds = fetch_openml(data_id=1597, as_frame=True, data_home=a.cache, parser="auto")
    df = ds.frame
    df = df.rename(columns={ds.target_names[0]: "Class"}) if ds.target_names else df
    df["Class"] = df["Class"].astype(str).str.strip("'").astype(int)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"saved {out}: {df.shape[0]} rows, {df.shape[1]} columns")
    print("class counts:", df["Class"].value_counts().to_dict())


if __name__ == "__main__":
    main()
