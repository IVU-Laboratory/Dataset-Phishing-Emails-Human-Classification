#!/usr/bin/env python3
"""Extract documented features from HTML email stimuli into one-sheet XLSX and optional CSV."""
from __future__ import annotations
import argparse,csv,hashlib,importlib,json,math,os,platform
from pathlib import Path
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.utils import get_column_letter
from core import Config,read_csv,sha256
from input_sources import resolve_explicit_sources
from feature_spec import COLUMNS,FAMILIES,MODULES

ROOT=Path(__file__).resolve().parent

def arguments(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_csv',help='Semicolon/comma CSV containing id, subject, content and other optional study fields')
    p.add_argument('output_xlsx',help='One-sheet Excel file')
    p.add_argument('--source',choices=['zip','csv'],default='zip',help='Use mapped source HTMLs, or the CSV content field')
    source=p.add_mutually_exclusive_group()
    source.add_argument('--html-zip',help='HTML archive when --source zip')
    source.add_argument('--html-dir',help='Directory of HTMLs when --source zip')
    p.add_argument('--html-map',default=str(ROOT/'assets/html_mapping.csv'),help='Explicit id-to-HTML mapping')
    p.add_argument('--semantic-method',choices=['recorded','openai','static','none'],default='recorded',help='Recorded ratings, API ratings, or blank contextual labels')
    p.add_argument('--coded-method',choices=['source','openai','recorded','none'],default='source',help='Import source baseline, generate model proposals, replay verified model votes, or leave judgment fields blank')
    p.add_argument('--coded-votes-file',help='Recorded three-vote JSON for 31 categorical/content cue fields')
    p.add_argument('--coded-votes-output',help='Required with --coded-method openai: write all raw model votes, prompts referenced by current code')
    p.add_argument('--human-ratings',help='Optional completed 54-feature independent double-review grid; applies consensus if and ONLY if all are complete')
    p.add_argument('--review-report',help='Optional JSON report computed from the supplied human ratings')
    p.add_argument('--votes-file',default=str(ROOT/'assets/semantic_votes.json'))
    p.add_argument('--semantic-votes-output',help='Required for fresh semantic LLM ratings: writes hash-bound three-vote audit log')
    p.add_argument('--model',help='OpenAI API model identifier (required for --semantic-method openai)')
    p.add_argument('--timeout',type=float,default=120.0)
    p.add_argument('--retries',type=int,default=2)
    p.add_argument('--max-characters',type=int,default=120000)
    p.add_argument('--csv-output',help='Optional semicolon-delimited CSV using same feature order')
    p.add_argument('--manifest',help='Optional run metadata JSON, stored outside the dataset')
    p.add_argument('--seed',type=int,default=42,help='Recorded run setting; not a guarantee of LLM determinism')
    p.add_argument('--overwrite',action='store_true')
    a=p.parse_args(argv)
    if a.source=='zip' and not (a.html_zip or a.html_dir):a.html_zip=str(ROOT/'data/emails.zip')
    if (a.semantic_method=='openai' or a.coded_method=='openai') and not a.model:p.error('--model is required for API annotation')
    if a.coded_method=='openai' and not a.coded_votes_output:p.error('--coded-votes-output is required to audit new LLM proposals')
    if a.semantic_method=='openai' and not a.semantic_votes_output:p.error('--semantic-votes-output is required to audit new LLM proposals')
    if a.coded_method=='recorded' and not a.coded_votes_file:p.error('--coded-votes-file must contain ACTUAL 31-field LLM ratings')
    if a.review_report and not a.human_ratings:p.error('--review-report requires --human-ratings')
    if a.retries<0 or a.timeout<=0 or a.max_characters<=0:p.error('Invalid API parameters')
    targets=[Path(x).resolve() for x in [a.output_xlsx,a.csv_output,a.manifest,a.review_report,a.coded_votes_output,a.semantic_votes_output] if x]
    if len(targets)!=len(set(targets)) or Path(a.input_csv).resolve() in targets:p.error('Input and outputs must be different paths')
    if not a.overwrite:
        for name in targets:
            if name.exists():p.error(f'Output already exists: {name} (use --overwrite)')
    return a

def escape_excel(value):
    if value is None:return None
    if isinstance(value,float) and not math.isfinite(value):raise ValueError('Non-finite cell value')
    if isinstance(value,str) and value.startswith(('=','+','-','@')):return "'"+value
    return value

def export_excel(data,path):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    wb=Workbook();ws=wb.active;ws.title='EmailFeatures';ws.sheet_view.showGridLines=False;ws.freeze_panes='B2'
    ws.append(COLUMNS)
    palette=['213D5E','315A76','2C6B65','56677D','785E80','795E46','306F77','6C6F45','5C6892','7B5376','476B62']
    idx=0
    for j,(group,names) in enumerate(FAMILIES.items()):
        for name in names:
            idx+=1;head=ws.cell(1,idx)
            head.fill=PatternFill('solid',fgColor=palette[j%len(palette)])
            head.font=Font(name='Aptos',bold=True,color='FFFFFF',size=10)
            head.alignment=Alignment(horizontal='left',vertical='center',wrap_text=True)
            ws.column_dimensions[get_column_letter(idx)].width=min(44,max(20,len(name)+3))
    ws.row_dimensions[1].height=42
    for i,row in enumerate(data,2):
        ws.append([escape_excel(row[name]) for name in COLUMNS])
        if i%2==0:
            for j in range(1,len(COLUMNS)+1):ws.cell(i,j).fill=PatternFill('solid',fgColor='F4F7FA')
    ws.auto_filter.ref=ws.dimensions
    wb.save(p)
    check=load_workbook(p,read_only=True,data_only=True)
    assert check.sheetnames==['EmailFeatures']
    assert check.active.max_row==len(data)+1 and check.active.max_column==len(COLUMNS)
    check.close()

def export_csv(data,path):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS,delimiter=';',extrasaction='raise')
        w.writeheader()
        for row in data:
            w.writerow({k:round(v,8) if isinstance(v,float) else ('' if v is None else v) for k,v in row.items()})

def extract(rows,cfg):
    output=[{} for _ in rows]
    processed=set()
    for family,names in FAMILIES.items():
        path=MODULES[family]
        if path in processed:continue
        processed.add(path)
        mod=importlib.import_module(path)
        results=mod.compute(rows,cfg)
        if len(results)!=len(rows):raise AssertionError('Module changed row count: '+path)
        declared=[field for f in FAMILIES if MODULES[f]==path for field in FAMILIES[f]]
        for i,values in enumerate(results):
            if set(values)!=set(declared):raise AssertionError(f'Unexpected fields from {path}: {set(values)^set(declared)}')
            if set(values)&set(output[i]):raise AssertionError('Feature overlap: '+path)
            output[i].update(values)
        print(f'{family} ({path}): {len(declared)} columns',flush=True)
    for i,row in enumerate(output):
        if set(row)!=set(COLUMNS):raise AssertionError('Missing fields: '+str(set(row)^set(COLUMNS)))
        for key,value in row.items():
            if isinstance(value,float) and not math.isfinite(value):raise ValueError(f'Non-finite {key} at row {i}')
    return output

def main(argv=None):
    a=arguments(argv)
    rows,_,_=read_csv(a.input_csv)
    if not all(x.get('id') for x in rows) or len({x['id'] for x in rows})!=len(rows):raise ValueError('Every email needs a unique nonempty id')
    cfg=Config(seed=a.seed,source=a.source,html_zip=a.html_zip,html_dir=a.html_dir,html_map=a.html_map,source_mapping_min_similarity=.80)
    for name in ['semantic_method','votes_file','model','timeout','retries','max_characters','coded_method','coded_votes_file','coded_votes_output','semantic_votes_output']:
        setattr(cfg,name,getattr(a,name))
    if cfg.source=='zip':resolve_explicit_sources(rows,cfg)
    data=extract(rows,cfg)
    human_status='baseline_not_complete_54_field_human_review'
    if a.human_ratings:
        from tools.human_annotation_review import load_review,calculate_report,apply_consensus
        indexed=load_review(a.human_ratings,[r['id'] for r in data])
        report=calculate_report(indexed)
        if report['status']!='human_review_complete':
            raise ValueError('Human review is incomplete; cannot export an allegedly validated dataset')
        data=apply_consensus(COLUMNS,data,indexed)
        human_status='all_54_judgment_fields_consensus_applied_from_submitted_review_grid'
        if a.review_report:
            output=Path(a.review_report);output.parent.mkdir(parents=True,exist_ok=True)
            output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    export_excel(data,a.output_xlsx)
    if a.csv_output:export_csv(data,a.csv_output)
    if a.manifest:
        doc={'rows':len(data),'fields':len(COLUMNS),'categories':{g:len(v) for g,v in FAMILIES.items()},
             'input_sha256':sha256(Path(a.input_csv).read_bytes()),
             'semantic_method':a.semantic_method,'coded_method':a.coded_method,
             'human_review_status':human_status,
             'method_field_counts':{'study_metadata':7,'deterministic':81,'human_in_the_loop':54},
             'semantic_note':'Recorded three readings by one assistant are not independent human annotation.',
             'coded_note':'source mode imports reference values and does not perform model proposal generation or human validation.',
             'evidence_inventory_sha256':sha256((ROOT/'assets/evidence_inventory.json').read_bytes()),
             'runtime_python':platform.python_version(),
             'output_excel_sha256':sha256(Path(a.output_xlsx).read_bytes())}
        if a.html_zip:doc['html_zip_sha256']=sha256(Path(a.html_zip).read_bytes())
        if a.semantic_method=='recorded':doc['semantic_votes_sha256']=sha256(Path(a.votes_file).read_bytes())
        if a.coded_method=='recorded':doc['coded_votes_sha256']=sha256(Path(a.coded_votes_file).read_bytes())
        if a.coded_method=='openai':doc['coded_votes_output_sha256']=sha256(Path(a.coded_votes_output).read_bytes())
        if a.semantic_method=='openai':doc['semantic_votes_output_sha256']=sha256(Path(a.semantic_votes_output).read_bytes())
        if a.human_ratings:doc['human_ratings_sha256']=sha256(Path(a.human_ratings).read_bytes())
        target=Path(a.manifest);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    print(f'Done: {len(data)} emails x {len(COLUMNS)} columns; one-sheet Excel: {a.output_xlsx}')
    return data

if __name__=='__main__':main()
