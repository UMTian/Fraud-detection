import argparse
import os
import sys

from fraud_detector import FraudDetector
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fraud detection - local inference CLI")
    parser.add_argument("--input", "-i", type=str, required=True, help="Path to input CSV with transactions")
    parser.add_argument("--output", "-o", type=str, default=None, help="Path to write predictions CSV")
    parser.add_argument("--threshold", "-t", type=float, default=0.5, help="Fraud threshold for classification")
    parser.add_argument("--model-dir", "-m", type=str, default=None, help="Directory containing model and scaler artifacts")
    parser.add_argument("--ids", nargs="*", default=None, help="Optional list of ID columns to include in output (space-separated)")
    parser.add_argument("--save-training-columns", action="store_true", help="Derive and save training column manifest from --input CSV")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not os.path.isfile(args.input):
        print(f"Input file not found: {args.input}")
        return 1

    try:
        detector = FraudDetector(model_dir=args.model_dir)

        # Optional: Save current feature columns manifest based on input CSV
        if args.save_training_columns:
            df = pd.read_csv(args.input)
            X, cols = detector._preprocess(df, align_to_expected=False)  # derive columns from current data
            manifest_path = os.path.join(detector.model_dir, "training_columns.json")
            os.makedirs(detector.model_dir, exist_ok=True)
            import json
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump({"columns": cols}, f, indent=2)
            print(f"Saved training column manifest: {manifest_path}")
            # Reload detector so the new manifest is used immediately
            detector = FraudDetector(model_dir=args.model_dir)
        out_path = detector.predict_csv(
            args.input,
            output_csv=args.output,
            threshold=args.threshold,
            id_columns=args.ids,
        )
        print(f"Predictions written to: {out_path}")
        return 0
    except Exception as exc:
        print(f"Error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())


