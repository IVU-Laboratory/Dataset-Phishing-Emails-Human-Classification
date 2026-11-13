"""Shared CLI for independent category modules: INPUT.csv OUTPUT.csv [--options]."""
import argparse
from pathlib import Path
from core import read_csv,write_csv,Config
from prepare_sources import resolve_explicit_sources
ROOT=Path(__file__).resolve().parent

def main(compute):
    p=argparse.ArgumentParser(description=f'Independent curated feature stage {compute.__module__}: first input CSV, then output CSV')
    p.add_argument('input_csv');p.add_argument('output_csv')
    p.add_argument('--source',choices=['csv','zip'],default='csv')
    p.add_argument('--html-zip');p.add_argument('--html-dir');p.add_argument('--html-map',default=str(ROOT/'assets/study_html_mapping.csv'))
    p.add_argument('--semantic-method',choices=['recorded','openai','static','none'],default='none')
    p.add_argument('--votes-file',default=str(ROOT/'assets/recorded_semantic_votes.json'))
    p.add_argument('--model',default=None)
    p.add_argument('--timeout',type=float,default=120)
    p.add_argument('--retries',type=int,default=2)
    p.add_argument('--max-characters',type=int,default=30000)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--overwrite',action='store_true')
    args=p.parse_args()
    if args.source=='zip' and not args.html_dir and not args.html_zip:args.html_zip=str(ROOT/'data/emails.zip')
    if args.source=='zip' and args.html_dir and args.html_zip:p.error('Use either --html-dir or --html-zip')
    if args.semantic_method=='openai' and not args.model:p.error('--model is required with OpenAI')
    if Path(args.input_csv).resolve()==Path(args.output_csv).resolve():p.error('Input/output CSV paths must differ')
    rows,columns,delimiter=read_csv(args.input_csv)
    cfg=Config(seed=args.seed,source=args.source,html_zip=args.html_zip,html_dir=args.html_dir,html_map=args.html_map)
    for field in ['semantic_method','votes_file','model','timeout','retries','max_characters']:
        setattr(cfg,field,getattr(args,field))
    if args.source=='zip':resolve_explicit_sources(rows,cfg)
    values=compute(rows,cfg)
    if len(values)!=len(rows):raise AssertionError('Stage changed row count')
    keys=list(values[0]);overlap=set(keys)&set(columns)
    if overlap:raise ValueError('Stage would overwrite existing CSV columns '+str(sorted(overlap)))
    for r,v in zip(rows,values,strict=True):r.update(v)
    write_csv(args.output_csv,rows,columns+keys,delimiter,overwrite=args.overwrite)
    print('Wrote',args.output_csv,'input columns:',len(columns),'new curated columns:',len(keys),'rows:',len(rows))
