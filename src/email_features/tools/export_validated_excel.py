#!/usr/bin/env python3
"""Export a human-consensus feature CSV into the existing single-sheet Excel layout.

Only semantic annotations may differ from the reference CSV; all other values
must be byte-equivalent as CSV fields. Preserves numeric cell types and styles.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
from email_features.paths import DATA_PROCESSED
from email_features.tools.validate_participant_join import read_table
from email_features.semantic_prompts import FEATURES,DIMENSIONS,BINARY
from openpyxl import load_workbook


def export_validated(baseline_csv,baseline_excel,adjudicated_csv,target):
    headers,orig=read_table(baseline_csv)
    final_headers,final=read_table(adjudicated_csv)
    if headers!=final_headers or len(orig)!=len(final):
        raise ValueError('Changed feature schema or number of stimuli')
    semantic={'sem_'+k+'_final' for k in FEATURES}
    for a,b in zip(orig,final,strict=True):
        if a['id']!=b['id']:
            raise ValueError('Email order or identity changed')
        for key in headers:
            if key not in semantic and a[key]!=b[key]:
                raise ValueError('Nonsemantic feature unexpectedly changed: '+key+' / '+a['id'])
    wb=load_workbook(baseline_excel)
    if wb.sheetnames!=['EmailFeatures']:
        raise ValueError('Base Excel should have exactly one worksheet')
    ws=wb.active
    if [cell.value for cell in ws[1]]!=headers or ws.max_row!=len(orig)+1:
        raise ValueError('Base Excel is not the same feature schema')
    for i,row in enumerate(final,2):
        if str(ws.cell(i,1).value)!=row['id']:
            raise ValueError('Base workbook ID differs at row '+str(i))
        for name in FEATURES:
            key='sem_'+name+'_final'
            j=headers.index(key)+1
            value=row[key]
            if value and name in DIMENSIONS+BINARY:
                ws.cell(i,j).value=int(value)
            else:
                ws.cell(i,j).value=value or None
    output=Path(target)
    if output.exists():raise ValueError('Refusing to overwrite existing XLSX '+str(output))
    output.parent.mkdir(parents=True,exist_ok=True)
    wb.save(output)
    wb.close()
    check=load_workbook(output,read_only=True)
    assert check.sheetnames==['EmailFeatures'] and check.active.max_row==len(final)+1
    check.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('adjudicated_csv')
    p.add_argument('output_xlsx')
    p.add_argument('--baseline-csv',default=str(DATA_PROCESSED/'EmailFeatures.csv'))
    p.add_argument('--baseline-excel',default=str(DATA_PROCESSED/'EmailFeatures.xlsx'))
    a=p.parse_args()
    export_validated(a.baseline_csv,a.baseline_excel,a.adjudicated_csv,a.output_xlsx)
    print('Validated annotation Excel written:',a.output_xlsx)

if __name__=='__main__':main()
