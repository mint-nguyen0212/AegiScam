"""Label-only report. No retrieval, model, DB or network access."""

import csv
import json
import sys
from pathlib import Path

from eval.rag.metrics import ceilings


def report(data):
    for split in ("dev", "test"):
        labels = [
            json.loads(line)
            for line in (data / f"qa_{split}.jsonl").read_text("utf-8").splitlines()
        ]
        for result in ceilings(labels):
            yield dict(split=split, **result)


if __name__ == "__main__":
    data = Path(__file__).resolve().parents[2] / "data/rag/eval"
    results = list(report(data))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)
