"""Command-line interface for forecast verification."""

import argparse
from pathlib import Path

from .release import public_workbook


def main():
    parser = argparse.ArgumentParser(description="Verify pre-drill volumetric factor forecasts.")
    parser.add_argument("--input", type=Path,
                        help="Local public workbook. By default, download it from NOD FactPages.")
    parser.add_argument("--models", action="store_true", help="Include Table 4 and Figure 9.")
    parser.add_argument("--sensitivity", action="store_true",
                        help="Also fit forecast + depth and forecast + temperature models.")
    parser.add_argument("--jobs", type=int, default=1, help="Parallel workers for model fits.")
    parser.add_argument("--output", type=Path, help="New or empty directory for this run.")
    parser.add_argument("--no-plots", action="store_true", help="Only write tables and metadata.")
    args = parser.parse_args()

    import matplotlib
    matplotlib.use("Agg")
    from .pipeline import run

    try:
        with public_workbook(args.input) as workbook:
            out = run(workbook, models=args.models, sensitivity=args.sensitivity,
                      jobs=args.jobs, output=args.output, plots=not args.no_plots)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Results saved in {out.resolve()}")


if __name__ == "__main__":
    main()
