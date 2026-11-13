"""HTML tags, actionable links, and visual affordance proxies in email markup."""

import re

from bs4 import Comment

from email_features.core import (
    body_dom,
    count_phrases,
    domain_parts,
    links_in_html,
    markup,
    sender_host,
)

CTA = [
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


def button_like(anchor):
    css = (anchor.get("style") or "").lower()
    classes = " ".join(anchor.get("class") or []).lower()
    parent = anchor.parent
    parent_css = (parent.get("style") or "").lower() if getattr(parent, "get", None) else ""
    return bool(
        anchor.get("role", "").lower() == "button"
        or re.search(r"\b(?:btn|button|cta)\b", classes)
        or ("background" in css and ("padding" in css or "border-radius" in css))
        or ("inline-block" in css and "padding" in css)
        or ("background" in parent_css and "border-radius" in parent_css)
    )


def compute(rows, cfg):
    out = []
    for row in rows:
        raw = markup(row)
        soup = body_dom(raw)
        root = soup.body or soup
        links = links_in_html(raw)
        anchors = root.find_all("a", href=True)
        sender = domain_parts(sender_host(row.get("from_email", "")))["registered"]
        destinations = {x["registered"] for x in links if x["registered"]}
        mismatch = int(any(d != sender for d in destinations)) if sender and destinations else None
        buttons = len(root.find_all("button")) + sum(
            str(x.get("type", "")).lower() in ("button", "submit") for x in root.find_all("input")
        )
        record = {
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
                x["kind"] == "anchor" and bool(count_phrases(x["visible"], CTA)) for x in links
            ),
            "sender_link_domain_mismatch": mismatch,
            "html_button_like_count": buttons + sum(button_like(a) for a in anchors),
            "html_comment_count": sum(isinstance(x, Comment) for x in root.descendants),
            "html_source_chars": len(raw),
        }
        out.append(record)
    return out


if __name__ == "__main__":
    from email_features.standalone import main

    main("email_features.features.html")
