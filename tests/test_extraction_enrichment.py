from types import SimpleNamespace

from src.extraction_enrichment import (
    LoanExtraction,
    extract_loan_information,
    get_cache_key,
    load_cached_extraction,
    save_cached_extraction,
    extract_dataframe,
    evaluate_dev_set,
    calculate_evaluation_metrics,
    run_dev_evaluation
)



class FakeModels:
    def generate_content(self, **kwargs):
        return SimpleNamespace(
            text=(
                '{"item_condition": "damaged", '
                '"missing_accessories": ["HDMI cable"], '
                '"extension_requested": false}'
            )
        )


class FakeClient:
    def __init__(self):
        self.models = FakeModels()


def test_extract_loan_information_uses_structured_response():
    client = FakeClient()

    result = extract_loan_information(
        "The fan is cracked. Missing HDMI cable.",
        client=client,
    )

    assert isinstance(result, LoanExtraction)
    assert result.item_condition == "damaged"
    assert result.missing_accessories == ["HDMI cable"]
    assert result.extension_requested is False

import pytest
from pydantic import ValidationError


def test_extract_loan_information_rejects_empty_note():
    client = FakeClient()

    with pytest.raises(ValueError, match="must not be empty"):
        extract_loan_information("", client=client)


def test_extract_loan_information_rejects_invalid_response():
    class InvalidModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text='{"item_condition": "unknown"}'
            )

    class InvalidClient:
        def __init__(self):
            self.models = InvalidModels()

    client = InvalidClient()

    with pytest.raises(ValidationError):
        extract_loan_information(
            "Some loan desk note.",
            client=client,
        )


def test_extract_loan_information_retries_api_errors(monkeypatch):
    calls = {"count": 0}

    class FailingModels:
        def generate_content(self, **kwargs):
            calls["count"] += 1
            raise RuntimeError("Temporary API error")

    class FailingClient:
        def __init__(self):
            self.models = FailingModels()

                                   
    monkeypatch.setattr(
        "src.extraction_enrichment.time.sleep",
        lambda _: None,
    )

    client = FailingClient()

    with pytest.raises(RuntimeError, match="Temporary API error"):
        extract_loan_information(
            "Some loan desk note.",
            client=client,
        )

    assert calls["count"] == 3

def test_extract_loan_information_retries_invalid_response(monkeypatch):
    calls = {"count": 0}

    class InvalidModels:
        def generate_content(self, **kwargs):
            calls["count"] += 1
            return SimpleNamespace(
                text='{"item_condition": "unknown"}'
            )

    class InvalidClient:
        def __init__(self):
            self.models = InvalidModels()

    monkeypatch.setattr(
        "src.extraction_enrichment.time.sleep",
        lambda _: None,
    )

    client = InvalidClient()

    with pytest.raises(ValidationError):
        extract_loan_information(
            "Some loan desk note.",
            client=client,
        )

    assert calls["count"] == 2

def test_cache_key_is_consistent():
    text = "The fan is cracked."

    assert get_cache_key(text) == get_cache_key(text)
    assert get_cache_key(text) != get_cache_key("Different note.")


def test_save_and_load_cached_extraction(tmp_path):
    text = "The fan is cracked."

    extraction = LoanExtraction(
        item_condition="damaged",
        missing_accessories=["HDMI cable"],
        extension_requested=False,
    )

    save_cached_extraction(
        text,
        extraction,
        tmp_path,
    )

    cached = load_cached_extraction(
        text,
        tmp_path,
    )

    assert cached == extraction

def test_extract_loan_information_uses_cache(tmp_path):
    calls = {"count": 0}

    class CountingModels:
        def generate_content(self, **kwargs):
            calls["count"] += 1
            return SimpleNamespace(
                text=(
                    '{"item_condition": "damaged", '
                    '"missing_accessories": ["HDMI cable"], '
                    '"extension_requested": false}'
                )
            )

    class CountingClient:
        def __init__(self):
            self.models = CountingModels()

    client = CountingClient()
    note = "The fan is cracked. Missing HDMI cable."

                                            
    first_result = extract_loan_information(
        note,
        client=client,
        cache_dir=tmp_path,
    )

                                                   
    second_result = extract_loan_information(
        note,
        client=client,
        cache_dir=tmp_path,
    )

    assert first_result == second_result
    assert calls["count"] == 1

def test_extract_dataframe_processes_multiple_loans(tmp_path):
    import pandas as pd

    class BatchModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text=(
                    '{"item_condition": "good", '
                    '"missing_accessories": [], '
                    '"extension_requested": false}'
                )
            )

    class BatchClient:
        def __init__(self):
            self.models = BatchModels()

    loans = pd.DataFrame([
        {
            "LoanID": "L-001",
            "DeskNote": "Device works fine.",
        },
        {
            "LoanID": "L-002",
            "DeskNote": "Device tested and working.",
        },
    ])

    output_file = tmp_path / "extractions.csv"

    result = extract_dataframe(
        loans,
        client=BatchClient(),
        cache_dir=tmp_path / "cache",
        output_file=output_file,
    )

    assert len(result) == 2
    assert result["extraction_status"].tolist() == ["ok", "ok"]
    assert result["item_condition"].tolist() == ["good", "good"]
    assert output_file.exists()

def test_evaluate_dev_set_calculates_correctness(tmp_path):
    import pandas as pd

    class EvaluationModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text=(
                    '{"item_condition": "good", '
                    '"missing_accessories": [], '
                    '"extension_requested": false}'
                )
            )

    class EvaluationClient:
        def __init__(self):
            self.models = EvaluationModels()

    dev_set = pd.DataFrame([
        {
            "DevID": "DEV-01",
            "Text": "Device works fine.",
            "gold_item_condition": "good",
            "gold_missing_accessories": "[]",
            "gold_extension_requested": False,
        },
        {
            "DevID": "DEV-02",
            "Text": "Device has light scratches.",
            "gold_item_condition": "worn",
            "gold_missing_accessories": "[]",
            "gold_extension_requested": False,
        },
    ])

    output_file = tmp_path / "llm_dev_eval.csv"

    result = evaluate_dev_set(
        dev_set,
        client=EvaluationClient(),
        cache_dir=tmp_path / "cache",
        output_file=output_file,
    )

    assert len(result) == 6
    assert list(result.columns) == [
        "DevID",
        "Field",
        "Gold",
        "Predicted",
        "Correct",
    ]

    assert result["Correct"].tolist() == [
        True, True, True,
        False, True, True,
    ]

    assert output_file.exists()

def test_calculate_evaluation_metrics():
    import pandas as pd

    evaluation_df = pd.DataFrame([
        {"DevID": "DEV-01", "Field": "item_condition", "Correct": True},
        {"DevID": "DEV-01", "Field": "missing_accessories", "Correct": True},
        {"DevID": "DEV-01", "Field": "extension_requested", "Correct": False},
        {"DevID": "DEV-02", "Field": "item_condition", "Correct": False},
        {"DevID": "DEV-02", "Field": "missing_accessories", "Correct": True},
        {"DevID": "DEV-02", "Field": "extension_requested", "Correct": True},
        {"DevID": "DEV-03", "Field": "item_condition", "Correct": False},
        {"DevID": "DEV-03", "Field": "missing_accessories", "Correct": False},
        {"DevID": "DEV-03", "Field": "extension_requested", "Correct": False},
    ])

    metrics = calculate_evaluation_metrics(evaluation_df)

    assert metrics["evaluated_records"] == 3
    assert metrics["item_condition_accuracy"] == pytest.approx(1 / 3)
    assert metrics["missing_accessories_accuracy"] == pytest.approx(2 / 3)
    assert metrics["extension_requested_accuracy"] == pytest.approx(1 / 3)


def test_run_dev_evaluation(tmp_path, monkeypatch):
    import pandas as pd
    import src.extraction_enrichment as extraction_module

    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text=(
                    '{"item_condition": "good", '
                    '"missing_accessories": [], '
                    '"extension_requested": false}'
                )
            )

    class FakeClient:
        def __init__(self):
            self.models = FakeModels()

    dev_set = pd.DataFrame([
        {
            "DevID": "DEV-01",
            "Text": "Device works fine.",
            "gold_item_condition": "good",
            "gold_missing_accessories": "[]",
            "gold_extension_requested": False,
        }
    ])

    dev_file = tmp_path / "llm_dev_set.csv"
    output_file = tmp_path / "llm_dev_eval.csv"

    dev_set.to_csv(dev_file, index=False)

    monkeypatch.setattr(
        extraction_module,
        "DEV_SET_FILE",
        dev_file,
    )
    monkeypatch.setattr(
        extraction_module,
        "LLM_DEV_EVAL_FILE",
        output_file,
    )

    evaluation_df, metrics = run_dev_evaluation(
        client=FakeClient(),
        cache_dir=tmp_path / "cache",
    )

    assert len(evaluation_df) == 3
    assert list(evaluation_df.columns) == [
        "DevID",
        "Field",
        "Gold",
        "Predicted",
        "Correct",
    ]

    assert metrics["evaluated_records"] == 1
    assert metrics["item_condition_accuracy"] == 1.0
    assert metrics["missing_accessories_accuracy"] == 1.0
    assert metrics["extension_requested_accuracy"] == 1.0
    assert output_file.exists()

def test_evaluate_dev_set_parses_string_booleans(tmp_path):
    import pandas as pd

    dev_set = pd.DataFrame([
        {
            "DevID": "DEV-FALSE",
            "Text": "Device works fine.",
            "gold_item_condition": "good",
            "gold_missing_accessories": "[]",
            "gold_extension_requested": "false",
        },
        {
            "DevID": "DEV-TRUE",
            "Text": "Device works fine.",
            "gold_item_condition": "good",
            "gold_missing_accessories": "[]",
            "gold_extension_requested": "true",
        },
    ])

    class BooleanModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text=(
                    '{"item_condition": "good", '
                    '"missing_accessories": [], '
                    '"extension_requested": false}'
                )
            )

    class BooleanClient:
        def __init__(self):
            self.models = BooleanModels()

    result = evaluate_dev_set(
        dev_set,
        client=BooleanClient(),
        cache_dir=tmp_path / "cache",
        output_file=tmp_path / "evaluation.csv",
    )

    extension_result = result[
    result["Field"] == "extension_requested"
]

    assert extension_result["Correct"].tolist() == [True, False]