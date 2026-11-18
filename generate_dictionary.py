#!/usr/bin/env python3
"""Generate the one ordered feature dictionary from feature_catalog.json."""
from pathlib import Path
from feature_spec import ENTRIES,FAMILIES

METHODS={
  'study_metadata':'Study metadata / experimentally assigned ground truth',
  'deterministic':'Deterministic extraction from displayed message fields and HTML',
  'human_in_the_loop':'LLM-assisted Human-in-the-Loop annotation',
}

def render():
    lines=[
      '# Email Feature Dictionary','',
      'This dictionary follows the exact column order of the Python feature catalog and one-sheet email matrix. Each row of the matrix represents one simulated HTML email stimulus.','',
      '## Acquisition methods','',
      '- **81 deterministic features** are computed by fixed Python rules on visible content and local HTML.',
      '- **54 judgment-dependent features** are assigned using a unified LLM-assisted Human-in-the-Loop (HITL) protocol: three complementary readings from a single model provide candidate labels, two human assessors review independently, and disagreements are resolved through consensus. These belong to the same methodological class irrespective of their feature family.',
      '- **7 study metadata fields** describe experiment-defined identifiers, authenticity labels, sender information and stimulus pairing.',
      '',
      '**Validation of the distributed artifact.** The included feature matrix is a reproducible baseline. Completing the independent human review and exporting the fully adjudicated 54-feature matrix are separate release operations. Consult `release/RELEASE_STATUS.json` for the current state; an acquisition-method label in this dictionary does not certify that the distributed values have already passed the full HITL review.','',
      'Missing / unobservable evidence is represented by an explicit missing value and is not equivalent to a negative indicator. Message emotion and persuasion codes describe the stimulus rather than emotions actually experienced by recipients.',''
    ]
    for family in FAMILIES:
        lines += ['## '+family,'','| Feature | Operational definition | Values | Acquisition method |',
            '|---|---|---|---|']
        for e in (x for x in ENTRIES if x['family']==family):
            clean=lambda x:' '.join(str(x).split()).replace('|',r'\|')
            lines.append(f"| `{e['name']}` | {clean(e['definition'])} | {clean(e['values'])} | {METHODS[e['acquisition_method']]} |")
        lines.append('')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    target=Path(__file__).resolve().parent/'FEATURE_DICTIONARY.md'
    target.write_text(render(),encoding='utf-8')
    print(target)
