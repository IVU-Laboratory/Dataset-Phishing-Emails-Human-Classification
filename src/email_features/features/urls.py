"""Offline URL syntax and displayed-link comparison; no remote website requests."""

from collections import Counter
import math
import re
from urllib.parse import parse_qsl, unquote

from email_features.core import (
    comparable_display,
    domain_parts,
    links_in_html,
    markup,
    normalized_url_key,
    suffix_rules,
)
from email_features.feature_spec import FAMILIES

FIELDS = FAMILIES["URL syntax and destination cues"]
SENSITIVE = ["secure", "account", "webscr", "login", "ebayisapi", "signin", "banking", "confirm"]


def entropy(text):
    n = len(text)
    return -sum((v / n) * math.log2(v / n) for v in Counter(text).values()) if n else 0.0


def tld_mentions(text):
    exact, _, _ = suffix_rules()
    tlds = {x for x in exact if "." not in x}
    return [
        m.group(1).lower()
        for m in re.finditer(r"\.([a-z]{2,63})(?![a-z])", text, re.IGNORECASE)
        if m.group(1).lower() in tlds
    ]


def embedded_domains(text):
    result = []
    for m in re.finditer(r"(?i)(?:[a-z0-9-]+\.)+[a-z]{2,63}", unquote(text)):
        d = domain_parts(m.group())
        if d["known"] and d["registered"]:
            result.append(m.group())
    return result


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


def describe_url(link):
    raw = link["raw"]
    p = link["parsed"]
    h = link["host"]
    sub = link["subdomain"]
    scheme = link["scheme"]
    digits = sum(c.isdigit() for c in raw)
    letters = sum(c.isalpha() for c in raw)
    punctuation = "".join(c for c in raw if not c.isalnum())
    words = re.findall(r"[^\W\d_]+", h)
    numbers = re.findall(r"\d+", h)
    return {
        "url_length": len(raw),
        "url_hostname_length": len(h),
        "url_domain_length": len(link["registered"]) if link["registered"] else None,
        "url_path_length": len(p.path),
        "url_domain_token_mean_chars": sum(map(len, h.split("."))) / len(h.split(".")),
        "url_subdomain_count": len(sub.split(".")) if sub else 0,
        "url_digit_count": digits,
        "url_digit_letter_ratio": digits / letters if letters else None,
        "url_dash_count": raw.count("-"),
        "url_underscore_count": raw.count("_"),
        "url_at_count": raw.count("@"),
        "url_special_count": len(punctuation),
        "url_sensitive_word_count": sum(raw.casefold().count(t) for t in SENSITIVE),
        "url_query_component_count": len(parse_qsl(p.query, keep_blank_values=True)),
        "url_entropy": entropy(raw),
        "url_special_entropy": entropy(punctuation),
        "url_longest_hostname_word": max(map(len, words), default=0),
        "url_longest_hostname_number": max(map(len, numbers), default=0),
        "url_is_http": int(scheme == "http") if scheme else None,
        "url_is_https": int(scheme == "https") if scheme else None,
        "url_is_ip": int(link["ip"]),
        "url_has_domain_dash": int("-" in link["registered"]) if link["registered"] else None,
        "url_action_word_present": int(
            any(t in raw.casefold() for t in ("click", "here", "login", "update"))
        ),
        "url_nested_link_present": int(bool(embedded_domains(p.path + "?" + p.query))),
        "url_mispositioned_tld": int(
            bool(tld_mentions(sub + ".") or tld_mentions(unquote(p.path)))
        ),
        "url_scheme_unknown": int(scheme is None),
    }


def compute(rows, cfg):
    out = []
    for row in rows:
        urls = links_in_html(markup(row))
        measurements = [describe_url(url) for url in urls]
        result = {}
        for key in METRICS:
            found = [m[key] for m in measurements if m[key] is not None]
            if key == "url_length":
                result["url_length_max"] = max(found) if found else None
                result["url_length_mean"] = sum(found) / len(found) if found else None
            else:
                result[key + "_max"] = max(found) if found else None
        for key in INDICATORS:
            raw = [m[key] for m in measurements]
            known = [x for x in raw if x is not None]
            result[key + "_any"] = (
                1 if any(known) else (0 if raw and len(known) == len(raw) else None)
            )
        compare = 0
        different = 0
        for url in urls:
            visible = comparable_display(url)
            if visible is None:
                continue
            compare += 1
            different += normalized_url_key(
                url, visible["implicit_scheme"] or url["implicit_scheme"]
            ) != normalized_url_key(visible, visible["implicit_scheme"] or url["implicit_scheme"])
        result["url_display_comparable_count"] = compare
        result["url_display_full_mismatch_count"] = different
        result["url_unique_count"] = len({url["raw"] for url in urls})
        if set(result) != set(FIELDS):
            raise AssertionError("URL feature schema mismatch: " + repr(set(FIELDS) ^ set(result)))
        out.append(result)
    return out


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.urls")
