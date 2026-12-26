# Reproduce V2

The code runs from `code/` in the showcase or `analysis/` in the working repository. Commands below use the showcase layout.
Use Python 3.12 with NumPy 2.3.5, pandas 3.0.1, Pillow 13.0.0 and python-docx 1.2.0 for the tested environment.
For bilingual charts install Microsoft YaHei or a compatible CJK font. The reference run used Windows.

## Without the private data

```bash
python -m pip install -r requirements.txt
python code/test_v2.py
python scripts/check_links.py
python scripts/check_no_secrets.py
```

## With the authorized export

Put the 14 course CSVs and `_manifest.json` under `data/bigquery/` at the repository root. See the [input audit](../01_profile.md) and [data notes](../DATA.md).
For maps, supply the original state polygons at `analysis/data/us-states.geojson` and the corresponding cached OpenStreetMap tiles under `analysis/data/tiles/`. Cached street vectors are optional. The standard pipeline runs offline.

```bash
python code/run_v2.py --skip-maps
python code/run_v2.py
python code/run_v2.py --reports-only
python code/validate_v2.py
```

The first command runs the statistical pipeline, core charts, both Word reports and all eight Markdown chapters without map inputs. The second is a complete alternative with maps. The third rebuilds the reports from existing outputs. The last checks a full build against the reference export. Use `--skip-maps` for validation or report rebuilding without maps.

Results go to `analysis/out_v2/`. Intermediate per-store files stay under `private/`. V1 under `analysis/out/` is only used for an optional spatial comparison.
Keep the original CSV encodings, column names and export manifest. A different export needs a fresh review of the reference counts, date window, charts and narrative before release.

| Stage | Calculation |
|---|---|
| 01, 02 | Parse the manifest and all CSVs, validate joins and rebuild store features |
| 03, 03b, 03c | Separate missing responses, count spherical neighbors and hold out whole cities |
| 11 | Fit standardized log monthly check-in intensity and bootstrap by store |
| 13, 15 | Reuse check-in bands, solve for equal returns with unequal spans and test 3,168 cases |
| 18, 19 | Construct first observed four-quarter review gaps and fit a store-clustered logistic model |
| 21 | Roll forward by outcome year and hold out stores to test full-year review gaps |
| 05–09 | Render maps from local inputs. Street download helpers 08c–08f are outside the standard run |
| 04, 04b, 10, 12, 14, 16, 20 | Regenerate charts from the same aggregate tables as the text |
| 17 | Produce editable Word files and Markdown using the shared report definitions |

Legacy figure filenames remain stable for links. Figure 30 now shows odds ratios, figure 31 shows annual holdout AUC and figure 32 compares predicted and observed rates.
