"""Settings of the stages that take them. Plain data: no third-party imports."""

from dataclasses import dataclass

CSV_DELIMITER = ","
FLOAT_PRECISION = 8


@dataclass
class SourceConfig:
    """How `prepare` finds and checks the HTML of each email."""

    source: str = "csv"
    html_zip: str | None = None
    html_dir: str | None = None
    html_map: str | None = None
    source_mapping_min_similarity: float = 0.80
    source_mapping_ngram_min: int = 3
    source_mapping_ngram_max: int = 5
    wrapper_slack_chars: int = 150
    max_html_bytes: int = 10_000_000
    max_archive_bytes: int = 100_000_000


@dataclass
class AnnotationConfig:
    """How `annotate` obtains the contextual semantic labels."""

    method: str = "none"
    votes_file: str | None = None
    model: str | None = None
    timeout: float = 120.0
    retries: int = 2
    max_characters: int = 30000
