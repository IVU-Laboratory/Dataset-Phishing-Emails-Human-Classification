"""Settings of the stages that take them. Plain data: no third-party imports."""

from dataclasses import dataclass, field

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
class LLMConfig:
    """Which language model answers, and how. Shared by every stage that calls one.

    A None option is not sent, so the provider default applies.
    """

    provider: str = "openai"
    model: str | None = None
    reasoning_effort: str | None = None
    store: bool = False
    timeout: float = 120.0
    retries: int = 2


@dataclass
class AnnotationConfig:
    """How `annotate` obtains the contextual semantic labels."""

    method: str = "none"
    votes_file: str | None = None
    votes_output: str | None = None
    max_characters: int = 120000
    llm: LLMConfig = field(default_factory=LLMConfig)


@dataclass
class CodedConfig:
    """How `code_annotate` obtains the 31 coded judgment fields."""

    method: str = "source"
    votes_file: str | None = None
    votes_output: str | None = None
    max_characters: int = 120000
    llm: LLMConfig = field(default_factory=LLMConfig)
