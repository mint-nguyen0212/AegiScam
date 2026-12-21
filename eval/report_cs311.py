"""Rebuild the CS311 tables offline from the frozen local experiment and ledger."""

import csv
import hashlib
import json
import shutil
import sqlite3
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
from statistics import mean
from zipfile import ZIP_DEFLATED, ZipFile

from eval.rag.summarize import percentile, rows, write

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "eval/results/rag"
DEV = RUN / "cs311_dev"
RET = RUN / "cs311_retrieval"
FINAL = RUN / "cs311_final"
LOCK = RUN / "official_v1"
DOC = ROOT / "docs/cs311"
DEST = DOC / "results"
MODES = ["m0", "m0_v2", "full", "m1", "m2", "m2_c"]
LABELS = dict(zip(MODES, ["M0", "M0-v2", "Full", "M1", "M2", "M2-C"], strict=True))
METRICS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]


def read(p):
    return json.loads(p.read_text("utf8"))


def table(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def key(r):
    return r["id"], r["mode"]


def verified():
    frozen = read(LOCK / "freeze.json")
    config = read(LOCK / "config.lock.json")
    for path, h in {**frozen["files"], **config["hashes"]}.items():
        if digest(ROOT / path) != h:
            raise ValueError(path)
    assert (config["k"], config["weight"]) == (5, 0.02)
    ids = frozen["judge_ids"]
    assert len(set(ids)) == 32
    gen = rows(FINAL / "generation.jsonl")
    retrieval = rows(RET / "retrieval.jsonl")
    assert len(gen) == 192 and len(retrieval) == 96
    assert set(map(key, gen)) == {(i, m) for i in ids for m in MODES}
    assert set(map(key, retrieval)) == {(i, m) for i in ids for m in MODES[3:]}
    by_key = {key(r): r for r in gen}
    for r in retrieval:
        for field in ["scores", "prompt_chunk_ids", "prompt_fact_coverage", "hits"]:
            assert r[field] == by_key[key(r)][field], (key(r), field)
    assert all("error" not in r for r in gen)
    return frozen, gen, retrieval


def retrieval_tables(retrieval):
    changes = []
    perf = []
    for m in MODES[3:]:
        group = [r for r in retrieval if r["mode"] == m]
        vals = [x["retrieval_ms_cached"] for x in group]
        perf.append(
            dict(
                mode=m,
                n=len(vals),
                cached_p50_ms=percentile(vals, 0.5),
                cached_p95_ms=percentile(vals, 0.95),
            )
        )
    write(DEST / "retrieval_latency.csv", perf)
    for a in retrieval:
        if a["mode"] != "m2":
            continue
        b = next(r for r in retrieval if key(r) == (a["id"], "m2_c"))
        left, right = a["prompt_chunk_ids"], b["prompt_chunk_ids"]
        d = dict(
            id=a["id"],
            condition=a["condition"],
            gold_n=len(a["gold"]),
            top1_before=left[0],
            top1_after=right[0],
            removed=" | ".join(sorted(set(left) - set(right))),
            added=" | ".join(sorted(set(right) - set(left))),
        )
        if a["gold"]:
            for k, v in a["scores"]["5"].items():
                d["delta_" + k] = b["scores"]["5"][k] - v
            d["delta_prompt"] = b["prompt_fact_coverage"] - a["prompt_fact_coverage"]
        changes.append(d)
    write(DEST / "boost.csv", changes)
    ceilings = []
    for split in ("dev", "test"):
        qa = rows(ROOT / f"data/rag/eval/qa_{split}.jsonl")
        ns = [len(set(x["relevant_chunk_ids"])) for x in qa if x["relevant_chunk_ids"]]
        for k in (1, 3, 5):
            ceilings.append(
                dict(
                    split=split,
                    k=k,
                    n=len(ns),
                    excluded=len(qa) - len(ns),
                    precision_max=mean(min(n, k) / k for n in ns),
                    recall_max=mean(min(n, k) / n for n in ns),
                )
            )
    write(DEST / "ceilings.csv", ceilings)


def usage(frozen, gen, judge):
    cache = ROOT / ".rag-cache"
    db = sqlite3.connect((cache / "ledger.sqlite").as_uri() + "?mode=ro", uri=True)
    boundary = frozen["last_id"]
    start = db.execute("select sum(usd) from calls where id<=?", (boundary,)).fetchone()[0]
    assert start == frozen["initial_nano"]
    ids = {e["id"] for r in gen + judge for e in r["events"] if not e["cached"]}
    end = max(ids)
    data = []
    for model, status, n, usd, inputs, outputs, ms in db.execute(
        """select model,status,count(*),sum(usd),sum(inputs),sum(outputs),avg(ms)
        from calls where id>? and id<=? group by model,status order by model,status""",
        (boundary, end),
    ):
        assert status != "held"
        data.append(
            dict(
                model=model,
                status=status,
                calls=n,
                nano_usd=usd,
                usd=usd / 1e9,
                input_tokens=inputs,
                output_tokens=outputs,
                avg_ms=ms,
            )
        )
    write(DEST / "usage.csv", data)
    total = start + sum(x["nano_usd"] for x in data)
    assert total <= frozen["stop_nano"]
    t0 = datetime.fromisoformat(frozen["frozen_at"]).timestamp()
    stats = dict(
        last_id=end,
        baseline_nano=start,
        cumulative_nano=total,
        uncounted_events=len(set(range(boundary + 1, end + 1)) - ids),
        generator_cache_hits=sum(e["cached"] for x in gen for e in x["events"]),
        judge_cache_hits=sum(e["cached"] for x in judge for e in x["events"]),
        voyage={x.name: read(x / "embedding.json") for x in (DEV, RET, FINAL)},
    )
    snapshot = LOCK / "symmetric_count.json"
    if not snapshot.exists():
        snapshot.write_text(
            json.dumps(
                sum(p.stat().st_mtime >= t0 for p in (cache / "symmetric").iterdir() if p.is_file())
            ),
            "utf8",
        )
    stats["symmetric_new_vectors"] = read(snapshot)
    (DEST / "accounting.json").write_text(json.dumps(stats, indent=2) + "\n", "utf8")
    db.close()


def judge_tables(gen, judge):
    latest = {key(r): r for r in judge}
    assert set(latest) == set(map(key, gen))
    results = []
    for r in gen:
        j = latest[key(r)]
        fields = METRICS if r["mode"] in MODES[3:] and r["reference"] else METRICS[:2]
        assert set(fields) == set(j["scores"]) | set(j["errors"])
        results.append(
            dict(
                id=r["id"],
                mode=r["mode"],
                condition=r["condition"],
                **j["scores"],
                errors=json.dumps(j["errors"]) if j["errors"] else "",
            )
        )
    write(DEST / "judge_details.csv", results)
    output = []
    for m in MODES:
        group = [x for x in gen if x["mode"] == m]
        kinds = Counter(k for x in group for k in {c["kind"] for c in x["citations"]})
        output.append(
            dict(
                mode=m,
                n=len(group),
                grounded=sum(x["grounded"] for x in group),
                empty_citations=sum(not x["citations"] for x in group),
                **{k: kinds[k] for k in ("evidence_span", "campaign", "knowledge")},
                knowledge_truncated=sum(bool(x["knowledge_truncated"]) for x in group),
                unique_answers=len(set(x["response"] for x in group)),
            )
        )
    write(DEST / "signals.csv", output)
    paired = []
    for metric in METRICS:
        for left, right in [("m0", "m0_v2"), ("m0_v2", "full"), ("m1", "m2"), ("m2", "m2_c")]:
            deltas = []
            for i, m in latest:
                if m != left:
                    continue
                a, b = [latest[i, t]["scores"].get(metric) for t in (left, right)]
                if a is not None and b is not None:
                    deltas.append(b - a)
            if deltas:
                paired.append(
                    dict(
                        metric=metric,
                        baseline=left,
                        mode=right,
                        n=len(deltas),
                        mean_delta=mean(deltas),
                        better=sum(x > 0 for x in deltas),
                        tie=deltas.count(0),
                        worse=sum(x < 0 for x in deltas),
                    )
                )
    write(DEST / "paired.csv", paired)


def chart(name, title, note, columns, series, limit=1):
    w = 1120
    h = 161 + len(series) * 62
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img"><title>{escape(title)}</title>'
        '<rect width="100%" height="100%" rx="16" fill="#f3f6fa"/>'
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#112d48">'
    ]

    def label(x, y, s, size=18, bold=500):
        doc.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}">{escape(str(s))}</text>'
        )

    label(30, 39, title, 26, 700)
    label(30, 70, note, 17)
    step = 956 / len(columns)
    for j, c in enumerate(columns):
        label(134 + j * step, 112, c, 16, 600)
    for i, (mode, values) in enumerate(series):
        y = 151 + i * 62
        label(30, y, mode, 19, 700)
        color = ["#3365a4", "#08756c", "#a04d19"][i % 3]
        for j, v in enumerate(values):
            x = 134 + j * step
            label(x, y, "—" if v is None else f"{v:.3f}" if limit == 1 else f"{v:.0f}")
            if v is not None:
                for frac, fill in [(1, "#dce4ef"), (v / limit, color)]:
                    doc.append(
                        f'<rect x="{x}" y="{y + 9}" width="{max(0, frac) * (step - 27):.2f}" '
                        f'height="9" rx="4" fill="{fill}"/>'
                    )
    (DEST / name).write_text("\n".join(doc + ["</g></svg>"]), "utf8")


def draw():
    dev = table(DEV / "calibration.csv")
    chart(
        "dev.svg",
        "01    Chọn tham số trên Dev v2",
        "11 câu có gold K   /   Recall chọn K trước, sau đó MRR và Recall chọn λ tại K = 5.",
        ["Recall@1", "Recall@3", "Recall@5", "MRR"],
        [
            (
                f"λ {float(w):.2f}",
                [
                    float(next(x[f] for x in dev if x["weight"] == w and int(x["k"]) == k))
                    for k, f in [(1, "recall"), (3, "recall"), (5, "recall"), (5, "rr")]
                ],
            )
            for w in dict.fromkeys(x["weight"] for x in dev)
        ],
    )
    ret = table(RET / "retrieval_metrics.csv")
    chart(
        "retrieval.svg",
        "02    Truy xuất trên Test v2.1",
        "21 câu có gold K, K = 5. MRR tính trên toàn bộ thứ hạng. Prompt giữ đủ các chunk đã chọn.",
        ["Precision", "Recall", "Hit Rate", "MRR", "Fact Coverage", "Prompt FC"],
        [
            (
                LABELS[x["mode"]],
                [
                    float(x[f])
                    for f in (
                        "precision",
                        "recall",
                        "hit",
                        "rr",
                        "fact_coverage",
                        "prompt_fact_coverage",
                    )
                ],
            )
            for x in ret
            if x["condition"] == "all" and x["k"] == "5"
        ],
    )
    scores = {
        (x["mode"], x["metric"]): float(x["mean"]) for x in table(FINAL / "ragas_metrics.csv")
    }
    chart(
        "ragas.svg",
        "03    RAGAS theo cấu hình",
        "Dấu gạch chỉ mục không áp dụng hoặc thiếu dữ liệu. Xem n trong ragas_metrics.csv.",
        ["Faithfulness", "Answer Relevancy", "Context Precision", "Context Recall"],
        [(LABELS[m], [scores.get((m, f)) for f in METRICS]) for m in MODES],
    )
    system = {x["mode"]: x for x in table(FINAL / "system.csv")}
    series = [(LABELS[m], [float(system[m][k]) for k in ("p50_ms", "p95_ms")]) for m in MODES]
    chart(
        "latency.svg",
        "04    Thời gian trả lời (ms)",
        "Gồm tra cache vector, bỏ lượt cache LLM. Đo local, không gồm đánh giá của Judge.",
        ["P50", "P95"],
        series,
        max(max(vals) for _, vals in series),
    )


def main():
    frozen, gen, retrieval = verified()
    judge = rows(FINAL / "ragas.jsonl")
    DEST.mkdir(exist_ok=True)
    for folder, names in [
        (LOCK, ["freeze.json", "config.lock.json"]),
        (DEV, ["calibration.csv"]),
        (RET, ["retrieval_metrics.csv"]),
        (FINAL, ["generation_by_match.csv", "ragas_metrics.csv", "system.csv"]),
    ]:
        for name in names:
            shutil.copyfile(folder / name, DEST / name)
    retrieval_tables(retrieval)
    judge_tables(gen, judge)
    usage(frozen, gen, judge)
    draw()
    names = (
        "accounting.json boost.csv calibration.csv ceilings.csv config.lock.json dev.svg "
        "freeze.json generation_by_match.csv judge_details.csv latency.svg paired.csv "
        "ragas.svg ragas_metrics.csv retrieval.svg retrieval_latency.csv retrieval_metrics.csv "
        "signals.csv system.csv usage.csv"
    )
    files = [DEST / name for name in names.split()]
    checks = DEST / "SHA256SUMS.txt"
    checks.write_text("".join(f"{digest(p)}  {p.name}\n" for p in files), "utf8")
    with ZipFile(LOCK / "cs311-results.zip", "w", ZIP_DEFLATED) as bundle:
        docs = [DOC / name for name in ("RESULTS.md", "EVALUATION.md", "PILOT.md", "QA_REVIEW.md")]
        for p in [*files, checks, *docs]:
            bundle.write(p, p.relative_to(DOC))


if __name__ == "__main__":
    main()
