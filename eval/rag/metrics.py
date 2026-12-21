from statistics import mean


def score(ranked, gold, k):
    relevant = set(gold)
    if not relevant:
        return {}
    tp = len(set(ranked[:k]) & relevant)
    rr = next((1 / n for n, c in enumerate(ranked, 1) if c in relevant), 0)
    return dict(hit=int(tp > 0), precision=tp / k, recall=tp / len(relevant), rr=rr)


def macro(rows):
    return {
        key: mean(row[key] for row in rows if key in row)
        for key in sorted({key for row in rows for key in row})
    }


KS = (1, 3, 5)
SENSITIVITY_WEIGHT = 0.05


def fact_coverage(ranked, required_facts, k):
    """One vote per K fact, irrespective of how many alternative chunks match."""
    facts = [f for f in required_facts if f["source"] == "K"]
    if not facts:
        return None
    selected = set(ranked[:k])
    return sum(not selected.isdisjoint(f["supporting_chunk_ids"]) for f in facts) / len(facts)


def retrieval_scores(ranked, gold, facts):
    result = {}
    for k in KS:
        values = score(ranked, gold, k)
        coverage = fact_coverage(ranked, facts, k)
        if coverage is not None:
            values["fact_coverage"] = coverage
        result[str(k)] = values
    return result


def ceilings(labels):
    """Per-query theoretical bounds, without opening any retrieval results."""
    sizes = [len(set(row["relevant_chunk_ids"])) for row in labels]
    positive = [n for n in sizes if n]
    return [
        dict(
            k=k,
            n=len(positive),
            excluded=len(sizes) - len(positive),
            precision_max=mean(min(k, n) / k for n in positive) if positive else None,
            recall_max=mean(min(k, n) / n for n in positive) if positive else None,
        )
        for k in KS
    ]


def sensitivity_scores(hits, gold, facts):
    ordered = sorted(
        hits, key=lambda h: (-(h["dense"] + SENSITIVITY_WEIGHT * h["affinity"]), h["chunk_id"])
    )
    return retrieval_scores([h["chunk_id"] for h in ordered], gold, facts)


def tune(rows):
    def metrics(k, w):
        return macro(
            [
                score(
                    [
                        h["chunk_id"]
                        for h in sorted(
                            r["hits"],
                            key=lambda h: (-h["dense"] - w * h["affinity"], h["chunk_id"]),
                        )
                    ],
                    r["gold"],
                    k,
                )
                for r in rows
                if r["mode"] == "m2_c"
            ]
        )

    recalls = {k: metrics(k, 0)["recall"] for k in [1, 3, 5]}
    k = min(i for i in recalls if recalls[i] >= max(recalls.values()) - 0.05)
    grid = {w: metrics(k, w) for w in [0, 0.02, 0.05, 0.10, 0.15]}
    weight = max(grid, key=lambda w: (grid[w]["rr"], grid[w]["recall"], -w))
    return dict(k=k, weight=weight, recalls=recalls, grid=grid)
