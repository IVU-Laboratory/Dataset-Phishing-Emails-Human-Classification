"""TextBlob lexicon polarity and subjectivity, NOT sentiment confidence."""
from textblob import TextBlob
from core import all_text,run_module
from schema import feature
feature('sentiment_valence','sentiment','Polarita lessicale TextBlob','TextBlob(text).sentiment.polarity',dtype='float',unit='-1..1',scope='subject_body',status='proxy',limitation='Not IBM Watson; not emotion intensity/confidence. No training on study labels.',source='https://textblob.readthedocs.io/en/dev/quickstart.html#sentiment-analysis')
feature('sentiment_subjectivity','sentiment','Soggettivita lessicale TextBlob','TextBlob(text).sentiment.subjectivity',dtype='float',unit='0..1',scope='subject_body',status='proxy',limitation='NOT classification confidence.')
feature('sentiment_label_lexicon','sentiment','Etichetta derivata dalla polarita','positive if valence > threshold; negative if < -threshold; otherwise neutral',dtype='string',unit='label',scope='subject_body',status='derived',limitation='Threshold exposed as --sentiment-threshold; heuristic, not calibrated.')
def compute(rows,args):
    out=[]
    for row in rows:
        text=all_text(row)
        if not text:out.append({'sentiment_valence':None,'sentiment_subjectivity':None,'sentiment_label_lexicon':'unavailable'});continue
        s=TextBlob(text).sentiment;p=float(s.polarity);t=args.sentiment_threshold
        out.append({'sentiment_valence':p,'sentiment_subjectivity':float(s.subjectivity),'sentiment_label_lexicon':'positive' if p>t else 'negative' if p<-t else 'neutral'})
    return out
if __name__=='__main__':run_module(compute,'Offline lexicon sentiment, v2')
