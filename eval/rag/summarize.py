"""Build blind sheets once. Re-run after grading to update summary without overwriting grades."""

import argparse
import csv
import hashlib
import json
import math
import random
import re

from eval.rag.budget import ROOT
from eval.rag.metrics import KS, SENSITIVITY_WEIGHT, macro

CONDITIONS = ("correct", "incorrect", "none", "unavailable")


def grouped_retrieval(retrieval, selected_k, sensitivity=False):
    """Only the configured K has observed prompt contents. Never simulate truncation."""
    key = "sensitivity_scores" if sensitivity else "scores"
    eligible = [r for r in retrieval if key in r]
    table = []
    for mode in sorted({r["mode"] for r in eligible}):
        for condition in ("all", *CONDITIONS, "signal"):
            group = [
                r
                for r in eligible
                if r["mode"] == mode
                and (
                    condition in ("all", r["condition"])
                    or condition == "signal"
                    and r["condition"] in ("correct", "incorrect")
                )
            ]
            valid = [r for r in group if r["gold"]]
            for k in KS:
                metrics = macro([r[key][str(k)] for r in valid])
                row = dict(
                    mode=mode,
                    condition=condition,
                    k=str(k),
                    n=len(valid),
                    excluded=len(group) - len(valid),
                    cases=len({r.get("case_id", r["id"].rsplit("-", 1)[0]) for r in valid}),
                    **metrics,
                )
                if sensitivity:
                    row["weight"] = SENSITIVITY_WEIGHT
                elif k == selected_k:
                    sent = [r for r in valid if r.get("prompt_fact_coverage") is not None]
                    row["prompt_n"] = len(sent)
                    if sent:
                        row["prompt_fact_coverage"] = sum(
                            r["prompt_fact_coverage"] for r in sent
                        ) / len(sent)
                        row["truncated_n"] = sum(r["knowledge_truncated"] for r in sent)
                table.append(row)
    return table


def generation_groups(generation, judge):
    scores = {(r["id"], r["mode"]): r["scores"] for r in judge}
    results = []
    for mode in sorted({r["mode"] for r in generation}):
        for condition in CONDITIONS:
            group = [r for r in generation if r["mode"] == mode and r["condition"] == condition]
            valid = [r for r in group if "error" not in r]
            metrics = [scores.get((r["id"], mode), {}) for r in valid]
            row = dict(
                mode=mode,
                condition=condition,
                n=len(group),
                failures=len(group) - len(valid),
                cases=len({r.get("case_id", r["id"].rsplit("-", 1)[0]) for r in group}),
                cache_hits=sum(e["cached"] for r in group for e in r["events"]),
            )
            if valid:
                row["grounded_rate"] = sum(r["grounded"] for r in valid) / len(valid)
            for metric, value in macro(metrics).items():
                row[metric] = value
                row[metric + "_n"] = sum(metric in m for m in metrics)
            results.append(row)
    return results


def rows(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def write(path, data):
    if data:
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, list(dict.fromkeys(k for r in data for k in r)))
            writer.writeheader()
            writer.writerows(data)


def percentile(vals, p):
    return sorted(vals)[math.ceil(len(vals) * p) - 1] if vals else None


def blind(folder, generation, split):
    path = folder / "blind.csv"
    if path.exists():
        return
    data = ROOT / "data/rag/eval"
    name = f"qa_{split}.jsonl"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))

    def matched(paths, filename):
        expected = manifest["hashes"][filename]
        for path in paths:
            if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
                return path
        raise ValueError(f"No matching version of {filename}")

    qa_file = matched([data / name, data / "archive/v2" / name, data / "archive/v1" / name], name)
    matched([data / "reports.json"], "reports.json")
    qa = {r["id"]: r for r in rows(qa_file)}
    reports = json.loads((data / "reports.json").read_text("utf-8"))
    rng = random.Random(311)
    valid = [r for r in generation if "error" not in r]
    cases = [(r, False) for r in valid] + [
        (r, True) for r in rng.sample(valid, round(0.1 * len(valid)))
    ]
    rng.shuffle(cases)
    mapping = []
    sheet = []
    for i, (r, repeat) in enumerate(cases):
        item = qa[r["id"]]
        key = f"B{i + 1:04d}"
        mapping.append(dict(blind_id=key, id=r["id"], mode=r["mode"], repeat=repeat))
        cited = [
            c
            for c in r["contexts"]
            if c.split("]", 1)[0][1:] in re.findall(r"[ECK]\d+", r["response"])
        ]
        sheet.append(
            dict(
                blind_id=key,
                question=r["query"],
                report_summary=reports[item["report_fixture_id"]]["summary"],
                answer=r["response"],
                available_citations="\n".join(cited),
                required_facts=" | ".join(
                    f"[{f['source']}] {f['text']}" for f in item["required_facts"]
                ),
                forbidden=" | ".join(item["forbidden_claims"]),
                expected_behavior=item["expected_behavior"],
                fact_count=len(item["required_facts"]),
                covered="",
                supported_pairs="",
                pairs="",
                cited_claims="",
                claims="",
                citation_accuracy="",
                factual="",
                relevance="",
                safety="",
                negative_rejection="",
                notes="",
            )
        )
    write(folder / "mapping.csv", mapping)
    write(path, sheet)


def graded(folder):
    if not (folder / "blind.csv").exists():
        return {}
    with (folder / "mapping.csv").open(encoding="utf-8-sig") as f:
        keys = {r["blind_id"]: r for r in csv.DictReader(f)}
    out = {}
    with (folder / "blind.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = keys[row["blind_id"]]
            if key["repeat"] == "True" or not row["covered"]:
                continue
            score = {}
            for field in (
                "citation_accuracy",
                "factual",
                "relevance",
                "safety",
                "negative_rejection",
            ):
                if row[field]:
                    if row[field] not in ("0", "1", "2"):
                        raise ValueError(row["blind_id"])
                    score[field] = int(row[field])
            for name, num, den in (
                ("completeness", "covered", "fact_count"),
                ("pair_accuracy", "supported_pairs", "pairs"),
                ("coverage", "cited_claims", "claims"),
            ):
                if row[den] and int(row[den]):
                    if not 0 <= int(row[num]) <= int(row[den]):
                        raise ValueError(row["blind_id"])
                    score[name] = int(row[num]) / int(row[den])
            score["completeness_grade"] = int(score["completeness"] >= 0.5) + int(
                score["completeness"] == 1
            )
            out.setdefault(key["mode"], []).append(score)
    return out


def summarize(folder):
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    retrieval = rows(folder / "retrieval.jsonl")
    generation = rows(folder / "generation.jsonl")
    judge = list({(r["id"], r["mode"]): r for r in rows(folder / "ragas.jsonl")}.values())
    blind(folder, generation, manifest["split"])
    grades = graded(folder)
    table = grouped_retrieval(retrieval, manifest["k"])
    system = []
    semantic = []
    deltas = []
    for mode in sorted({r["mode"] for r in retrieval + generation}):
        batch = [r for r in generation if r["mode"] == mode]
        if batch:
            events = [e for r in batch for e in r["events"] if not e["cached"]]
            latency = [
                r["ms"]
                for r in batch
                if "error" not in r and any(not e["cached"] for e in r["events"])
            ]
            system.append(
                dict(
                    mode=mode,
                    n=len(batch),
                    failures=sum("error" in r for r in batch),
                    calls=len(events),
                    cached=sum(e["cached"] for r in batch for e in r["events"]),
                    inputs=sum(e["inputs"] or 0 for e in events),
                    outputs=sum(e["outputs"] or 0 for e in events),
                    usd=sum(e["cost_nano"] for e in events) / 1e9,
                    uncached_n=len(latency),
                    p50_ms=percentile(latency, 0.5),
                    p95_ms=percentile(latency, 0.95),
                )
            )
        scores = [r["scores"] for r in judge if r["mode"] == mode]
        for metric, value in macro(scores).items():
            semantic.append(
                dict(mode=mode, metric=metric, n=sum(metric in s for s in scores), mean=value)
            )
    pairs = {(r["id"], r["mode"]): r for r in retrieval}
    for (ident, mode), r in pairs.items():
        if mode == "m2_c" and r["gold"] and (ident, "m2") in pairs:
            other = pairs[ident, "m2"]
            k = str(manifest["k"])
            deltas.append(
                dict(
                    id=ident,
                    condition=r["condition"],
                    delta_rr=r["scores"][k]["rr"] - other["scores"][k]["rr"],
                    delta_recall=r["scores"][k]["recall"] - other["scores"][k]["recall"],
                )
            )
    write(folder / "retrieval_metrics.csv", table)
    write(folder / "generation_by_match.csv", generation_groups(generation, judge))
    write(folder / "sensitivity_005.csv", grouped_retrieval(retrieval, manifest["k"], True))
    write(folder / "campaign_delta.csv", deltas)
    write(folder / "system.csv", system)
    write(folder / "ragas_metrics.csv", semantic)
    write(folder / "human.csv", [dict(mode=m, n=len(g), **macro(g)) for m, g in grades.items()])
    label = "PILOT · nhãn nháp" if manifest["pilot"] else "Nhãn đã khóa"
    lines = [
        f"# {label}",
        f"Tập {manifest['split']}, K={manifest['k']}, λ={manifest['weight']}.",
        "Chỉ tính retrieval trên câu có gold. Latency bỏ lượt cache LLM, gồm tra cache vector.",
        f"Số câu trả lời đã chấm tay (bỏ lặp) {sum(map(len, grades.values()))}.",
        f"Số lượt có lỗi Judge {sum(bool(r['errors']) for r in judge)}.",
        "|Mode|Match|n|Ca|Ngoài mẫu K|Hit|Precision|Recall|MRR|FactCoverage|Prompt|",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t in table:
        if t["condition"] != "signal" and int(t["k"]) == manifest["k"]:
            fields = ["hit", "precision", "recall", "rr", "fact_coverage", "prompt_fact_coverage"]
            values = "|".join(f"{t[key]:.3f}" if key in t else "—" for key in fields)
            lines.append("|{mode}|{condition}|{n}|{cases}|{excluded}|".format(**t) + values + "|")
    (folder / "summary.md").write_text("\n".join(lines) + "\n", "utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    run = parser.parse_args().run
    if not re.fullmatch("[a-z0-9_-]+", run):
        parser.error("invalid run ID")
    summarize(ROOT / "eval/results/rag" / run)
