import json
from pathlib import Path


def test_benchmark_dataset_has_unique_ids_and_required_fields():
    path = Path(__file__).parents[1] / "data" / "benchmark_prompts.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    for row in rows:
        assert row["category"]
        assert row["prompt"]
        assert isinstance(row["expected_keywords"], list)
