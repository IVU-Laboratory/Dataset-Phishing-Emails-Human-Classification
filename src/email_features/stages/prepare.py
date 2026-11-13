#!/usr/bin/env python3
"""Stage `prepare`: read the study CSV and resolve each email ID to its source HTML."""
from __future__ import annotations
import argparse
from email_features.core import Config, read_csv
from email_features.input_sources import resolve_explicit_sources
from email_features.paths import DATA_EXTERNAL
from email_features.stages.interim import write_json


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_csv', help='Study CSV containing id, subject, content and other study fields')
    p.add_argument('output_json', help='Interim JSON with the resolved email rows')
    p.add_argument('--source', choices=['zip', 'csv'], default='zip', help='Use mapped source HTMLs, or the CSV content field')
    group = p.add_mutually_exclusive_group()
    group.add_argument('--html-zip', help='HTML archive when --source zip')
    group.add_argument('--html-dir', help='Directory of HTMLs when --source zip')
    p.add_argument('--html-map', default=str(DATA_EXTERNAL / 'html_mapping.csv'), help='Explicit id-to-HTML mapping')
    p.add_argument('--mapping-min-similarity', type=float, default=.80)
    a = p.parse_args(argv)
    if a.source == 'zip' and not (a.html_zip or a.html_dir):
        p.error('Provide --html-zip or --html-dir for --source zip')
    rows, _, _ = read_csv(a.input_csv)
    if not all(x.get('id') for x in rows) or len({x['id'] for x in rows}) != len(rows):
        raise ValueError('Every email needs a unique nonempty id')
    cfg = Config(source=a.source, html_zip=a.html_zip, html_dir=a.html_dir, html_map=a.html_map,
                 source_mapping_min_similarity=a.mapping_min_similarity)
    if cfg.source == 'zip':
        resolve_explicit_sources(rows, cfg)
    write_json(a.output_json, {'rows': rows})
    print(f'Resolved {len(rows)} emails -> {a.output_json}')


if __name__ == '__main__':
    main()
