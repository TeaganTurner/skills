"""Startup step 1: turn the shipped CSV into the JSON the server loads.

In a real app this is where you would download model weights (for example with
metaflow's S3) before the server starts.
"""
import argparse
import csv
import json

parser = argparse.ArgumentParser()
parser.add_argument("--csv", required=True)
parser.add_argument("--out", required=True)
args = parser.parse_args()

with open(args.csv, newline="") as f:
    prices = {row["item"]: float(row["price"]) for row in csv.DictReader(f)}
with open(args.out, "w") as f:
    json.dump(prices, f)
print(f"prepared {len(prices)} prices -> {args.out}")
