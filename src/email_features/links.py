"""Host names, registered domains and the links of an HTML email. Offline; nothing is fetched.

Registered domains come from the Public Suffix List of the `publicsuffixlist` package.
"""

from email.utils import parseaddr
import html
import ipaddress
import re
from urllib.parse import urlsplit

from publicsuffixlist import PublicSuffixList

from email_features.html_text import body_dom, clean_text
from email_features.text import URL_RE, flat_text

PSL = PublicSuffixList()


def is_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def idna_host(host):
    """Lower-case ASCII (IDNA) form of a host name, or '' when it cannot be encoded."""
    host = (host or "").strip().rstrip(".").lower()
    if is_ip(host):
        return host.strip("[]")
    try:
        return host.encode("idna").decode("ascii")
    except UnicodeError:
        return ""


def is_top_level_domain(label):
    """Whether the label is a top-level domain of the Public Suffix List."""
    return PSL.publicsuffix(label, accept_unknown=False) == label


def domain_parts(host):
    """Split a host into registered domain, public suffix and subdomain."""
    host = idna_host(host)
    if not host or is_ip(host):
        return {
            "host": host,
            "registered": host,
            "suffix": "",
            "subdomain": "",
            "known": False,
            "ip": is_ip(host) if host else False,
        }
    registered = PSL.privatesuffix(host) or ""
    return {
        "host": host,
        "registered": registered,
        "suffix": PSL.publicsuffix(host),
        "subdomain": host.removesuffix(registered).removesuffix(".") if registered else "",
        "known": PSL.publicsuffix(host, accept_unknown=False) is not None,
        "ip": False,
    }


def sender_host(value):
    """Host part of a From address, or '' when there is none."""
    address = parseaddr((value or "").strip().removeprefix("mailto:"))[1]
    return idna_host(address.rsplit("@", 1)[1]) if "@" in address else ""


BARE_DOMAIN_RE = re.compile(r"(?i)^(?:[a-z0-9-]+\.)+[a-z]{2,63}(?:[/:?#]|$)")
BRACKETS = [("(", ")"), ("[", "]"), ("{", "}")]


def parse_web_url(raw, allow_bare=False):
    """URL components without changing href punctuation or inventing a known scheme."""
    raw = html.unescape(str(raw or "")).strip()
    if not raw:
        return None
    candidate = raw
    implicit = False
    if raw.startswith("//"):
        candidate = "https:" + raw
        implicit = True
    elif raw.lower().startswith("www.") or (allow_bare and BARE_DOMAIN_RE.match(raw)):
        candidate = "https://" + raw
        implicit = True
    if not re.match(r"^https?://", candidate, re.IGNORECASE):
        return None
    if any(char.isspace() or ord(char) < 32 for char in candidate):
        return None
    try:
        parsed = urlsplit(candidate)
        host = idna_host(parsed.hostname or "")
        port = parsed.port
    except (ValueError, UnicodeError):
        return None
    if not host or (not is_ip(host) and not re.fullmatch(r"[a-z0-9.-]+", host)):
        return None
    if not is_ip(host) and any(
        not label or label.startswith("-") or label.endswith("-") for label in host.split(".")
    ):
        return None
    return {
        "raw": raw,
        "parsed": parsed,
        "host": host,
        "port": port,
        "scheme": None if implicit else parsed.scheme.lower(),
        "implicit_scheme": implicit,
        **domain_parts(host),
    }


def trim_text_url(raw):
    """Drop trailing punctuation and unbalanced closing brackets from a URL found in running text."""
    url = raw.rstrip(".,;:!?")
    for opening, closing in BRACKETS:
        while url.endswith(closing) and url.count(closing) > url.count(opening):
            url = url[:-1]
    return url


def links_in_html(markup_text):
    """Anchor links (with their visible text) followed by URLs written in the text."""
    soup = body_dom(markup_text, visible_only=True)
    root = soup.body or soup
    links = []
    anchors = list(root.find_all("a", href=True))
    for anchor in anchors:
        url = parse_web_url(anchor.get("href"))
        if url:
            links.append({**url, "visible": flat_text(clean_text(str(anchor))), "kind": "anchor"})
    # Separate passes: malformed nested anchors must not invalidate descendants
    # while still reading their href attributes.
    for anchor in anchors:
        if anchor.parent is not None:
            anchor.decompose()
    for match in URL_RE.finditer(clean_text(str(root))):
        raw = trim_text_url(match.group())
        url = parse_web_url(raw)
        if url:
            links.append({**url, "visible": raw, "kind": "text"})
    return links


def comparable_display(link):
    """The displayed text of an anchor parsed as a URL, or None when it is not one."""
    if link["kind"] != "anchor":
        return None
    return parse_web_url(link["visible"], allow_bare=True)


def normalized_url_key(url, ignore_scheme=False):
    parsed = url["parsed"]
    port = url["port"]
    scheme = url["scheme"]
    if (scheme == "https" and port == 443) or (scheme == "http" and port == 80):
        port = None
    return (
        None if ignore_scheme else scheme,
        url["host"],
        port,
        parsed.path or "/",
        parsed.query,
        parsed.fragment,
    )
