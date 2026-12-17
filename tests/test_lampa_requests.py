"""Reading the Lampa request set from Langfuse through an in-memory HTTP double."""

from __future__ import annotations

import os
from typing import Any

import pytest

from scripts.eval_trailers import GoldenSetError
from scripts.lampa_requests import load_lampa_requests


def _item(item_id: str, **over: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": item_id,
        "status": "ACTIVE",
        "datasetId": "ds",
        "input": {
            "film": {
                "ru_title": "Гнев",
                "original_title": "Man on Fire",
                "year": 2026,
                "season": 2,
                "series": True,
            },
            "candidates": [
                {"video_id": "ours", "title": "Гнев 2 сезон трейлер"},
                {"video_id": "alien", "title": "Гнев 2026 трейлер"},
            ],
        },
        "expectedOutput": None,
    }
    item.update(over)
    return item


def test_items_of_every_page_load(langfuse: Any) -> None:
    get = langfuse(
        [
            _item("a", expectedOutput={"correct": "ours", "trap": ["alien"]}),
            _item("b"),
        ],
        [
            _item("c", expectedOutput={"correct": None}),
            _item("d", status="ARCHIVED"),
        ],
    )
    loaded = load_lampa_requests(os.environ, get)
    assert [r.item_id for r in loaded] == ["a", "b", "c"]
    assert [r.case.labelled for r in loaded] == [True, False, True]
    assert (loaded[0].case.correct, loaded[0].case.trap) == (["ours"], ["alien"])
    assert loaded[2].case.correct is None
    assert (loaded[0].case.film.season, loaded[0].case.film.series) == (2, True)
    assert loaded[0].link == (
        "https://cloud.langfuse.com/project/proj/datasets/ds/items/a"
    )


@pytest.mark.parametrize(
    "answer",
    [
        {"correct": "typo"},
        {"correct": ["typo"]},
        {"correct": ["ours"], "trap": ["typo"]},
        {"correct": ["ours"], "traps": ["alien"]},
        {"trap": ["alien"]},
        {},
        "ours",
    ],
)
def test_answer_outside_pool_rejected(langfuse: Any, answer: Any) -> None:
    get = langfuse([_item("item-1", expectedOutput=answer)])
    with pytest.raises(GoldenSetError) as excinfo:
        load_lampa_requests(os.environ, get)
    assert "item-1" in str(excinfo.value)
    assert "typo" not in str(excinfo.value)
