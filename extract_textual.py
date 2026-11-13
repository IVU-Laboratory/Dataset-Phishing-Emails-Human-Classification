"""Language/formatting counts and explicitly heuristic personal-detail cues."""
import re,calendar
from datetime import date
from core import clean_text,flat_text,markup,words,sentences,EMAIL_RE,URL_RE,run_module
from schema import feature

DEFS={
'subject_chars':('Caratteri dell\'oggetto','len(subject), Unicode code points; no trimming'),
'subject_words':('Parole dell\'oggetto','Number of Unicode alphabetic tokens; internal apostrophe/hyphen retained'),
'body_chars':('Caratteri del testo leggibile','len(flattened visible body text); spaces count, markup does not'),
'body_words':('Parole del corpo','Unicode alphabetic tokens; pure numbers excluded'),
'sentence_count':('Frasi segmentate automaticamente','Deterministic English Punkt tokenizer on flattened text, fixed abbreviations and protected URL/email dots; final fragments may count'),
'mean_sentence_words':('Lunghezza media delle frasi segmentate','body_words / sentence_count'),
'mean_word_chars':('Lunghezza media delle parole','Sum of alphabetic characters of word tokens / body_words'),
'uppercase_ratio':('Proporzione di lettere maiuscole','Uppercase letters / cased letters (upper+lower), excluding digits/punctuation'),
'all_caps_tokens':('Parole completamente maiuscole','Alphabetic tokens with >=2 letters, all letters uppercase'),
'exclamation_count':('Punti esclamativi nel corpo','Occurrences of ! in visible body'),
'question_count':('Punti interrogativi nel corpo','Occurrences of ? in visible body'),
'digit_count':('Cifre nel corpo','Unicode characters satisfying isdigit() in visible body'),
'explicit_email_count':('Indirizzi email scritti nel corpo','Occurrences matched by EMAIL_RE, not deduplicated; not mailto-only'),
'date_count':('Espressioni di data nel corpo','Valid numeric dates dd/mm/yyyy, yyyy-mm-dd; English day-month/month-day, optional year; URLs/emails removed'),
'currency_count':('Riferimenti a valute','Nonoverlapping symbol+amount or currency-name matches; repeated mentions count'),
'reference_count':('Codici alfanumerici apparenti','Tokens >=7 chars with at least one letter AND one digit; URLs, emails and date spans removed'),
'placeholder_count':('Segnaposto a doppie graffe','Occurrences of {{...}}'),
'named_greeting':('Saluto seguito da nome apparente','Dear/Hi/Hello + optional title + capitalized non-generic token; heuristic, not NER'),
'personal_detail_count':('Somma degli indizi di dettaglio personale','explicit_email_count + date_count + currency_count + reference_count + placeholder_count + named_greeting'),
'placeholder_single_brace_count':('Segnaposto a graffe singole','Occurrences of {USER NAME}, etc., excluding {{...}}; extra measure, not placeholder_count'),
}
for n,(meaning,formula) in DEFS.items():
    feature(n,'textual',meaning,formula,dtype='float' if n.startswith('mean_') or n=='uppercase_ratio' else 'int',unit='ratio' if n.startswith('mean_') or n=='uppercase_ratio' else 'count',scope='subject' if n.startswith('subject') else 'visible_body',status='proxy' if n in ['date_count','reference_count','named_greeting','personal_detail_count'] else 'computed',limitation='Sentence/word segmentation is explicitly operationalized; no claim of perfect linguistic parsing.')

MONTHS={name.lower():i for i in range(1,13) for name in (calendar.month_name[i],calendar.month_abbr[i])};MONTHS['sept']=9
MO='(?:'+ '|'.join(sorted(MONTHS,key=len,reverse=True))+r')\.?'
DATE_RE=re.compile(r'\b(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|'+MO+r'\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|\d{1,2}(?:st|nd|rd|th)?\s+'+MO+r'(?:\s+\d{4})?)(?!\w)',re.I)

def valid_date(s):
    nums=re.findall(r'\d+',s);mo=re.search(MO,s,re.I)
    try:
        if mo:
            month=MONTHS[mo.group().lower().rstrip('.')];day=int(nums[0]);year=int(nums[1]) if len(nums)>1 else 2000
        else:
            n=list(map(int,nums))
            if len(nums[0])==4:year,month,day=n
            else:
                day,month,year=n
                if year<100:year+=2000
        date(year,month,day);return True
    except (ValueError,IndexError,KeyError):return False

def compute(rows,args):
    out=[]
    for row in rows:
        text=clean_text(markup(row));body=flat_text(text);subject=row.get('subject','')
        w=words(body);ss=sentences(text);up=sum(c.isupper() for c in body);lo=sum(c.islower() for c in body)
        without=URL_RE.sub(' ',EMAIL_RE.sub(' ',body));dates=[m for m in DATE_RE.finditer(without) if valid_date(m.group())]
        chars=list(without)
        for m in dates:chars[m.start():m.end()]=' '*(m.end()-m.start())
        no_dates=''.join(chars)
        refs=sum(len(s)>=7 and any(c.isalpha() for c in s) and any(c.isdigit() for c in s) for s in re.findall(r'(?<!\w)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*(?!\w)',no_dates))
        currency=len(re.findall(r'(?:[$\u20ac\u00a3]\s*\d[\d.,]*|\b\d[\d.,]*\s*[$\u20ac\u00a3]|\b(?:usd|eur|gbp|dollars?|euros?|pounds?)\b)',without,re.I))
        em=len(EMAIL_RE.findall(body));ph=len(re.findall(r'\{\{[^{}\n]+\}\}',body))
        match=re.search(r'\b(?:Dear|Hi|Hello)\s+(?:(?:Mr|Ms|Mrs|Dr)\.?\s+)?([A-Z][a-z]{1,})\b',body)
        generic={'customer','user','team','member','friend','sir','madam','there','subscriber','guest','recipient','colleague','all','support','account','valued','customers','everyone'}
        greeting=int(bool(match) and match.group(1).casefold() not in generic)
        vals=[len(subject),len(words(subject)),len(body),len(w),len(ss),len(w)/len(ss) if ss else None,sum(sum(c.isalpha() for c in x) for x in w)/len(w) if w else None,up/(up+lo) if up+lo else None,sum(sum(c.isalpha() for c in x)>=2 and x.isupper() for x in w),body.count('!'),body.count('?'),sum(c.isdigit() for c in body),em,len(dates),currency,refs,ph,greeting,em+len(dates)+currency+refs+ph+greeting,len(re.findall(r'(?<!\{)\{[^{}\n]+\}(?!\})',body))]
        out.append(dict(zip(DEFS,vals)))
    return out
if __name__=='__main__':run_module(compute,'Textual and personal-detail features, v2')
