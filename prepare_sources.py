"""Source audit only by default. No class-label-assisted forced matching."""
import json,re,zipfile
from functools import lru_cache
from pathlib import Path,PurePosixPath
import numpy as np
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from core import clean_text,flat_text,markup,sha256,read_csv,run_module
from schema import feature
FIELDS={
'meta_body_source':'Fonte effettiva del corpo: CSV o mapping HTML esplicito',
'meta_html_selected':'File HTML scelto dal mapping esplicito; separato dal candidato automatico',
'meta_content_sha256':'SHA256 del markup effettivamente analizzato',
'meta_normalized_body_sha256':'SHA256 del testo leggibile normalizzato',
'meta_html_candidate':'File HTML candidato secondo similarita del contenuto; non usato come feature',
'meta_html_similarity':'Similarita coseno su caratteri del contenuto normalizzato',
'meta_html_match_margin':'Differenza fra prima e seconda similarita',
'meta_html_match_status':'normalized_exact / high_similarity / review_required / not_supplied',
'meta_html_candidate_sha256':'SHA256 dei byte HTML candidati',
}
for n,m in FIELDS.items():feature(n,'provenance',m,'See prepare_sources.py; audit only, never use as predictor',dtype='float' if n in ['meta_html_similarity','meta_html_match_margin'] else 'string',unit='metadata',scope='CSV and HTML archive',status='metadata')

def archive(args):
    items={}
    if args.html_zip:
        with zipfile.ZipFile(args.html_zip) as z:
            total=0
            for f in z.infolist():
                p=PurePosixPath(f.filename)
                if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe ZIP path: '+f.filename)
                if f.is_dir() or p.suffix.casefold() not in ['.html','.htm']:continue
                if f.filename in items:raise ValueError('Duplicate ZIP filename')
                if f.file_size>10_000_000:raise ValueError('HTML file too large')
                total+=f.file_size
                if total>100_000_000:raise ValueError('HTML archive exceeds 100MB uncompressed limit')
                data=z.read(f);items[f.filename]=data
    elif args.html_dir:
        root=Path(args.html_dir).resolve()
        for f in sorted(root.rglob('*')):
            if f.is_file() and f.suffix.casefold() in ['.html','.htm']:
                if not f.resolve().is_relative_to(root):raise ValueError('Symlink outside source root')
                if f.stat().st_size>10_000_000:raise ValueError('HTML file too large')
                items[str(f.relative_to(root))]=f.read_bytes()
    return dict(sorted(items.items()))

@lru_cache(maxsize=128)
def decode(data):
    # This study archive is UTF-8. Fail loudly rather than silently replace bytes.
    return data.decode('utf-8-sig',errors='strict')

def strip_wrapper(html_text,row):
    # Thunderbird export in this study embeds a second complete HTML document.
    # Keep the inner original document, not its simulated mail-client chrome.
    starts=list(re.finditer(r'<!DOCTYPE\s+html[^>]*>',html_text,re.I))
    if len(starts)>1 and 'moz-header' in html_text[:starts[-1].start()]:
        html_text=html_text[starts[-1].start():]
    subject=row.get('subject','').strip()
    if not subject or ('From:' not in html_text and 'Subject:' not in html_text):return html_text
    email=row.get('from_email','').removeprefix('mailto:')
    # Most archive files are unrelated to a candidate row. Avoid parsing the same
    # large HTML 36x36 times when neither exact subject nor sender can match.
    from html import unescape
    probe=unescape(html_text)
    if subject not in probe and (not email or email not in probe):return html_text
    soup=BeautifulSoup(html_text,'html.parser')
    limit=len(subject)+len(row.get('from_name',''))+len(row.get('from_email',''))+150
    # Handle both one combined div and separate From/Subject divs.
    for tag in list(soup.find_all(['div','header'])):
        if tag.parent is None:continue
        text=flat_text(tag.get_text(' ',strip=True))
        is_subject=text.startswith('Subject:') and flat_text(subject) in text
        email=row.get('from_email','').removeprefix('mailto:')
        is_from=text.startswith('From:') and (email in text if email else False)
        combined=text.startswith('From:') and 'Subject:' in text and flat_text(subject) in text
        if (is_subject or is_from or combined) and len(text)<limit:tag.decompose()
    for row_tag in list(soup.select('tr')):
        if row_tag.parent is not None and row_tag.select_one('.moz-header-display-name') and len(flat_text(row_tag.get_text(' ',strip=True)))<limit:row_tag.decompose()
    return str(soup)

def resolve_explicit_sources(rows,args):
    items=archive(args)
    ids=[r.get('id','') for r in rows]
    if not all(ids) or len(set(ids))!=len(ids):raise ValueError('Explicit HTML mapping requires unique, nonempty input id values')
    # Mapping files are not dataset CSVs and need no content column.
    import csv
    with open(args.html_map,encoding='utf-8-sig',newline='') as f:
        sample=f.readline();f.seek(0);d=';' if ';' in sample else ',';r=csv.DictReader(f,delimiter=d);maps=list(r)
    if not maps or not {'id','html_file'}<=set(maps[0]):raise ValueError('Mapping requires id,html_file')
    if len({x['id'] for x in maps})!=len(maps) or len({x['html_file'] for x in maps})!=len(maps):raise ValueError('Mapping must be one-to-one')
    mapping={x['id']:x['html_file'] for x in maps}
    for row in rows:
        name=mapping.get(row.get('id'))
        if name not in items:raise ValueError('Missing explicit HTML mapping for id '+str(row.get('id')))
        resolved=strip_wrapper(decode(items[name]),row)
        a=flat_text(clean_text(row['content']));b=flat_text(clean_text(resolved))
        if a!=b:
            v=TfidfVectorizer(analyzer='char',ngram_range=(3,5));x=v.fit_transform([a,b]);similarity=float((x[0]@x[1].T).toarray()[0,0]) if a and b else 0
            if similarity<args.source_mapping_min_similarity:raise ValueError('Mapped HTML content differs substantially for id '+str(row.get('id')))
        row['_resolved_content']=resolved
        row['_resolved_html_file']=name

def compute(rows,args):
    items=archive(args);names=list(items);texts=[flat_text(clean_text(r['content'])) for r in rows]
    # Each possible file is normalized with the candidate row metadata only to remove
    # its display wrapper. Matching never uses phishing/class/difficulty annotations.
    candidate_texts=[[flat_text(clean_text(strip_wrapper(decode(items[n]),r))) for n in names] for r in rows]
    results=[];chosen=[]
    for i,r in enumerate(rows):
        best=None;score=margin=None;status='not_supplied'
        if names:
            doc=[texts[i]]+candidate_texts[i]
            if any(doc):
                v=TfidfVectorizer(analyzer='char',ngram_range=(3,5));x=v.fit_transform(doc);sim=(x[:1]@x[1:].T).toarray()[0];order=np.argsort(-sim,kind='stable');best=int(order[0]);score=float(sim[best]);second=float(sim[order[1]]) if len(order)>1 else 0.;margin=score-second
                exact=[j for j,t in enumerate(candidate_texts[i]) if t==texts[i] and t]
                if len(exact)==1:best=exact[0];score=1.;margin=1-second;status='normalized_exact'
                elif score>=args.source_similarity and margin>=args.source_margin:status='high_similarity'
                else:status='review_required'
            else:status='review_required'
        name=names[best] if best is not None else '';chosen.append(name)
        results.append(dict(zip(FIELDS,['csv_content' if args.source=='csv' else 'explicit_html_mapping',r.get('_resolved_html_file',''),sha256(markup(r)),sha256(flat_text(clean_text(markup(r)))),name,score,margin,status,sha256(items[name]) if name else ''])))
    # Do not force a bijection that would silently accept an unrelated leftover file.
    for i,name in enumerate(chosen):
        if name and chosen.count(name)>1:results[i]['meta_html_match_status']='review_duplicate_candidate'
    return results
if __name__=='__main__':run_module(compute,'HTML source provenance audit, v2')
