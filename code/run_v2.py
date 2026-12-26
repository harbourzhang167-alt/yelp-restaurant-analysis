"""Run V2 in dependency order from the private or showcase layout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STATS = ["01_profile","02_features","03_findings","03b_density","03c_model_density",
         "11_traffic","13_profit_scenarios","15_sensitivity","18_hazard",
         "19_hazard_model","21_hazard_curves"]
MAPS = ["05_maps","06_metros","07_state_maps","08_city_maps","08b_metro_maps","09_basemap_maps"]
CHARTS = ["04_charts","04b_density_charts","10_method_chain","12_traffic_charts",
          "14_profit_charts","16_sensitivity_charts","20_hazard_charts"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-maps",action="store_true",help="Run without the local map inputs.")
    parser.add_argument("--reports-only",action="store_true",help="Reuse computed tables and figures.")
    args = parser.parse_args()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               YELP_FETCH_MAPS="0", METRO_TOP_N="12", SCALES="cluster,district,block")
    env.pop("PYTHONOPTIMIZE",None)
    jobs = ["test_v2"]
    if not args.reports_only:
        if not (HERE.parent/"data/bigquery/_manifest.json").is_file():
            parser.error("Provide the original private CSV export and its manifest first.")
        if not args.skip_maps and not (HERE.parent/"analysis/data/us-states.geojson").is_file():
            parser.error("Supply the map inputs under analysis/data or use --skip-maps.")
        jobs.extend(STATS + ([] if args.skip_maps else MAPS) + CHARTS)
    jobs += ["17_build_report","validate_v2"]
    for name in jobs:
        extra = ["--skip-maps"] if name=="validate_v2" and args.skip_maps else []
        print(f"\nV2  /  {name}", flush=True)
        subprocess.run([sys.executable, "-u",str(HERE/(name+".py")),*extra],check=True,env=env,cwd=HERE.parent)


if __name__=="__main__":
    main()
