"""Run the V3 stages under the same interpreter, with V2 outputs kept read-only."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reports-only", action="store_true",
                      help="Rebuild charts and reports from a completed local analysis, then validate.")
    mode.add_argument("--validate-only", action="store_true",
                      help="Run tests and verify existing local outputs without regenerating them.")
    options = parser.parse_args()
    stages = ["test_v3"]
    if not (options.reports_only or options.validate_only):
        stages.extend(["panel", "backtest", "assessment"])
    if not options.validate_only:
        stages.extend(["charts", "reports"])
    for name in stages + ["validate"]:
        print("Running", name, flush=True)
        script = Path(__file__).resolve().with_name(name + ".py")
        subprocess.run([sys.executable, "-B", "-u", str(script)], check=True)


if __name__ == "__main__":
    main()
