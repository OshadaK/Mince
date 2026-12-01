"""Every file the program reads or writes, all worked out from one project folder.

Tests and the self-test build a `Paths` for a temporary folder, so nothing they do can
reach the real data. A test checks that every field stays inside the folder.
"""

from dataclasses import dataclass, fields
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Paths:
    root: Path
    data_dir: Path
    episodes_csv: Path
    names_csv: Path
    collections_csv: Path
    regular_names_csv: Path
    source_xlsx: Path
    import_report: Path
    build_dir: Path
    database: Path

    @classmethod
    def under(cls, root: Path) -> Paths:
        data = root / "data"
        build = root / "build"
        return cls(
            root=root,
            data_dir=data,
            episodes_csv=data / "episodes.csv",
            names_csv=data / "names.csv",
            collections_csv=data / "collections.csv",
            regular_names_csv=data / "regular_names.csv",
            source_xlsx=data / "source" / "Athletico Mince.xlsx",
            import_report=data / "source" / "import-report.txt",
            build_dir=build,
            database=build / "mince.sqlite",
        )

    def all_paths(self) -> list[Path]:
        """Every path field, found automatically so a new field can't be missed."""
        found: list[Path] = []
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, Path):
                found.append(value)
        return found

    def short(self, path: Path) -> str:
        """A path relative to the project folder, for messages (never a home path)."""
        try:
            return str(path.relative_to(self.root))
        except ValueError:
            return path.name


def project_paths() -> Paths:
    return Paths.under(PROJECT_ROOT)
