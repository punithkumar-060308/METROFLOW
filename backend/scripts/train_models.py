"""CLI script to train and evaluate METROFLOW demand prediction models."""

import argparse
import logging
from pathlib import Path

from app.database import SessionLocal
from ml.preprocessing import load_ridership_history
from ml.train import train_and_select_model

logger = logging.getLogger("metroflow.train_models")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Train demand forecasting models.")
    parser.add_argument("--saved-dir", type=Path, default=Path("ml/saved_models"))
    args = parser.parse_args()

    with SessionLocal() as db:
        raw_df = load_ridership_history(db=db)

    metadata = train_and_select_model(raw_df, args.saved_dir)
    logger.info(
        "Best model: %s | Metrics: %s",
        metadata["best_model_name"],
        metadata["best_metrics"],
    )


if __name__ == "__main__":
    main()
