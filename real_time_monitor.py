import argparse
import os
import time
from typing import Optional

import pandas as pd

from fraud_detector import FraudDetector


def tail_csv(path: str, last_rows: int = 0) -> int:
    try:
        df = pd.read_csv(path)
        return len(df)
    except Exception:
        return last_rows


def monitor_file(input_csv: str, poll_secs: float, batch_size: int, threshold: float, model_dir: Optional[str]) -> None:
    detector = FraudDetector(model_dir=model_dir)
    seen_rows = 0
    print(f"Monitoring {input_csv} ... (poll every {poll_secs}s)")
    while True:
        try:
            df = pd.read_csv(input_csv)
        except Exception:
            time.sleep(poll_secs)
            continue

        total = len(df)
        if total > seen_rows:
            new_df = df.iloc[seen_rows:total]
            if not new_df.empty:
                result = detector.predict_df(new_df, threshold=threshold)
                # Print summary of the batch
                fraud_rate = (result["Predicted_Class"] == 1).mean()
                print(f"Processed rows {seen_rows}..{total-1} | Fraud rate: {fraud_rate:.2%}")
            seen_rows = total

        time.sleep(poll_secs)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Real-time CSV monitor for fraud scoring")
    p.add_argument("--input", "-i", required=True, help="CSV file to watch for new rows")
    p.add_argument("--poll", "-p", type=float, default=2.0, help="Polling interval seconds")
    p.add_argument("--batch", "-b", type=int, default=500, help="Max rows per scoring batch")
    p.add_argument("--threshold", "-t", type=float, default=0.5, help="Fraud threshold")
    p.add_argument("--model-dir", "-m", type=str, default=None, help="Model directory")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if not os.path.isfile(args.input):
        print(f"Input file does not exist: {args.input}")
        return 1
    try:
        monitor_file(args.input, args.poll, args.batch, args.threshold, args.model_dir)
    except KeyboardInterrupt:
        print("Stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


