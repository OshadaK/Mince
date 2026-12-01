"""Reading and writing the CSV master files."""

import csv
from dataclasses import dataclass
from pathlib import Path

type Row = dict[str, str]


@dataclass(frozen=True)
class CsvRow:
    line: int  # line number in the file, for error messages
    values: Row


def write_csv(path: Path, columns: tuple[str, ...], rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in columns})


def read_csv(path: Path, columns: tuple[str, ...], shown_as: str,
             errors: list[str]) -> list[CsvRow]:
    """Read a CSV, checking the header and that every row has exactly the right cells.

    Problems are added to `errors` (prefixed with `shown_as`, the file's name for
    messages); rows with the wrong number of cells are left out.
    """
    if not path.exists():
        errors.append(f"{shown_as}: file is missing")
        return []
    rows: list[CsvRow] = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            errors.append(f"{shown_as}: file is empty (it needs a header line)")
            return []
        missing = [c for c in columns if c not in header]
        extra = [c for c in header if c not in columns]
        if missing or extra or len(header) != len(set(header)):
            parts: list[str] = []
            if missing:
                parts.append("missing column(s): " + ", ".join(missing))
            if extra:
                parts.append("unknown column(s): " + ", ".join(repr(c) for c in extra))
            if len(header) != len(set(header)):
                parts.append("a column appears twice")
            errors.append(f"{shown_as} line 1: " + "; ".join(parts))
            return []
        for cells in reader:
            line = reader.line_num
            if not any(c.strip() for c in cells):
                continue  # ignore blank lines (e.g. left at the end by a spreadsheet)
            if len(cells) != len(header):
                errors.append(f"{shown_as} line {line}: has {len(cells)} cells, "
                              f"the header has {len(header)}")
                continue
            rows.append(CsvRow(line, dict(zip(header, cells))))
    return rows
