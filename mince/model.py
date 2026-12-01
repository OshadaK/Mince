"""The data model: allowed values, CSV columns and the SQLite schema."""

SERIES = ("Mince", "Parsnips")
HOSTS = ("Bob", "Andy")
STATUSES = ("unchecked", "names_only", "checked")
EPISODE_ACCESS = ("public", "patreon")
COLLECTION_ACCESS = ("public", "patreon", "unknown")

# CSV columns, in the order they are written. `build` rejects missing or extra columns.
EPISODE_COLUMNS = (
    "series", "label", "also_series", "also_label", "title", "release_date", "access",
    "bob_status", "andy_status", "bob_note", "andy_note", "synopsis",
)
NAME_COLUMNS = (
    "series", "label", "host", "order", "name", "description", "chosen", "regular",
    "twist_of",
)
COLLECTION_COLUMNS = (
    "title", "release_date", "access", "episode_series", "episode_label", "synopsis",
)
REGULAR_NAME_COLUMNS = ("host", "name")

# The only text allowed in yes/no columns (blank means no).
YES = "yes"


def _in(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


# Named CHECK constraints, so a failure message says which rule was broken.
SCHEMA = f"""
CREATE TABLE regular_names (
    host TEXT NOT NULL CONSTRAINT host_must_be_bob_or_andy CHECK ({_in("host", HOSTS)}),
    name TEXT NOT NULL CONSTRAINT name_must_not_be_empty CHECK (name <> ''),
    PRIMARY KEY (host, name)
) STRICT;

CREATE TABLE episodes (
    series TEXT NOT NULL
        CONSTRAINT series_must_be_mince_or_parsnips CHECK ({_in("series", SERIES)}),
    label TEXT NOT NULL CONSTRAINT label_must_not_be_empty CHECK (label <> ''),
    also_series TEXT
        CONSTRAINT also_series_must_be_mince_or_parsnips CHECK ({_in("also_series", SERIES)}),
    also_label TEXT CONSTRAINT also_label_must_not_be_empty CHECK (also_label <> ''),
    title TEXT NOT NULL CONSTRAINT title_must_not_be_empty CHECK (title <> ''),
    release_date TEXT NOT NULL
        CONSTRAINT release_date_must_be_a_real_yyyy_mm_dd_date
        CHECK (date(release_date) IS release_date),
    access TEXT NOT NULL
        CONSTRAINT access_must_be_public_or_patreon CHECK ({_in("access", EPISODE_ACCESS)}),
    bob_status TEXT NOT NULL
        CONSTRAINT bob_status_must_be_unchecked_names_only_or_checked
        CHECK ({_in("bob_status", STATUSES)}),
    andy_status TEXT NOT NULL
        CONSTRAINT andy_status_must_be_unchecked_names_only_or_checked
        CHECK ({_in("andy_status", STATUSES)}),
    bob_note TEXT,
    andy_note TEXT,
    synopsis TEXT NOT NULL,
    PRIMARY KEY (series, label),
    CONSTRAINT also_series_and_also_label_go_together
        CHECK ((also_series IS NULL) = (also_label IS NULL)),
    CONSTRAINT parsnips_episodes_must_be_patreon
        CHECK (series <> 'Parsnips' OR access = 'patreon')
) STRICT;

-- Every label an episode is known by (its own, plus e.g. Parsnips 13 for Mince 104),
-- so no label can belong to two episodes.
CREATE TABLE labels (
    series TEXT NOT NULL,
    label TEXT NOT NULL,
    episode_series TEXT NOT NULL,
    episode_label TEXT NOT NULL,
    PRIMARY KEY (series, label),
    FOREIGN KEY (episode_series, episode_label) REFERENCES episodes (series, label)
) STRICT;

CREATE TABLE names (
    series TEXT NOT NULL,
    label TEXT NOT NULL,
    host TEXT NOT NULL CONSTRAINT host_must_be_bob_or_andy CHECK ({_in("host", HOSTS)}),
    position INTEGER NOT NULL CONSTRAINT order_must_be_1_or_more CHECK (position >= 1),
    name TEXT NOT NULL CONSTRAINT name_must_not_be_empty CHECK (name <> ''),
    description TEXT,
    chosen INTEGER NOT NULL CHECK (chosen IN (0, 1)),
    regular TEXT,
    twist_of TEXT,
    PRIMARY KEY (series, label, host, position),
    FOREIGN KEY (series, label) REFERENCES episodes (series, label),
    FOREIGN KEY (host, regular) REFERENCES regular_names (host, name),
    FOREIGN KEY (host, twist_of) REFERENCES regular_names (host, name),
    CONSTRAINT regular_and_twist_of_must_not_both_be_set
        CHECK (regular IS NULL OR twist_of IS NULL)
) STRICT;

CREATE TABLE collections (
    title TEXT NOT NULL PRIMARY KEY
        CONSTRAINT title_must_not_be_empty CHECK (title <> ''),
    release_date TEXT NOT NULL
        CONSTRAINT release_date_must_be_a_real_yyyy_mm_dd_date
        CHECK (date(release_date) IS release_date),
    access TEXT NOT NULL
        CONSTRAINT access_must_be_public_patreon_or_unknown
        CHECK ({_in("access", COLLECTION_ACCESS)}),
    episode_series TEXT,
    episode_label TEXT,
    synopsis TEXT NOT NULL,
    CONSTRAINT episode_series_and_episode_label_go_together
        CHECK ((episode_series IS NULL) = (episode_label IS NULL)),
    FOREIGN KEY (episode_series, episode_label) REFERENCES episodes (series, label)
) STRICT;
"""
