"""`--selftest`: an offline check of import and build, in a temporary folder only."""

import csv
import tempfile
from pathlib import Path

from .build import DataError, build
from .importer import run_import
from .paths import Paths
from .sample import make_sample_workbook


def selftest() -> bool:
    ok = True

    def check(passed: bool, what: str) -> None:
        nonlocal ok
        print(("ok    " if passed else "FAIL  ") + what)
        ok = ok and passed

    with tempfile.TemporaryDirectory(prefix="mince-selftest-") as folder:
        root = Path(folder)
        paths = Paths.under(root)
        check(all(p.is_relative_to(root) for p in paths.all_paths()),
              "every path stays inside the temporary folder")

        make_sample_workbook(paths.source_xlsx)
        result = run_import(paths)
        check(len(result.episodes) == 10, "import: 8 sheet rows + Mince 36 and 98")
        check(len(result.report.mismatches) == 1, "import: Mince 27 listed as a mismatch")
        check(len(result.report.chosen_conflicts) == 1,
              "import: Mince 40's chosen description listed")

        summary = build(paths)
        check(summary.episodes == 10 and summary.collections == 3
              and summary.regular_names == 3, "build: imported data loads")

        with paths.names_csv.open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        rows[1][rows[0].index("label")] = "999"
        with paths.names_csv.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        try:
            build(paths)
            check(False, "build: rejects a name for an episode that doesn't exist")
        except DataError as e:
            check(any("no such episode" in p for p in e.problems),
                  "build: rejects a name for an episode that doesn't exist")
    return ok
