"""Command line: `uv run python -m mince import|build`, or `--selftest`."""

import argparse
import sys

from .build import DataError, build
from .importer import ImportProblem, run_import
from .paths import project_paths
from .selftest import selftest

DESCRIPTION = """\
Athletico Mince fan site: data tools.

commands:
  import      one-off: read data/source/Athletico Mince.xlsx and write the CSV master
              files in data/ (refuses if they already exist), plus a list of rows that
              need a decision in data/source/import-report.txt
  build       check the CSV files in data/ and load them into build/mince.sqlite;
              lists every problem and keeps the old database if anything is wrong
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m mince", description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("import", "build"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--selftest", action="store_true",
                        help="run an offline self-test in a temporary folder")
    args = parser.parse_args(argv)

    if args.selftest:
        return 0 if selftest() else 1
    paths = project_paths()
    if args.command == "import":
        try:
            result = run_import(paths)
        except ImportProblem as e:
            print(f"import failed: {e}", file=sys.stderr)
            return 1
        print(f"Wrote {len(result.episodes)} episodes, {len(result.names)} names and "
              f"{len(result.collections)} collections to {paths.short(paths.data_dir)}/.")
        print(result.report.text())
        print(f"(This report is also saved in {paths.short(paths.import_report)}.)")
        return 0
    if args.command == "build":
        try:
            summary = build(paths)
        except DataError as e:
            print(f"build failed: {len(e.problems)} problem(s) in the data:", file=sys.stderr)
            for problem in e.problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print(f"Built {paths.short(paths.database)}: {summary.episodes} episodes, "
              f"{summary.names} names, {summary.collections} collections, "
              f"{summary.regular_names} regular names.")
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
