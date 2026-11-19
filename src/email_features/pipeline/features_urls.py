"""Offline URL syntax and displayed-link comparison; no remote website requests."""

import argparse
from collections import Counter
import math
import re
from urllib.parse import parse_qsl, unquote

from tqdm import tqdm

from email_features.catalog import FAMILIES, write_family
from email_features.files import read_json
from email_features.links import (
    comparable_display,
    domain_parts,
    is_top_level_domain,
    links_in_html,
    normalized_url_key,
)

FAMILY = "URL syntax and destination cues"
FIELDS = FAMILIES[FAMILY]
SENSITIVE = ["secure", "account", "webscr", "login", "ebayisapi", "signin", "banking", "confirm"]
TLD_MENTION_RE = re.compile(r"\.([a-z]{2,63})(?![a-z])", re.IGNORECASE)
DOMAIN_RE = re.compile(r"(?i)(?:[a-z0-9-]+\.)+[a-z]{2,63}")

# Numeric measures: reported as the maximum over the links of an email
METRICS = [
    "url_length",
    "url_hostname_length",
    "url_domain_length",
    "url_path_length",
    "url_domain_token_mean_chars",
    "url_subdomain_count",
    "url_digit_count",
    "url_digit_letter_ratio",
    "url_dash_count",
    "url_underscore_count",
    "url_at_count",
    "url_special_count",
    "url_sensitive_word_count",
    "url_query_component_count",
    "url_entropy",
    "url_special_entropy",
    "url_longest_hostname_word",
    "url_longest_hostname_number",
]
# 0/1 indicators: reported as "any link has it"
INDICATORS = [
    "url_is_http",
    "url_is_https",
    "url_is_ip",
    "url_has_domain_dash",
    "url_action_word_present",
    "url_nested_link_present",
    "url_mispositioned_tld",
    "url_scheme_unknown",
]


def entropy(text):
    n = len(text)
    return (
        -sum((count / n) * math.log2(count / n) for count in Counter(text).values()) if n else 0.0
    )


def tld_mentions(text):
    """Top-level domains written as '.xyz' somewhere in the text."""
    mentions = (match.group(1).lower() for match in TLD_MENTION_RE.finditer(text))
    return [mention for mention in mentions if is_top_level_domain(mention)]


def embedded_domains(text):
    """Domain names written inside a path or query."""
    result = []
    for match in DOMAIN_RE.finditer(unquote(text)):
        parts = domain_parts(match.group())
        if parts["known"] and parts["registered"]:
            result.append(match.group())
    return result


def describe_url(link):
    """All numeric measures and indicators of one link."""
    raw = link["raw"]
    parsed = link["parsed"]
    host = link["host"]
    subdomain = link["subdomain"]
    scheme = link["scheme"]
    digits = sum(char.isdigit() for char in raw)
    letters = sum(char.isalpha() for char in raw)
    punctuation = "".join(char for char in raw if not char.isalnum())
    host_words = re.findall(r"[^\W\d_]+", host)
    host_numbers = re.findall(r"\d+", host)
    return {
        "url_length": len(raw),
        "url_hostname_length": len(host),
        "url_domain_length": len(link["registered"]) if link["registered"] else None,
        "url_path_length": len(parsed.path),
        "url_domain_token_mean_chars": sum(map(len, host.split("."))) / len(host.split(".")),
        "url_subdomain_count": len(subdomain.split(".")) if subdomain else 0,
        "url_digit_count": digits,
        "url_digit_letter_ratio": digits / letters if letters else None,
        "url_dash_count": raw.count("-"),
        "url_underscore_count": raw.count("_"),
        "url_at_count": raw.count("@"),
        "url_special_count": len(punctuation),
        "url_sensitive_word_count": sum(raw.casefold().count(word) for word in SENSITIVE),
        "url_query_component_count": len(parse_qsl(parsed.query, keep_blank_values=True)),
        "url_entropy": entropy(raw),
        "url_special_entropy": entropy(punctuation),
        "url_longest_hostname_word": max(map(len, host_words), default=0),
        "url_longest_hostname_number": max(map(len, host_numbers), default=0),
        "url_is_http": int(scheme == "http") if scheme else None,
        "url_is_https": int(scheme == "https") if scheme else None,
        "url_is_ip": int(link["ip"]),
        "url_has_domain_dash": int("-" in host),
        "url_action_word_present": int(
            any(word in raw.casefold() for word in ("click", "here", "login", "update"))
        ),
        "url_nested_link_present": int(bool(embedded_domains(parsed.query))),
        "url_mispositioned_tld": int(
            bool(tld_mentions(subdomain + ".") or tld_mentions(unquote(parsed.path)))
        ),
        "url_scheme_unknown": int(scheme is None),
    }


def display_mismatches(links):
    """(links whose displayed text is itself a URL, how many of those point elsewhere)."""
    comparable = 0
    different = 0
    for link in links:
        displayed = comparable_display(link)
        if displayed is None:
            continue
        comparable += 1
        ignore_scheme = displayed["implicit_scheme"] or link["implicit_scheme"]
        different += normalized_url_key(link, ignore_scheme) != normalized_url_key(
            displayed, ignore_scheme
        )
    return comparable, different


def compute(rows):
    results = []
    for row in tqdm(rows, desc="urls", unit="email"):
        links = links_in_html(row["html"])
        measurements = [describe_url(link) for link in links]
        result = {}
        for key in METRICS:
            found = [m[key] for m in measurements if m[key] is not None]
            if key == "url_length":
                result["url_length_max"] = max(found) if found else None
                result["url_length_mean"] = sum(found) / len(found) if found else None
            else:
                result[key + "_max"] = max(found) if found else None
        for key in INDICATORS:
            values = [m[key] for m in measurements]
            known = [value for value in values if value is not None]
            result[key + "_any"] = (
                1 if any(known) else (0 if values and len(known) == len(values) else None)
            )
        result["url_display_comparable_count"], result["url_display_full_mismatch_count"] = (
            display_mismatches(links)
        )
        result["url_unique_count"] = len({normalized_url_key(link) for link in links})
        if set(result) != set(FIELDS):
            raise AssertionError("URL feature schema mismatch: " + repr(set(FIELDS) ^ set(result)))
        results.append(result)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
