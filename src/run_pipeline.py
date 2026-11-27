"""One-command pipeline: generate -> clean/validate -> calculate/reconcile/forecast -> export.

Run from the repo root:  python src/run_pipeline.py
"""
import runpy
from pathlib import Path

HERE = Path(__file__).parent
for step in ["generate_data.py", "clean_validate.py", "calculate_credits.py", "build_dq_report.py"]:
    print(f"\n=== {step} ===")
    runpy.run_path(str(HERE / step), run_name="__main__")
