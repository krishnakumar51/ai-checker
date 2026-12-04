import json
from pathlib import Path

import pytest

from grounded_checker import check_grounding


EXAMPLES = Path(__file__).parent / "examples"


@pytest.mark.parametrize(
    ("case_name", "expected"),
    [
        ("supported", ["SUPPORTED", "SUPPORTED", "SUPPORTED"]),
        ("unsupported", ["UNSUPPORTED", "UNSUPPORTED", "UNSUPPORTED"]),
        ("mixed", ["SUPPORTED", "SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]),
    ],
)
def test_example_cases(case_name, expected):
    case = json.loads((EXAMPLES / f"{case_name}.json").read_text(encoding="utf-8"))
    results = check_grounding(case["reference"], case["answer"])

    assert [item["verdict"] for item in results] == expected
    for item in results:
        assert item["claim"]
        assert item["reason"]
        if item["verdict"] == "UNSUPPORTED":
            assert item["evidence"] in case["reference"]
            assert "not provide enough" in item["reason"]
        else:
            assert item["evidence"] in case["reference"]


def test_numerical_contradiction():
    result = check_grounding("Returns are accepted within 30 days.", "Returns are accepted within 60 days.")[0]
    assert result["verdict"] == "CONTRADICTED"
    assert "30 days" in result["evidence"]
    assert "different number" in result["reason"]


def test_negation_contradiction():
    result = check_grounding("Returns are accepted for opened items.", "Returns are not accepted for opened items.")[0]
    assert result["verdict"] == "CONTRADICTED"
    assert result["evidence"] == "Returns are accepted for opened items."
    assert "negation" in result["reason"]


def test_empty_inputs():
    assert check_grounding("Some policy text.", "") == []
    result = check_grounding("", "Customers receive free express shipping.")[0]
    assert result["verdict"] == "UNSUPPORTED"
    assert result["evidence"] == ""
    assert "reference is empty" in result["reason"]


def test_high_similarity_with_invented_detail_is_not_supported():
    result = check_grounding(
        "Customers may return unused items within 30 days of delivery.",
        "Customers may return unused items within 30 days of delivery for free.",
    )[0]
    assert result["verdict"] == "UNSUPPORTED"
    assert result["evidence"] == "Customers may return unused items within 30 days of delivery."
    assert "not provide enough" in result["reason"]
