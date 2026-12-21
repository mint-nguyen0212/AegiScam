from eval.rag.metrics import (
    ceilings,
    fact_coverage,
    retrieval_scores,
    score,
    sensitivity_scores,
    tune,
)
from eval.rag.summarize import generation_groups, grouped_retrieval


def knowledge(*ids):
    return {"source": "K", "supporting_chunk_ids": list(ids)}


def test_alternatives_and_sources():
    facts = [knowledge("a", "b"), knowledge("c"), {"source": "E"}, {"source": "policy"}]
    assert fact_coverage(["b", "a", "a"], facts, 3) == 0.5
    assert fact_coverage(["c", "b"], facts, 3) == 1
    assert fact_coverage([], facts, 5) == 0
    assert fact_coverage(["a"], facts[2:], 1) is None
    assert fact_coverage(["a"], [knowledge("a"), knowledge("a", "c")], 1) == 1


def example(i, facts, ranked, prompt):
    gold = list({ref for f in facts for ref in f["supporting_chunk_ids"]})
    return dict(
        id=str(i),
        mode="m2",
        condition="correct",
        gold=gold,
        scores=retrieval_scores(ranked, gold, facts),
        prompt_fact_coverage=fact_coverage(prompt, facts, 3),
        knowledge_truncated=len(prompt) < len(ranked[:3]),
    )


def test_macro_and_prompt():
    ranked = ["a", "b", "c", "d", "e"]
    first = example(1, [knowledge("a"), knowledge("c"), knowledge("e")], ranked, ranked[:2])
    second = example(2, [knowledge("a")], ranked, ranked[:3])
    third = example(3, [], ranked, ranked[:3])
    table = grouped_retrieval([first, second, third], 3)
    top = {int(r["k"]): r for r in table if r["condition"] == "all"}
    assert set(top) == {1, 3, 5}
    assert top[1]["fact_coverage"] == (1 / 3 + 1) / 2
    assert top[3]["fact_coverage"] == (2 / 3 + 1) / 2
    assert top[5]["fact_coverage"] == 1
    assert top[3]["prompt_fact_coverage"] == (1 / 3 + 1) / 2
    assert top[3]["truncated_n"] == 1 and top[3]["excluded"] == 1
    assert top[3]["n"] == 2 and "prompt_fact_coverage" not in top[5]
    assert all(
        row["n"] == 0 and "fact_coverage" not in row for row in table if row["condition"] == "none"
    )
    for k in top:
        for key, value in score(ranked, first["gold"], k).items():
            assert first["scores"][str(k)][key] == value


def test_gold_bounds():
    labels = [dict(relevant_chunk_ids=g) for g in [["a"], list("abcdef"), []]]
    a, b, c = ceilings(labels)
    assert a["precision_max"] == 1 and b["recall_max"] == 0.75
    assert c["precision_max"] == 0.6 and c["excluded"] == 1
    assert ceilings([])[0]["precision_max"] is None


def test_sensitivity_does_not_change_selection():
    hits = [dict(chunk_id="a", dense=0.9, affinity=0), dict(chunk_id="b", dense=0.89, affinity=1)]
    rows = [dict(mode="m2_c", hits=hits, gold=["a"])]
    assert tune(rows)["weight"] == 0
    assert sensitivity_scores(hits, ["a"], [knowledge("a")])["1"]["fact_coverage"] == 0
    assert hits[0]["chunk_id"] == "a"
    assert tune(rows)["k"] == 1


def test_generation_groups():
    rows = [dict(id="x", mode="m1", condition="incorrect", grounded=True, events=[])]
    judge = [dict(id="x", mode="m1", scores={"faithfulness": 0.75})]
    groups = generation_groups(rows, judge)
    assert len(groups) == 4
    assert next(r for r in groups if r["condition"] == "incorrect")["faithfulness_n"] == 1
    assert sum(r["n"] for r in groups) == 1
