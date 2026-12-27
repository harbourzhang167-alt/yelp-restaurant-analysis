"""V4 pipeline. The V3 data directory is read-only throughout."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--validate-only",action="store_true")
    mode.add_argument("--reports-only",action="store_true")
    mode.add_argument("--use-cache",action="store_true")
    args=parser.parse_args()
    stages=["test_v4"]
    if not (args.validate_only or args.reports_only):
        if not args.use_cache:
            stages.append("activity")
        stages.extend(["landmarks","budget","allocation","timing","stress","follow_up",
                       "states","persistence","assessment_v4"])
    if not args.validate_only:
        stages.extend(["visuals","v4_reports"])
    for stage in stages+["check_forecasts","validate_v4"]:
        print("Running",stage,flush=True)
        subprocess.run([sys.executable,"-B","-u",str(Path(__file__).with_name(stage+".py"))],check=True)


if __name__=="__main__":
    main()
