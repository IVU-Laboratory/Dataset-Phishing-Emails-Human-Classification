#!/usr/bin/env python3
"""Generate a feature-semantics-only Markdown dictionary for the selected dataset."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRIES = json.loads((ROOT / 'feature_schema.json').read_text(encoding='utf-8'))
GROUPS = json.loads((ROOT / 'feature_groups.json').read_text(encoding='utf-8'))
BY_NAME = {item['name']: item for item in ENTRIES}
assert len(ENTRIES) == 142
assert [e['name'] for e in ENTRIES] == [n for names in GROUPS.values() for n in names]

# Definitions below are literal descriptions of the selected fields, not claims
# about external message authenticity or annotation validity.
CONTEXT = {
    'id': ('Unique identifier of an email stimulus.', 'Identifier; one value per email.'),
    'phishing': ('Email class label.', '1 = phishing; 0 = genuine.'),
    'topic': ('Topic assigned to the email, such as payments, login attempts, tracking, suspicious activity, required actions, or gift cards.', 'Categorical text.'),
    'difficulty_level': ('Difficulty category assigned to the email.', 'easy / medium / hard.'),
    'counterpart': ('Indicates whether the email has a paired counterpart stimulus.', '1 = paired; 0 = unpaired.'),
    'counterpart_email_id': ('Identifier of the associated counterpart email, when present.', 'Identifier; blank when no counterpart ID is recorded.'),
    'from_name': ('Sender display name shown to the recipient.', 'Text; a displayed identity, not an authenticated identity.'),
    'from_email': ('Sender email address shown to the recipient.', 'Email-address text; not evidence of authenticated sending infrastructure.'),
    'subject': ('Subject line of the email.', 'Text.'),
    'emotional_trigger': ('Single categorical label describing the emotional theme assigned to the message.', 'Fear / Happiness / Surprise in this dataset.'),
    'persuasion_principle': ('Single categorical label describing the main persuasion principle assigned to the message.', 'Authority / Scarcity / Reciprocity in this dataset.'),
    'sender_name_unrelated': ('Flags a sender display name that does not fit the represented sender or message context.', 'Boolean: True = flagged; False = not flagged.'),
    'similar_domain_used': ('Flags use of a domain resembling another expected or recognized domain.', 'Boolean: True = flagged; False = not flagged.'),
    'branding_elements_missing': ('Flags expected branding elements absent from the message.', 'Boolean: True = flagged; False = not flagged.'),
    'design_unprofessional': ('Flags an unprofessional or inconsistent visual presentation.', 'Boolean: True = flagged; False = not flagged.'),
    'missing_generic_greeting': ('Greeting-related anomaly indicator. The precise polarity of the recorded coding is not fully specified.', 'Boolean recorded flag; interpret polarity cautiously.'),
    'missing_personalization': ('Flags the absence of recipient-specific personalization.', 'Boolean: True = flagged; False = not flagged.'),
    'missing_sender_detail': ('Flags missing sender-identification or contact details.', 'Boolean: True = flagged; False = not flagged.'),
    'work_related': ('Indicates that the message concerns work or professional activities.', 'Boolean: True = present; False = absent.'),
    'from_authority': ('Indicates that the sender is presented as an authority figure or institution.', 'Boolean: True = present; False = absent.'),
    'spelling_errors_count': ('Number of spelling errors annotated in the email.', 'Non-negative integer count.'),
    'grammar_errors_count': ('Number of grammatical errors annotated in the email.', 'Non-negative integer count.'),
    'inconsistencies_count': ('Number of internal inconsistencies annotated in the message.', 'Non-negative integer count.'),
    'dangerous_attachments_count': ('Number of attachments annotated as dangerous.', 'Non-negative integer count; refers to annotation, not verified MIME attachments.'),
    'hidden_url_text_count': ('Number of annotated cases of misleading, hidden, or otherwise suspicious link text.', 'Non-negative integer count; broader than literal displayed-URL mismatch.'),
    'similar_domain_links_count': ('Number of annotated links using domains similar to an expected domain.', 'Non-negative integer count.'),
    'branding_imitation_count': ('Number of annotated instances of brand imitation.', 'Non-negative integer count.'),
    'branding_outdated_count': ('Number of annotated cues involving outdated branding.', 'Non-negative integer count.'),
    'fake_security_icons_count': ('Number of annotated deceptive security icons or symbols.', 'Non-negative integer count.'),
    'legal_language_count': ('Number of annotated legal or regulatory language cues.', 'Non-negative integer count.'),
    'unrelated_detail_count': ('Number of annotated details unrelated to the main message purpose.', 'Non-negative integer count.'),
    'sensitive_info_requests_count': ('Number of annotated requests for sensitive or confidential information.', 'Non-negative integer count.'),
    'time_pressure_count': ('Number of annotated cues that pressure the recipient to act quickly.', 'Non-negative integer count.'),
    'threats_count': ('Number of annotated threats or statements of negative consequences.', 'Non-negative integer count.'),
    'help_appeals_count': ('Number of annotated appeals asking for assistance or help.', 'Non-negative integer count.'),
    'too_good_to_be_true_offers_count': ('Number of annotated unusually attractive or implausible offers.', 'Non-negative integer count.'),
    'personalized_offer': ('Indicates an offer framed as tailored to a recipient.', 'Boolean: True = present; False = absent.'),
    'limited_time_offer_count': ('Number of annotated offers restricted by a stated time limit.', 'Non-negative integer count.'),
}

LABELS = {
    'Study identifiers and metadata': 'Email identification and context',
    'Study-provided content annotations': 'Annotated message characteristics',
    'Linguistic and personal-reference features': 'Text, typography, and personal references',
    'Email HTML and interaction affordances': 'HTML structure and interactive elements',
    'Static URL structure and lexical features': 'URL structure and content',
    'English thematic lexical counts': 'Thematic lexical counts',
    'Readability, spelling, and Greco-derived body cues': 'Readability and additional body-text indicators',
    'Lexicon-based tone': 'Lexicon-based sentiment',
    'Contextual semantic dimensions (exploratory AI ratings)': 'Contextual semantic dimensions',
    'Persuasion cues (exploratory AI ratings)': 'Persuasion cues',
    'Emotional cues and tone (exploratory AI ratings)': 'Emotional cues and contextual sentiment',
}

def compact(text: str) -> str:
    return ' '.join(str(text).strip().split()).replace('|', '\\|')

def defined_row(entry: dict) -> tuple[str, str]:
    name = entry['name']
    if name in CONTEXT:
        return CONTEXT[name]
    meaning = entry['meaning'].strip().rstrip('.') + '.'
    rule = entry['operational_definition'].strip().rstrip('.')
    if name.startswith('sem_'):
        if name == 'sem_sentiment_final':
            return meaning, 'neg = negative; neu = neutral; pos = positive.'
        if name.startswith(('sem_pp_', 'sem_et_')):
            return meaning, 'Binary rating: 1 = cue evidenced in the message; 0 = not evidenced.'
        return meaning, 'Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong.'
    if name.startswith('lex_'):
        return meaning, 'Non-negative integer; longest non-overlapping phrase matches in subject + visible body.'
    if name.endswith('_any') and name.startswith('url_'):
        return meaning, '1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate.'
    if name == 'sender_link_domain_mismatch':
        return meaning, '1 = at least one destination domain differs from the displayed sender domain; 0 = no mismatch; blank = cannot compare.'
    if name == 'named_greeting':
        return meaning, '1 = possible personal-name greeting; 0 = no matching greeting (heuristic).'
    if name == 'url_entropy_max' or name == 'url_special_entropy_max':
        return meaning, 'Maximum Shannon entropy, in bits per character, across parsed URLs; blank when undefined.'
    if name in ('mean_sentence_words', 'mean_word_chars', 'uppercase_ratio', 'body_no_vowel_ratio', 'sentiment_valence', 'sentiment_subjectivity'):
        return meaning, rule + '.'
    if name == 'flesch_reading_ease':
        return meaning, 'English readability score: higher usually means easier text; 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words).'
    if name == 'flesch_kincaid_grade':
        return meaning, 'Approximate US grade level: 0.39*(words/sentences) + 11.8*(syllables/words) - 15.59.'
    if name == 'automated_readability_index':
        return meaning, 'Approximate grade level based on characters per word and words per sentence.'
    if name.startswith('url_') and name.endswith(('_max', '_mean')):
        return meaning, rule + '.'
    return meaning, rule + '.'

lines = ['# Email Feature Dictionary', '',
    'Each row represents one email. Feature names are given exactly as they appear in the `EmailFeatures` worksheet.',
    '',
    '**Value conventions:** A blank value means missing, unavailable, or undefined; it is not equivalent to zero. Counts are non-negative unless noted. Binary annotations may be written as `True`/`False`, whereas computational indicators use `1`/`0`. Contextual scores describe textual evidence, not verified recipient reactions or the authenticity of a sender.',
    '']
for group, fields in GROUPS.items():
    lines.extend(['## '+LABELS[group], '', '| Feature | Definition | Values / interpretation |', '|---|---|---|'])
    for name in fields:
        description, interpretation = defined_row(BY_NAME[name])
        lines.append(f'| `{name}` | {compact(description)} | {compact(interpretation)} |')
    lines.append('')
output = '\n'.join(lines).rstrip()+'\n'
assert output.count('| `') == 142
for forbidden in ('Greco', 'intermediate feature', 'previous dataset', 'source studies', '555', 'curation', 'feature selection', 'original annotation'):
    assert forbidden.casefold() not in output.casefold(), forbidden
(ROOT/'FEATURE_DICTIONARY.md').write_text(output, encoding='utf-8')
print(f'Wrote {ROOT / "FEATURE_DICTIONARY.md"} ({len(ENTRIES)} entries; {len(output)} chars).')
