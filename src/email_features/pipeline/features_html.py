"""HTML tags, actionable links, and visual affordance proxies in email markup."""

import argparse
import re

from bs4 import Comment
from tqdm import tqdm

from email_features.catalog import write_family
from email_features.files import read_json
from email_features.html_text import body_dom
from email_features.links import domain_parts, links_in_html, sender_host
from email_features.text import count_phrases, phrase_pattern

CTA = phrase_pattern(
    [
        "click",
        "verify",
        "update",
        "reset",
        "confirm",
        "claim",
        "download",
        "pay",
        "open",
        "sign in",
        "log in",
        "view",
        "track",
        "activate",
        "continue",
        "submit",
        "redeem",
        "check",
        "order now",
        "learn more",
    ]
)
BUTTON_CLASS_RE = re.compile(r"\b(?:btn|button|cta)\b")


def style_of(tag):
    return (tag.get("style") or "").lower() if getattr(tag, "get", None) else ""


def button_like(anchor):
    """Whether an anchor looks like a button (role, class or inline styling)."""
    css = style_of(anchor)
    classes = " ".join(anchor.get("class") or []).lower()
    parent_css = style_of(anchor.parent)
    return bool(
        anchor.get("role", "").lower() == "button"
        or BUTTON_CLASS_RE.search(classes)
        or ("background" in css and ("padding" in css or "border-radius" in css))
        or ("inline-block" in css and "padding" in css)
        or ("background" in parent_css and "border-radius" in parent_css)
    )


def compute(rows):
    results = []
    for row in tqdm(rows, desc="html", unit="email"):
        raw = row["html"]
        soup = body_dom(raw)
        root = soup.body or soup
        links = links_in_html(raw)
        anchors = root.find_all("a", href=True)
        sender = domain_parts(sender_host(row.get("from_email", "")))["registered"]
        destinations = {link["registered"] for link in links if link["registered"]}
        mismatch = (
            int(any(domain != sender for domain in destinations))
            if sender and destinations
            else None
        )
        buttons = len(root.find_all("button"))
        buttons += sum(
            str(field.get("type", "")).lower() in ("button", "submit")
            for field in root.find_all("input")
        )
        results.append(
            {
                "image_count_html": len(root.find_all("img")),
                "table_count_html": len(root.find_all("table")),
                "html_svg_count": len(root.find_all("svg")),
                "html_anchor_count": len(anchors),
                "html_placeholder_anchor_count": sum(
                    not a["href"].strip() or a["href"].strip().startswith("#") for a in anchors
                ),
                "html_mailto_count": sum(
                    a["href"].strip().lower().startswith("mailto:") for a in anchors
                ),
                "link_count": len(links),
                "unique_link_domains": len(destinations),
                "cta_anchor_count": sum(
                    link["kind"] == "anchor" and bool(count_phrases(link["visible"], CTA))
                    for link in links
                ),
                "sender_link_domain_mismatch": mismatch,
                "html_button_like_count": buttons + sum(button_like(a) for a in anchors),
                "html_comment_count": sum(isinstance(node, Comment) for node in root.descendants),
                "html_source_chars": len(raw),
            }
        )
    return results


FAMILY = "HTML structure and interactive elements"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails_json", help="Interim JSON written by prepare_emails")
    parser.add_argument("output_json", help="Interim JSON with the values of the family")
    args = parser.parse_args(argv)
    rows = read_json(args.emails_json)["rows"]
    write_family(args.output_json, FAMILY, rows, compute(rows))


if __name__ == "__main__":
    main()
