#!/usr/bin/env python3
"""Render the feature dictionary from the ordered, source-neutral feature catalog."""
from email_features.paths import DOCS
from email_features.feature_spec import ENTRIES,FAMILIES,MODULES

def render():
    lines=['# Email Feature Dictionary','',
      'One row in the dataset represents one HTML email stimulus. The fields below are listed in exactly the same order as the dataset columns and feature modules.','',
      '**Missing values:** a blank cell means unavailable, undefined or not recorded; it is not equivalent to zero. Cues refer to text in the email, not to observed participant emotions or verified sender authenticity.','']
    for family,names in FAMILIES.items():
        lines += ['## '+family,'','| Field | Definition | Value / interpretation |','|---|---|---|']
        for entry in (e for e in ENTRIES if e['family']==family):
            clean=lambda x:' '.join(str(x).split()).replace('|',r'\|')
            lines.append(f"| `{entry['name']}` | {clean(entry['definition'])} | {clean(entry['values'])} |")
        lines.append('')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    dest=DOCS/'FEATURE_DICTIONARY.md'
    dest.write_text(render(),encoding='utf-8')
    print(dest)
