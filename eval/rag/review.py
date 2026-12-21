"""Editable human QA review. Explicit approvals are bound to the exact source records."""

import argparse
import csv
import json

from eval.rag.run import DATA, OUT, dataset, digest, load, read


def sheet_path(split):
    version = "v2_1" if split == "test" else "v2"
    return OUT / f"review_{split}_{version}.csv"


def review_rows(split):
    dataset(split, True)
    reports = read(DATA / "reports.json")
    chunks = {c["chunk_id"]: c for c in load("kb-v1").chunks}
    for line in (DATA / f"qa_{split}.jsonl").read_text("utf-8").splitlines():
        r = json.loads(line)
        report = reports[r["report_fixture_id"]]
        ids = r["relevant_chunk_ids"]
        facts = []
        for fact in r["required_facts"]:
            refs = ", ".join(fact.get("supporting_chunk_ids", []))
            facts.append(f"[{fact['source']}] {fact['text']}" + (f" ← {refs}" if refs else ""))
        yield (
            r,
            dict(
                id=r["id"],
                signature=signature(r, report),
                query=r["query"],
                summary=report["summary"],
                match=r["campaign_match_condition"],
                behavior=r["expected_behavior"],
                facts="\n".join(facts),
                gold=" | ".join(ids),
                reference=r["reference_answer"],
                knowledge_reference=r["knowledge_reference_answer"] or "",
                forbidden=" | ".join(r["forbidden_claims"]),
                sections="\n\n".join(f"{key}\n{chunks[key]['text']}" for key in ids),
                approve="",
                notes="",
            ),
        )


def export(split):
    target = sheet_path(split)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = [fields for _, fields in review_rows(split)]
    with target.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def signature(row, report):
    return digest(json.dumps([row, report, load("kb-v1").chunks], sort_keys=True).encode())


def freeze(split, reviewer):
    if not reviewer.strip():
        raise ValueError("reviewer required")
    file = DATA / f"qa_{split}.jsonl"
    with sheet_path(split).open(encoding="utf-8-sig", newline="") as f:
        approvals = list(csv.DictReader(f))
    lines = []
    for (r, expected), approval in zip(review_rows(split), approvals, strict=True):
        if approval.get("approve") != "YES" or any(
            approval.get(k, "").replace("\r\n", "\n") != value
            for k, value in expected.items()
            if k not in ("approve", "notes")
        ):
            raise ValueError("Review incomplete or stale: " + r["id"])
        r.update(annotation_status="frozen", reviewed_by=reviewer)
        lines.append(json.dumps(r, ensure_ascii=False))
    temp = file.with_suffix(".reviewed.tmp")
    with temp.open("x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    temp.replace(file)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=["dev", "test"])
    p.add_argument("--freeze-by")
    args = p.parse_args()
    if args.freeze_by:
        freeze(args.split, args.freeze_by)
    else:
        export(args.split)
