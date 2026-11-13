"""HTML observations, never MIME attachment/header claims."""
import re,unicodedata
from bs4 import Comment
from core import markup,body_dom,clean_text,flat_text,links_in_html,sender_host,domain_parts,parse_web_url,run_module
from schema import feature
CTA=['click','verify','update','reset','confirm','claim','download','pay','open','sign in','log in','view','track','activate','continue','submit','redeem','check','order now','learn more']
from core import count_phrases
DEFS={
 'image_count_html':('Tag img nel corpo HTML','Count img tags; excludes CSS backgrounds and SVG; raw HTML, not loaded images'),
 'table_count_html':('Tabelle HTML','Count table tags in body'),
 'image_count_eml':('Alias storico del numero di tag img, NON parti EML','Alias of image_count_html'),
 'table_count_eml':('Alias storico delle tabelle HTML, NON analisi EML','Alias of table_count_html'),
 'html_svg_count':('Elementi SVG nel corpo','Count svg tags; separate from img tags'),
 'has_images_html':('Presenza di img o SVG','int(image_count_html + html_svg_count > 0)'),
 'html_anchor_count':('Elementi anchor con href','Count a[href], including placeholders/mailto/relative URLs'),
 'html_href_attribute_count':('Attributi href in qualunque tag','Count all body elements with href; not only anchors'),
 'html_placeholder_anchor_count':('Link vuoti o frammenti','Count a[href] with empty href or starting #'),
 'html_relative_anchor_count':('Link relativi non risolvibili offline','Nonempty anchor href without scheme, excluding #, //, www.'),
 'html_mailto_count':('Collegamenti mailto','Count a href starting mailto:'),
 'html_invalid_web_anchor_count':('Link web sintatticamente non validi','HTTP(S)/www/protocol-relative href rejected by strict URL parser'),
 'link_count':('Occorrenze di link web leggibili','Visible anchor HTTP(S), protocol-relative and www URLs plus plain-text URLs outside anchors; repeat occurrences retained'),
 'unique_link_domains':('Domini registrabili distinti dei link','Distinct PSL registered domains (IPs kept whole); private suffixes included'),
 'cta_anchor_count':('Anchor con richiesta di azione nel testo','Visible web anchors whose text matches at least one CTA phrase; plain-text URLs excluded'),
 'sender_link_domain_mismatch':('Discordanza tra dominio mittente e link','1 if any comparable registered-domain mismatch; blank if sender or link domain unavailable'),
 'html_button_count':('Pulsanti HTML espliciti','Count button and input[type=button|submit]'),
 'html_button_like_count':('Pulsanti e anchor con aspetto da pulsante','Explicit buttons plus CSS/class/role heuristic on anchors; not browser-rendered'),
 'has_buttons_html':('Presenza di pulsanti HTML o apparenti','int(html_button_like_count>0)'),
 'has_links_html':('Presenza di link web leggibili','int(link_count>0)'),
 'html_form_count':('Form nell\'email HTML','Count form tags in EMAIL, not landing website'),
 'html_comment_count':('Commenti HTML','Count Comment nodes in body; does not count DOCTYPE'),
 'html_script_count':('Script presenti nell\'email','Count script tags; scripts are NOT executed'),
 'html_iframe_count':('Frame nell\'email','Count iframe/frame tags'),
 'html_source_chars':('Lunghezza del sorgente HTML','Number of Unicode code points of canonical markup'),
 'html_source_bytes':('Dimensione UTF-8 del sorgente HTML','len(markup.encode(utf-8)); not MIME/wire size'),
 'html_source_kib':('Dimensione UTF-8 del sorgente in KiB','html_source_bytes / 1024; adaptation of Greco Body_size'),
 'html_visible_hidden_text_diff':('Differenza tra testo grezzo e leggibile','Number of characters removed by explicit hidden/non-content filtering; diagnostic only'),
}
for n,(m,f) in DEFS.items():
    alias={'image_count_eml':'image_count_html','table_count_eml':'table_count_html'}.get(n,'')
    feature(n,'structural',m,f,dtype='float' if n=='html_source_kib' else 'int',scope='HTML email or CSV sender',status='alias' if alias else 'proxy' if n in ['html_button_like_count','html_visible_hidden_text_diff'] else 'computed',alias_of=alias,limitation='Static HTML; no network, MIME reconstruction, or full browser/CSS rendering.')

def button_like(a):
    css=(a.get('style') or '').lower();cls=' '.join(a.get('class') or []).lower();parent=a.parent
    pcss=(parent.get('style') or '').lower() if getattr(parent,'get',None) else ''
    return bool(a.get('role','').lower()=='button' or re.search(r'\b(?:btn|button|cta)\b',cls) or ('background' in css and ('padding' in css or 'border-radius' in css)) or ('inline-block' in css and 'padding' in css) or ('background' in pcss and 'border-radius' in pcss))

def compute(rows,args):
    out=[]
    for row in rows:
        raw=markup(row);s=body_dom(raw);root=s.body or s;links=links_in_html(raw)
        anchors=root.find_all('a',href=True);sender=domain_parts(sender_host(row.get('from_email','')))['registered']
        domains={x['registered'] for x in links if x['registered']};mismatch=int(any(d!=sender for d in domains)) if sender and domains else None
        img=len(root.find_all('img'));tables=len(root.find_all('table'));svg=len(root.find_all('svg'))
        buttons=len(root.find_all('button'))+sum(str(x.get('type','')).lower() in ['button','submit'] for x in root.find_all('input'))
        like=buttons+sum(button_like(a) for a in anchors)
        placeholder=sum(not a['href'].strip() or a['href'].strip().startswith('#') for a in anchors)
        relative=sum(bool(a['href'].strip()) and not re.match(r'(?i)(?:[a-z][a-z0-9+.-]*:|//|www\.|#)',a['href'].strip()) for a in anchors)
        invalid=sum(bool(re.match(r'(?i)(?:https?://|www\.|//)',a['href'].strip())) and not parse_web_url(a['href']) for a in anchors)
        vals=[img,tables,img,tables,svg,int(img+svg>0),len(anchors),len(root.find_all(href=True)),placeholder,relative,sum(a['href'].strip().lower().startswith('mailto:') for a in anchors),invalid,len(links),len(domains),sum(x['kind']=='anchor' and bool(count_phrases(x['visible'],CTA)) for x in links),mismatch,buttons,like,int(like>0),int(bool(links)),len(root.find_all('form')),sum(isinstance(x,Comment) for x in root.descendants),len(root.find_all('script')),len(root.find_all(['iframe','frame'])),len(raw),len(raw.encode('utf-8')),len(raw.encode('utf-8'))/1024,max(0,len(flat_text(root.get_text(' ',strip=True)))-len(flat_text(clean_text(raw))))]
        out.append(dict(zip(DEFS,vals)))
    return out
if __name__=='__main__':run_module(compute,'HTML structural features, v2')
