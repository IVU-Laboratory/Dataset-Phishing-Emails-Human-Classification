#!/usr/bin/env python3
"""Publishable stimulus-feature table from simulated HTML email sources.

Two positional arguments: source study CSV, output one-sheet XLSX.
Examples: see README.md. No web access in recorded/static/none semantic modes.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,math,os,sys,platform
from pathlib import Path
from collections import Counter
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
from core import Config,read_csv,sha256
from prepare_sources import resolve_explicit_sources
from feature_spec import GROUPS,NAMES
import textual_features,html_features,url_features,lexical_features,readability_features
import greco_body_features,tone_features,semantic_features

ROOT=Path(__file__).resolve().parent
MODULES=[
 ('linguistic',textual_features),('html',html_features),('url',url_features),
 ('lexical',lexical_features),('readability',readability_features),
 ('Greco body',greco_body_features),('tone',tone_features),('contextual semantics',semantic_features)]


def parse_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_csv',help='Study CSV with id, subject, content, from_email, etc.')
    p.add_argument('output_xlsx',help='Excel output with ONE worksheet named EmailFeatures')
    p.add_argument('--source',choices=['zip','csv'],default='zip',help='zip = explicit original HTML; csv = content field')
    p.add_argument('--html-zip',default=None)
    p.add_argument('--html-dir',default=None,help='Alternative directory to HTML ZIP')
    p.add_argument('--html-map',default=str(ROOT/'assets'/'study_html_mapping.csv'))
    p.add_argument('--semantic-method',choices=['recorded','openai','static','none'],default='recorded',
                   help='recorded = previously audited 3 ratings; openai = fresh 3 API calls; static/none leave contextual semantic columns blank')
    p.add_argument('--votes-file',default=str(ROOT/'assets'/'recorded_semantic_votes.json'))
    p.add_argument('--model',default=None,help='Required for --semantic-method openai; use model available to your API account')
    p.add_argument('--timeout',type=float,default=120.0)
    p.add_argument('--retries',type=int,default=2)
    p.add_argument('--max-characters',type=int,default=30000)
    p.add_argument('--seed',type=int,default=42,help='Provenance only; LLM calls are not made deterministic by this seed')
    p.add_argument('--csv-output',default=None,help='Optional machine-readable semicolon CSV with identical columns')
    p.add_argument('--audit-json',default=None,help='Optional reproducibility manifest; NOT an Excel sheet')
    p.add_argument('--overwrite',action='store_true')
    args=p.parse_args(argv)
    if args.source=='zip' and not args.html_zip and not args.html_dir:
        args.html_zip=str(ROOT/'data'/'emails.zip')
    if args.source=='zip' and args.html_zip and args.html_dir:
        p.error('Specify either --html-zip or --html-dir, not both')
    if args.semantic_method=='openai' and not args.model:p.error('Provide --model with --semantic-method openai')
    if args.semantic_method=='recorded' and not args.votes_file:p.error('Recorded mode requires --votes-file')
    if args.timeout<=0 or args.max_characters<=0 or args.retries<0:p.error('Invalid API options')
    output=Path(args.output_xlsx).resolve();input_p=Path(args.input_csv).resolve()
    if not input_p.exists():p.error('CSV input not found: '+str(input_p))
    if input_p==output:p.error('Input and output cannot be the same file')
    for target in [args.output_xlsx,args.csv_output,args.audit_json]:
        if target and Path(target).exists() and not args.overwrite:p.error('Output exists; use --overwrite: '+str(target))
    return args


def original_value(name,raw):
    if raw is None or raw in ('','NULL','null','NaN'):
        return None
    if name=='id':return raw
    if name in ('phishing','counterpart','counterpart_email_id'):
        try:return int(raw)
        except ValueError:return raw
    # Original annotations retain the study's ordinal/integer value types.
    if name in GROUPS['Study-provided content annotations']:
        try:
            value=float(raw)
            return int(value) if value.is_integer() else value
        except (ValueError,TypeError):return raw
    return raw


def safe_cell(value):
    if value is None:return None
    if isinstance(value,float) and not math.isfinite(value):raise ValueError('Nonfinite numeric output')
    if isinstance(value,str) and value.startswith(('=','+','-','@')):
        return "'"+value
    return value


def spreadsheet(groups,table,path,overwrite=False):
    dest=Path(path);dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() and not overwrite:raise FileExistsError(dest)
    wb=Workbook();ws=wb.active;ws.title='EmailFeatures';ws.sheet_view.showGridLines=False
    ws.freeze_panes='B2'
    ws.append(NAMES)
    colors=['16324F','30557A','1B6568','3B657A','4A5F79','2C6B56','7160A1','705C80','8A6837','805A71','36625B']
    for idx,(family,cols) in enumerate(groups.items()):
        for field in cols:
            pos=NAMES.index(field)+1;cell=ws.cell(1,pos)
            cell.font=Font(name='Aptos',size=10,bold=True,color='FFFFFF')
            cell.fill=PatternFill('solid',fgColor=colors[idx%len(colors)])
            cell.alignment=Alignment(horizontal='left',vertical='center',wrap_text=True)
            width=38 if field in ['subject','from_email','from_name'] else 28 if len(field)<25 else min(45,len(field)+4)
            ws.column_dimensions[get_column_letter(pos)].width=width
    ws.row_dimensions[1].height=49
    for i,record in enumerate(table,2):
        ws.append([safe_cell(record.get(key)) for key in NAMES])
        for col in [1,2]:ws.cell(i,col).alignment=Alignment(vertical='top')
        if i%2==0:
            for col in range(1,len(NAMES)+1):ws.cell(i,col).fill=PatternFill('solid',fgColor='F4F7FA')
    ws.auto_filter.ref=ws.dimensions
    wb.save(dest)
    # Formal QA: one tab; exactly 36 rows and curated columns (no extra sheets).
    read=load_workbook(dest,read_only=True,data_only=True)
    assert read.sheetnames==['EmailFeatures'],read.sheetnames
    sh=read.active
    assert sh.max_column==len(NAMES) and sh.max_row==len(table)+1
    assert [x.value for x in next(sh.iter_rows(min_row=1,max_row=1))]==NAMES
    read.close()


def main(argv=None):
    args=parse_args(argv)
    rows,original_columns,delimiter=read_csv(args.input_csv)
    if len(set(r.get('id','') for r in rows))!=len(rows):raise ValueError('Duplicate email IDs')
    original=[{k:r[k] for k in original_columns} for r in rows]
    cfg=Config(seed=args.seed,source=args.source,html_zip=args.html_zip,html_dir=args.html_dir,
               html_map=args.html_map,sentiment_threshold=0.05)
    for k in ['semantic_method','votes_file','model','timeout','retries','max_characters']:
        setattr(cfg,k,getattr(args,k))
    if args.source=='zip':
        if not args.html_dir and not Path(args.html_zip).is_file():raise FileNotFoundError(args.html_zip)
        resolve_explicit_sources(rows,cfg)
    # Build only curated columns; no full 555-column intermediate dataframe.
    output=[]
    for r in rows:
        output.append({k:original_value(k,r.get(k)) for k in GROUPS['Study identifiers and metadata']+
                       GROUPS['Study-provided content annotations']})
    counts={}
    for label,mod in MODULES:
        values=mod.compute(rows,cfg)
        if len(values)!=len(rows):raise AssertionError('Row count changed by '+label)
        for i,v in enumerate(values):
            overlap=set(output[i])&set(v)
            if overlap:raise ValueError('Overwriting existing columns: '+repr(overlap))
            output[i].update(v)
        counts[label]=len(values[0]) if values else 0
        print(f'{label}: {counts[label]} curated columns',flush=True)
    if set(output[0])!=set(NAMES):
        raise AssertionError('Mismatch with curated schema: '+str(set(NAMES)^set(output[0])))
    for i,record in enumerate(output):
        if set(record)!=set(NAMES):raise AssertionError('Schema missing on row '+str(i))
        for name,value in record.items():
            if isinstance(value,float) and not math.isfinite(value):raise ValueError(name+' contains nonfinite output')
        if record['id']!=original[i]['id']:raise AssertionError('ID mismatch')
    spreadsheet(GROUPS,output,args.output_xlsx,args.overwrite)
    if args.csv_output:
        target=Path(args.csv_output);target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('w' if args.overwrite else 'x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=NAMES,delimiter=';')
            w.writeheader();w.writerows([{k:('' if v is None else round(v,8) if isinstance(v,float) else v) for k,v in record.items()} for record in output])
    if args.audit_json:
        mf={'dataset_name':'Curated Scientific Data email stimulus features','source_rows':len(rows),
            'column_count':len(NAMES),'input_column_count':len(original_columns),
            'feature_groups':{k:len(v) for k,v in GROUPS.items()},'source_mode':args.source,
            'semantic_method':args.semantic_method,'model':args.model if args.semantic_method=='openai' else None,
            'semantic_caveat':'Repeated readings from one ChatGPT assistant; NOT human validation or independent raters.' if args.semantic_method=='recorded' else None,
            'input_sha256':sha256(Path(args.input_csv).read_bytes()),
            'html_zip_sha256':sha256(Path(args.html_zip).read_bytes()) if args.source=='zip' and not args.html_dir else None,
            'votes_sha256':sha256(Path(args.votes_file).read_bytes()) if args.semantic_method=='recorded' else None,
            'excel_sha256':sha256(Path(args.output_xlsx).read_bytes()),
            'python_version':platform.python_version(),'no_network_requests':args.semantic_method!='openai',
            'unavailable_fields_policy':'Missing values are blank, NEVER imputed as 0.'}
        p=Path(args.audit_json);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(mf,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Created',args.output_xlsx,'rows',len(output),'columns',len(NAMES),'worksheets',1)
    return output

if __name__=='__main__':main()
