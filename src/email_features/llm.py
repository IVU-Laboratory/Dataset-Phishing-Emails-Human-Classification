"""Language-model access: the only module that knows about providers, API keys and request options.

The API key is read from the environment. A `.env` file in the project root is loaded first, but a
variable that is already set in the shell wins. Copy `.env.example` to `.env` to create one.
`openai`, `pydantic` and `python-dotenv` are an optional extra, so they are imported inside the
functions that need them.
"""

from dataclasses import dataclass
import os

from email_features.files import PROJECT_ROOT

PROVIDERS = ("openai",)
KEY_VARIABLE = {"openai": "OPENAI_API_KEY"}


@dataclass
class LLMConfig:
    """Which language model answers, and how. A None option is not sent, so the provider default applies."""

    provider: str
    model: str | None
    reasoning_effort: str | None
    store: bool
    timeout: float
    retries: int


def load_environment():
    """Load PROJECT_ROOT/.env, without overriding variables that are already set."""
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env", override=False)


def make_client(llm):
    """The provider's client, after checking that the API key is available."""
    if llm.provider == "openai":
        load_environment()
        if not os.getenv(KEY_VARIABLE["openai"]):
            raise RuntimeError(
                f"{KEY_VARIABLE['openai']} is required for method llm with provider openai: "
                "set it in the shell or in the .env file (see .env.example)"
            )
        from openai import OpenAI

        return OpenAI(timeout=llm.timeout, max_retries=llm.retries)
    raise ValueError(f"Unsupported provider {llm.provider!r}; implemented: {', '.join(PROVIDERS)}")


def structured_reply(client, llm, messages, schema):
    """One request whose reply is parsed into `schema`."""
    if llm.provider == "openai":
        options = {"store": llm.store}
        if llm.reasoning_effort:
            options["reasoning"] = {"effort": llm.reasoning_effort}
        return client.responses.parse(
            model=llm.model, input=messages, text_format=schema, **options
        )
    raise ValueError(f"Unsupported provider {llm.provider!r}; implemented: {', '.join(PROVIDERS)}")


def describe(llm):
    """Provider, model and the parameters that are sent, as recorded in the vote files."""
    return {
        "provider": llm.provider,
        "model": llm.model,
        "parameters": {
            "store": llm.store,
            "timeout": llm.timeout,
            "retries": llm.retries,
            **({"reasoning_effort": llm.reasoning_effort} if llm.reasoning_effort else {}),
        },
    }


def boolean(text):
    if text.lower() in ("true", "false"):
        return text.lower() == "true"
    raise ValueError(text)


def add_arguments(parser):
    """The command-line options of the `llm` section of params.yaml."""
    group = parser.add_argument_group("language model (the `llm` section of params.yaml)")
    group.add_argument("--provider", choices=PROVIDERS, required=True)
    group.add_argument(
        "--model",
        required=True,
        help="Model identifier or dated snapshot; empty unless --method llm",
    )
    group.add_argument(
        "--reasoning-effort", required=True, help="Reasoning models only; empty = not sent"
    )
    group.add_argument("--store", type=boolean, required=True, help="true or false")
    group.add_argument("--timeout", type=float, required=True)
    group.add_argument("--retries", type=int, required=True)


def config_from(args, parser):
    """The LLMConfig of the parsed command line; invalid values end the program with a usage error."""
    llm = LLMConfig(
        provider=args.provider,
        model=args.model or None,
        reasoning_effort=args.reasoning_effort or None,
        store=args.store,
        timeout=args.timeout,
        retries=args.retries,
    )
    if llm.retries < 0 or llm.timeout <= 0:
        parser.error("Invalid API parameters: retries must be >= 0 and timeout > 0")
    return llm
