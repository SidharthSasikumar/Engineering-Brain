from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import pandas as pd
from ragas import evaluate
from ragas.metrics import answer_faithfulness, answer_relevancy, context_precision

from core.logging import configure_logging, get_logger

configure_logging()
log = get_logger(__name__)


def load_fixture(path: Path) -> pd.DataFrame:
    df = pd.read_json(path / "qa.jsonl", lines=True)
    return df


def run_eval(fixture_dir: Path) -> None:
    df = load_fixture(fixture_dir)
    result = evaluate(
        df,
        metrics=[answer_faithfulness, context_precision, answer_relevancy],
    )
    metrics = result.to_dict()
    log.info("eval.ragas", metrics=metrics)
    thresholds = {
        "answer_faithfulness": 0.7,
        "context_precision": 0.6,
        "answer_relevancy": 0.7,
    }
    failures: List[str] = []
    for key, threshold in thresholds.items():
        if metrics.get(key, 0) < threshold:
            failures.append(f"{key}={metrics.get(key, 0):.2f} < {threshold}")
    if failures:
        raise SystemExit("Evaluation failed: " + ", ".join(failures))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RAGAS evaluation on fixture data")
    parser.add_argument("--fixture", type=Path, required=True)
    args = parser.parse_args()
    run_eval(args.fixture)


if __name__ == "__main__":
    main()
