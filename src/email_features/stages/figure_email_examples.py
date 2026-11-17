"""Stage `figure_email_examples`: one vector PDF for a genuine and one for a phishing email.

Each PDF shows the sender and subject in a framed header above the email as the participant
saw it. The HTML is rendered offline: remote images are never fetched (the build must not depend
on the network), so the logo is replaced by a text wordmark (its alt text) and the other icons
are dropped. This keeps the whole page vector. The PDFs are intended as subfigures of the paper.
"""

import argparse
import math
from pathlib import Path

from playwright.sync_api import sync_playwright

from email_features.interim import read_json

PAGE_WIDTH_PX = 760

# Moves the email into a frame that starts with the sender/subject header.
FRAME_SCRIPT = """
([sender, subject]) => {
  const images = Array.from(document.querySelectorAll('img'));
  const [logo, ...icons] = images;
  const wordmark = document.createElement('span');
  wordmark.textContent = logo.alt;
  wordmark.style.cssText = 'font-weight:bold; font-size:22px;';
  logo.replaceWith(wordmark);
  icons.forEach((icon) => icon.remove());
  const frame = document.createElement('div');
  frame.style.cssText = 'border:1px solid #808080; padding:14px 24px 24px 24px;' +
    'font:15px Helvetica, Arial, sans-serif; color:#000; background:#fff;';
  const header = document.createElement('div');
  header.style.marginBottom = '8px';
  for (const [name, value] of [['Sender', sender], ['Subject', subject]]) {
    const line = document.createElement('div');
    const bold = document.createElement('b');
    bold.textContent = name + ': ';
    line.append(bold, value);
    header.append(line);
  }
  const card = document.createElement('div');
  card.style.cssText = 'border:1px solid #d0d0d0; box-sizing:border-box; margin:0 auto;' +
    'width:680px;';
  card.append(...document.body.childNodes);
  frame.append(header, card);
  document.documentElement.style.background = '#fff';
  document.body.style.cssText = 'margin:0; background:#fff;';
  document.body.append(frame);
  return document.body.getBoundingClientRect().height;
}
"""


def sender_line(row):
    return f"{row['from_name']} <{row['from_email']}>"


def render_pdf(page, row, output):
    """Render the framed email to a single page that is exactly as tall as its content."""
    page.set_content(row["content"])
    height = page.evaluate(FRAME_SCRIPT, [sender_line(row), row["subject"]])
    page.pdf(
        path=str(output),
        width=f"{PAGE_WIDTH_PX}px",
        height=f"{math.ceil(height)}px",
        print_background=True,
        margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails", help="Interim emails JSON")
    parser.add_argument("output_dir", help="Output folder, created if missing")
    parser.add_argument("--genuine-id", required=True, help="Email id of the genuine example")
    parser.add_argument("--phishing-id", required=True, help="Email id of the phishing example")
    args = parser.parse_args(argv)

    rows = {row["id"]: row for row in read_json(args.emails)["rows"]}
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = {
        "genuine_example.pdf": rows[args.genuine_id],
        "phishing_example.pdf": rows[args.phishing_id],
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": PAGE_WIDTH_PX, "height": 100})
        page.route("http*://**", lambda route: route.abort())
        for name, row in targets.items():
            render_pdf(page, row, output_dir / name)
        browser.close()


if __name__ == "__main__":
    main()
