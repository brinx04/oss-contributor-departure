"""Time the original scripts exactly as tagged. Run on an otherwise idle machine."""

import argparse
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

STEPS = {
    "Generate data": "data/raw/github_activity.py",
    "Build features": "src/feature_engineering.py",
    "Label": "src/labeling.py",
    "Train and score": "src/train_model.py",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3)
    runs = parser.parse_args().runs
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "v1"
        clone = ["git", "-c", "advice.detachedHead=false", "clone", "-q", "-b", "v1-rule-labels"]
        subprocess.run([*clone, ".", str(repo)], check=True)
        print(f"{platform.processor()}, Python {platform.python_version()}, {runs} runs")
        for name, script in STEPS.items():
            seconds = []
            for _ in range(runs):
                start = time.perf_counter()
                command = [sys.executable, "-W", "ignore", script]
                subprocess.run(command, cwd=repo, check=True, stdout=subprocess.DEVNULL)
                seconds.append(time.perf_counter() - start)
            rounded = [round(s, 2) for s in seconds]
            print(f"{name}: median {statistics.median(seconds):.2f} s, all {rounded}")


if __name__ == "__main__":
    main()
