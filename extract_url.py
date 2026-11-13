"""Static, per-link URL observations and explicitly defined email aggregates."""
import re,math
from collections import Counter
from urllib.parse import parse_qsl,unquote
from core import links_in_html,markup,comparable_display,normalized_url_key,suffix_rules,domain_parts,parse_web_url,run_module
from schema import feature
SHORTENERS={'bit.ly','tinyurl.com','t.co','ow.ly','is.gd','buff.ly','tiny.cc','cut.ly','cutt.ly','rebrand.ly','shorturl.at','rb.gy','bit.do','shorte.st'}
SENSITIVE=['secure','account','webscr','login','ebayisapi','signin','banking','confirm']

def entropy(text):
    n=len(text)
    return -sum((v/n)*math.log2(v/n) for v in Counter(text).values()) if n else 0.0

def tld_mentions(text):
    exact,_,_=suffix_rules();tlds={x for x in exact if '.' not in x}
    return [m.group(1).lower() for m in re.finditer(r'\.([a-z]{2,63})(?![a-z])',text,re.I) if m.group(1).lower() in tlds]

def embedded_domains(text):
    result=[]
    for m in re.finditer(r'(?i)(?:[a-z0-9-]+\.)+[a-z]{2,63}',unquote(text)):
        d=domain_parts(m.group())
        if d['known'] and d['registered']:result.append(m.group())
    return result

def per_url(link):
    raw=link['raw'];p=link['parsed'];h=link['host'];path=p.path;sub=link['subdomain'];scheme=link['scheme'];port=link['port']
    digits=sum(c.isdigit() for c in raw);letters=sum(c.isalpha() for c in raw);nonalpha=''.join(c for c in raw if not c.isalnum())
    hw=re.findall(r'[^\W\d_]+',h);hn=re.findall(r'\d+',h)
    unknown_scheme=scheme is None
    out={
      'url_length':len(raw),'url_hostname_length':len(h),'url_domain_length':len(link['registered']) if link['registered'] else None,'url_path_length':len(path),
      'url_domain_token_mean_chars':sum(map(len,h.split('.')))/len(h.split('.')),
      'url_subdomain_count':len(sub.split('.')) if sub else 0,'url_dot_count':raw.count('.'),
      'url_digit_count':digits,'url_digit_letter_ratio':digits/letters if letters else None,
      'url_dash_count':raw.count('-'),'url_slash_count':raw.count('/'),'url_double_slash_count':raw.count('//'),
      'url_underscore_count':raw.count('_'),'url_at_count':raw.count('@'),'url_nonascii_count':sum(ord(c)>127 for c in raw),
      'url_special_count':len(nonalpha),'url_sensitive_word_count':sum(raw.casefold().count(t) for t in SENSITIVE),
      'url_query_component_count':len(parse_qsl(p.query,keep_blank_values=True)),
      'url_entropy':entropy(raw),'url_special_entropy':entropy(nonalpha),
      'url_longest_hostname_word':max(map(len,hw),default=0),'url_longest_hostname_number':max(map(len,hn),default=0),
      'url_tld_path_count':len(tld_mentions(unquote(path))),
      'url_is_http':int(scheme=='http') if scheme else None,'url_is_https':int(scheme=='https') if scheme else None,
      'url_is_ip':int(link['ip']),'url_is_shortener':int(h in SHORTENERS),
      'url_has_at':int('@' in raw),'url_has_domain_dash':int('-' in link['registered']) if link['registered'] else None,
      'url_has_subdomain':int(bool(sub)),'url_tld_edu':int(link['suffix']=='edu'),'url_tld_org':int(link['suffix']=='org'),
      'url_port_mismatch':int(port not in (None,443 if scheme=='https' else 80)) if scheme else None,
      'url_action_word_present':int(any(t in raw.casefold() for t in ['click','here','login','update'])),
      'url_path_double_slash':int('//' in path),
      'url_nested_link_present':int(bool(embedded_domains(path+'?'+p.query))),
      'url_embedded_domain_path':int(bool(embedded_domains(path))),
      'url_mispositioned_tld':int(bool(tld_mentions(sub+'.') or tld_mentions(unquote(path)))),
      'url_exe_present':int(bool(re.search(r'(?i)\.exe(?:$|[/;?#])',unquote(raw)))),
      'url_scheme_unknown':int(unknown_scheme),'url_suffix_unknown':int(not link['known'] and not link['ip']),
    }
    return out

# Every base metric has a label and exact operational definition.
LABELS={
'url_length':('Lunghezza URL','Unicode code points of href/visible URL, no trailing-punctuation changes to href'),
'url_hostname_length':('Lunghezza hostname','len(IDNA normalized hostname)'),
'url_domain_length':('Lunghezza dominio registrabile','len(PSL registered domain); IP kept whole'),
'url_path_length':('Lunghezza path','len(urlsplit.path), excluding query/fragment'),
'url_domain_token_mean_chars':('Media lunghezza etichette hostname','Mean length of dot-separated hostname labels; not general lexical tokens'),
'url_subdomain_count':('Numero etichette di sottodominio','Labels before PSL registered domain; IP: 0'),
'url_dot_count':('Punti nell\'URL completo','Count . in raw URL, not hostname alone'),
'url_digit_count':('Cifre URL','Count isdigit characters in raw URL'),
'url_digit_letter_ratio':('Rapporto cifre/lettere URL','digit_count / alphabetic characters; blank if denominator=0'),
'url_dash_count':('Trattini URL','Count -'),
'url_slash_count':('Slash URL','Count / in entire URL including scheme'),
'url_double_slash_count':('Doppi slash URL','Nonoverlapping occurrences of //; includes scheme'),
'url_underscore_count':('Underscore URL','Count _'),
'url_at_count':('Chiocciole URL','Count @'),
'url_nonascii_count':('Caratteri non ASCII URL','Count Unicode code points >127'),
'url_special_count':('Caratteri non alfanumerici URL','Count characters not isalnum(), each counted once'),
'url_sensitive_word_count':('Parole sensibili URL','Substring occurrences of fixed eight-term list in extract_url.py'),
'url_query_component_count':('Componenti query','Number of parse_qsl pairs, including blank values and repeated keys'),
'url_entropy':('Entropia caratteri URL','Shannon entropy H=-sum(p*log2(p)), case-sensitive'),
'url_special_entropy':('Entropia caratteri non alfanumerici','Same entropy on sequence of nonalphanumeric characters'),
'url_longest_hostname_word':('Parola alfabetica piu lunga hostname','Longest alphabetic run in normalized hostname'),
'url_longest_hostname_number':('Sequenza numerica piu lunga hostname','Longest consecutive digit run in normalized hostname'),
'url_tld_path_count':('Menzioni di TLD nel path','Recognized .TLD occurrences in percent-decoded path; heuristic'),
}
for base,(meaning,formula) in LABELS.items():
    for agg in ['max','mean']:
        feature(base+'_'+agg,'url',meaning+' ('+agg+')',formula+'; '+agg+' across valid web URL occurrences',dtype='float',unit='bits' if 'entropy' in base else 'value',scope='web_links',limitation='Static URL syntax, not endpoint security. Per-link data also exported; repeated link occurrences retained.')
BOOL_LABELS={
 'url_is_http':'Schema esplicitamente HTTP', 'url_is_https':'Schema esplicitamente HTTPS','url_is_ip':'Hostname indirizzo IP',
 'url_is_shortener':'Hostname in lista fissa URL shortener','url_has_at':'Presenza @ in URL','url_has_domain_dash':'Trattino nel dominio registrabile',
 'url_has_subdomain':'Presenza sottodominio','url_tld_edu':'Suffisso edu','url_tld_org':'Suffisso org',
 'url_port_mismatch':'Porta esplicita diversa da 80 HTTP / 443 HTTPS','url_action_word_present':'click/here/login/update nell\'URL',
 'url_path_double_slash':'Doppio slash nel path','url_nested_link_present':'Dominio incorporato in path o query',
 'url_embedded_domain_path':'Dominio incorporato nel path','url_mispositioned_tld':'Menzione TLD in sottodominio o path',
 'url_exe_present':'Suffisso .exe nel testo URL', 'url_scheme_unknown':'Schema implicito non inferibile', 'url_suffix_unknown':'Suffisso non riconosciuto nello snapshot PSL',
}
for base,meaning in BOOL_LABELS.items():
    for agg in ['any','count']:
        feature(base+'_'+agg,'url',meaning+' ('+agg+')','See per_url(); '+('three-valued any: 1 if observed, blank if unresolved and not observed' if agg=='any' else 'count positive observations; blank if any URL value unknown'),dtype='int',scope='web_links',limitation='No network checks. Unknown scheme/suffix explicitly tracked.')
for name,meaning in [('url_count','Occorrenze URL web'),('url_unique_count','URL web distinti per stringa'),('url_display_comparable_count','Anchor con URL testuale confrontabile'),('url_display_full_mismatch_count','URL testuale diverso da href completo'),('url_display_domain_mismatch_count','Dominio registrabile testuale diverso da href')]:
    feature(name,'url',meaning,'Count parsed URL occurrences / comparable visible URLs; domain and full URL comparisons kept separate',dtype='int',scope='web_links')
ALIASES={'url_no_https':'url_is_http_any','url_spec_chars':'url_special_count_max','url_sensitive_words':'url_sensitive_word_count_max','url_tld_mis_pos':'url_mispositioned_tld_any','url_num_subdomains':'url_subdomain_count_max','url_shortened':'url_is_shortener_any','url_length':'url_length_max','url_ip_address':'url_is_ip_any'}
for alias,target in ALIASES.items():feature(alias,'url_compatibility','Alias compatibile: '+target,'Exact alias of '+target,alias_of=target,status='alias',scope='web_links')
feature('url_link_mismatch','url','Presenza discordanza URL visibile/href','int(url_display_full_mismatch_count>0) if comparable_count>0 else blank',dtype='int',scope='web_links',limitation='Compares claimed URL and href only. Cannot observe final redirects.')

def aggregate_metrics(ms):
    out={}
    for key in LABELS:
        vals=[m[key] for m in ms if m[key] is not None]
        out[key+'_max']=max(vals) if vals else None
        out[key+'_mean']=sum(vals)/len(vals) if vals else None
    for key in BOOL_LABELS:
        vals=[m[key] for m in ms];known=[v for v in vals if v is not None]
        out[key+'_any']=1 if any(known) else (0 if vals and len(known)==len(vals) else None)
        out[key+'_count']=sum(known) if len(known)==len(vals) else None
    return out

def compute(rows,args):
    out=[]
    for row in rows:
        links=links_in_html(markup(row));ms=[per_url(x) for x in links];d=aggregate_metrics(ms)
        comp=full=domain=0
        for x in links:
            visible=comparable_display(x)
            if not visible:continue
            comp+=1
            full+=normalized_url_key(x,visible['implicit_scheme'] or x['implicit_scheme'])!=normalized_url_key(visible,visible['implicit_scheme'] or x['implicit_scheme'])
            if x['registered'] and visible['registered']:domain+=x['registered']!=visible['registered']
        d.update(url_count=len(links),url_unique_count=len({x['raw'] for x in links}),url_display_comparable_count=comp,url_display_full_mismatch_count=full,url_display_domain_mismatch_count=domain)
        d.update({a:d[b] for a,b in ALIASES.items()});d['url_link_mismatch']=int(full>0) if comp else None
        out.append(d)
    return out
if __name__=='__main__':run_module(compute,'Static URL features, v2')
