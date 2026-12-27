"""Command-line interface for forecast verification."""

import argparse
from pathlib import Path

from .release import public_workbook


def main():
    parser = argparse.ArgumentParser(description="Verify pre-drill volumetric factor forecasts.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, help="Use a local public workbook or equivalent CSV.")
    source.add_argument("--latest", action="store_true",
                        help="Download from NOD instead of using the included public data.")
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
        with public_workbook(args.input, latest=args.latest) as workbook:
            print(f"Using {workbook.name}", flush=True)
            out = run(workbook, models=args.models, sensitivity=args.sensitivity,
                      jobs=args.jobs, output=args.output, plots=not args.no_plots)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Results saved in {out.resolve()}")


if __name__ == "__main__":
    main()
