# Email Feature Dictionary

This dictionary follows the exact column order of the Python feature catalog and one-sheet email matrix. Each row of the matrix represents one simulated HTML email stimulus.

## Acquisition methods

- **81 deterministic features** are computed by fixed Python rules on visible content and local HTML.
- **54 judgment-dependent features** are assigned using a unified LLM-assisted Human-in-the-Loop (HITL) protocol: three complementary readings from a single model provide candidate labels, two human assessors review independently, and disagreements are resolved through consensus. These belong to the same methodological class irrespective of their feature family.
- **7 study metadata fields** describe experiment-defined identifiers, authenticity labels, sender information and stimulus pairing.

**Validation of the distributed artifact.** The included feature matrix is a reproducible baseline. Completing the independent human review and exporting the fully adjudicated 54-feature matrix are separate release operations. Consult `release/RELEASE_STATUS.json` for the current state; an acquisition-method label in this dictionary does not certify that the distributed values have already passed the full HITL review.

Missing / unobservable evidence is represented by an explicit missing value and is not equivalent to a negative indicator. Message emotion and persuasion codes describe the stimulus rather than emotions actually experienced by recipients.

## Email context and experimental labels

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `id` | Unique identifier of an email stimulus. | Identifier; one value per email. | Study metadata / experimentally assigned ground truth |
| `phishing` | Email class label. | 1 = phishing; 0 = genuine. | Study metadata / experimentally assigned ground truth |
| `topic` | Topic assigned to the email, such as payments, login attempts, tracking, suspicious activity, required actions, or gift cards. | Categorical text. | LLM-assisted Human-in-the-Loop annotation |
| `difficulty_level` | Difficulty category assigned to the email. | easy / medium / hard. | LLM-assisted Human-in-the-Loop annotation |
| `counterpart` | Indicates whether the email has a paired counterpart stimulus. | 1 = paired; 0 = unpaired. | Study metadata / experimentally assigned ground truth |
| `counterpart_email_id` | Identifier of the associated counterpart email, when present. | Identifier; blank when no counterpart ID is recorded. | Study metadata / experimentally assigned ground truth |
| `from_name` | Sender display name shown to the recipient. | Text; a displayed identity, not an authenticated identity. | Study metadata / experimentally assigned ground truth |
| `from_email` | Sender email address shown to the recipient. | Email-address text; not evidence of authenticated sending infrastructure. | Study metadata / experimentally assigned ground truth |
| `subject` | Subject line of the email. | Text. | Study metadata / experimentally assigned ground truth |
| `emotional_trigger` | Single categorical label describing the emotional theme assigned to the message. | Fear / Happiness / Surprise in this dataset. | LLM-assisted Human-in-the-Loop annotation |
| `persuasion_principle` | Single categorical label describing the main persuasion principle assigned to the message. | Authority / Scarcity / Reciprocity in this dataset. | LLM-assisted Human-in-the-Loop annotation |

## Annotated message cues

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `sender_name_unrelated` | Flags a sender display name that does not fit the represented sender or message context. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `similar_domain_used` | Flags use of a domain resembling another expected or recognized domain. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `branding_elements_missing` | Flags expected branding elements absent from the message. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `design_unprofessional` | Flags an unprofessional or inconsistent visual presentation. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `missing_generic_greeting` | Greeting-related anomaly indicator. The precise polarity of the recorded coding is not fully specified. | Boolean recorded flag; interpret polarity cautiously. | LLM-assisted Human-in-the-Loop annotation |
| `missing_personalization` | Flags the absence of recipient-specific personalization. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `missing_sender_detail` | Flags missing sender-identification or contact details. | Boolean: True = flagged; False = not flagged. | LLM-assisted Human-in-the-Loop annotation |
| `work_related` | Indicates that the message concerns work or professional activities. | Boolean: True = present; False = absent. | LLM-assisted Human-in-the-Loop annotation |
| `from_authority` | Indicates that the sender is presented as an authority figure or institution. | Boolean: True = present; False = absent. | LLM-assisted Human-in-the-Loop annotation |
| `spelling_errors_count` | Number of spelling errors annotated in the email. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `grammar_errors_count` | Number of grammatical errors annotated in the email. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `inconsistencies_count` | Number of internal inconsistencies annotated in the message. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `dangerous_attachments_count` | Number of attachments annotated as dangerous. | Non-negative integer count; refers to annotation, not verified MIME attachments. | LLM-assisted Human-in-the-Loop annotation |
| `hidden_url_text_count` | Number of annotated cases of misleading, hidden, or otherwise suspicious link text. | Non-negative integer count; broader than literal displayed-URL mismatch. | LLM-assisted Human-in-the-Loop annotation |
| `similar_domain_links_count` | Number of annotated links using domains similar to an expected domain. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `branding_imitation_count` | Number of annotated instances of brand imitation. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `branding_outdated_count` | Number of annotated cues involving outdated branding. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `fake_security_icons_count` | Number of annotated deceptive security icons or symbols. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `legal_language_count` | Number of annotated legal or regulatory language cues. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `unrelated_detail_count` | Number of annotated details unrelated to the main message purpose. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `sensitive_info_requests_count` | Number of annotated requests for sensitive or confidential information. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `time_pressure_count` | Number of annotated cues that pressure the recipient to act quickly. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `threats_count` | Number of annotated threats or statements of negative consequences. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `help_appeals_count` | Number of annotated appeals asking for assistance or help. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `too_good_to_be_true_offers_count` | Number of annotated unusually attractive or implausible offers. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |
| `personalized_offer` | Indicates an offer framed as tailored to a recipient. | Boolean: True = present; False = absent. | LLM-assisted Human-in-the-Loop annotation |
| `limited_time_offer_count` | Number of annotated offers restricted by a stated time limit. | Non-negative integer count. | LLM-assisted Human-in-the-Loop annotation |

## Text composition, style, and references

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `subject_chars` | Number of characters in the subject. | len(subject), Unicode code points; no trimming. | Deterministic extraction from displayed message fields and HTML |
| `subject_words` | Number of word tokens in the subject. | Number of Unicode alphabetic tokens; internal apostrophe/hyphen retained. | Deterministic extraction from displayed message fields and HTML |
| `body_chars` | Number of characters in the normalized visible email body. | len(flattened visible body text); spaces count, markup does not. | Deterministic extraction from displayed message fields and HTML |
| `body_words` | Number of word tokens in the normalized visible email body. | Unicode alphabetic tokens; pure numbers excluded. | Deterministic extraction from displayed message fields and HTML |
| `sentence_count` | Number of automatically segmented body sentences. | Deterministic English Punkt tokenizer on flattened text, fixed abbreviations and protected URL/email dots; final fragments may count. | Deterministic extraction from displayed message fields and HTML |
| `mean_sentence_words` | Average number of word tokens per segmented sentence. | body_words / sentence_count. | Deterministic extraction from displayed message fields and HTML |
| `mean_word_chars` | Average number of alphabetic characters per word token. | Sum of alphabetic characters of word tokens / body_words. | Deterministic extraction from displayed message fields and HTML |
| `uppercase_ratio` | Proportion of case-bearing body letters that are uppercase. | Uppercase letters / cased letters (upper+lower), excluding digits/punctuation. | Deterministic extraction from displayed message fields and HTML |
| `all_caps_tokens` | Count of fully uppercase alphabetic tokens of length at least two. | Alphabetic tokens with >=2 letters, all letters uppercase. | Deterministic extraction from displayed message fields and HTML |
| `exclamation_count` | Count of exclamation marks in visible body text. | Occurrences of ! in visible body. | Deterministic extraction from displayed message fields and HTML |
| `question_count` | Count of question marks in visible body text. | Occurrences of ? in visible body. | Deterministic extraction from displayed message fields and HTML |
| `digit_count` | Count of numeric digits in visible body text. | Unicode characters satisfying isdigit() in visible body. | Deterministic extraction from displayed message fields and HTML |
| `explicit_email_count` | Count of syntactically recognized email addresses in message text. | Occurrences matched by EMAIL_RE, not deduplicated; not mailto-only. | Deterministic extraction from displayed message fields and HTML |
| `date_count` | Count of date-like expressions matched by fixed patterns. | Valid numeric dates dd/mm/yyyy, yyyy-mm-dd; English day-month/month-day, optional year; URLs/emails removed. | Deterministic extraction from displayed message fields and HTML |
| `currency_count` | Count of currency amounts or symbols recognized in the message. | Nonoverlapping symbol+amount or currency-name matches; repeated mentions count. | Deterministic extraction from displayed message fields and HTML |
| `reference_count` | Count of alphanumeric identifiers or reference codes matching defined patterns. | Tokens >=7 chars with at least one letter AND one digit; URLs, emails and date spans removed. | Deterministic extraction from displayed message fields and HTML |
| `placeholder_single_brace_count` | Count of single-brace template variables. | Occurrences of {USER NAME}, etc., excluding {{...}}; extra measure, not placeholder_count. | Deterministic extraction from displayed message fields and HTML |
| `named_greeting` | Indicator for an apparent personal-name greeting. | 1 = possible personal-name greeting; 0 = no matching greeting (heuristic). | Deterministic extraction from displayed message fields and HTML |
| `body_no_vowel_ratio` | Ratio of alphabetic tokens containing no characters from the configured vowel set. | Alphabetic word tokens without a/e/i/o/u/y / alphabetic words; empty: blank. | Deterministic extraction from displayed message fields and HTML |
| `special_chars_body` | Count of selected special or non-ASCII characters in visible body text. | Each character matching [.,!?@\:GBP$EUR/-;*%+_] OR non-ASCII counted once; actual ASCII set in code. | Deterministic extraction from displayed message fields and HTML |
| `body_account_count` | Whole-word occurrences of account in the body. | Whole-word occurrences of account. | Deterministic extraction from displayed message fields and HTML |
| `body_bank_count` | Whole-word occurrences of bank in the body. | Whole-word occurrences of bank. | Deterministic extraction from displayed message fields and HTML |

## HTML structure and interactive elements

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `image_count_html` | Number of HTML img elements in the rendered-message source. | Count img tags; excludes CSS backgrounds and SVG; raw HTML, not loaded images. | Deterministic extraction from displayed message fields and HTML |
| `table_count_html` | Number of HTML table elements. | Count table tags in body. | Deterministic extraction from displayed message fields and HTML |
| `html_svg_count` | Number of SVG elements in the HTML body. | Count svg tags; separate from img tags. | Deterministic extraction from displayed message fields and HTML |
| `html_anchor_count` | Number of a elements that possess an href attribute. | Count a[href], including placeholders/mailto/relative URLs. | Deterministic extraction from displayed message fields and HTML |
| `html_placeholder_anchor_count` | Number of empty or fragment-only anchor destinations. | Count a[href] with empty href or starting #. | Deterministic extraction from displayed message fields and HTML |
| `html_mailto_count` | Number of mailto anchor destinations. | Count a href starting mailto:. | Deterministic extraction from displayed message fields and HTML |
| `link_count` | Number of extracted web URL occurrences from supported sources. | Visible anchor HTTP(S), protocol-relative and www URLs plus plain-text URLs outside anchors; repeat occurrences retained. | Deterministic extraction from displayed message fields and HTML |
| `unique_link_domains` | Number of distinct registrable destination domains. | Distinct PSL registered domains (IPs kept whole); private suffixes included. | Deterministic extraction from displayed message fields and HTML |
| `cta_anchor_count` | Number of anchors whose visible text resembles a call to action. | Visible web anchors whose text matches at least one CTA phrase; plain-text URLs excluded. | Deterministic extraction from displayed message fields and HTML |
| `sender_link_domain_mismatch` | Whether at least one destination registrable domain differs from the displayed sender email domain. | 1 = at least one destination domain differs from the displayed sender domain; 0 = no mismatch; blank = cannot compare. | Deterministic extraction from displayed message fields and HTML |
| `html_button_like_count` | Number of buttons or visually button-like anchor elements. | Explicit buttons plus CSS/class/role heuristic on anchors; not browser-rendered. | Deterministic extraction from displayed message fields and HTML |
| `html_comment_count` | Number of HTML comment nodes. | Count Comment nodes in body; does not count DOCTYPE. | Deterministic extraction from displayed message fields and HTML |
| `html_source_chars` | Length of the HTML source in Unicode code points. | Number of Unicode code points of canonical markup. | Deterministic extraction from displayed message fields and HTML |

## URL syntax and destination cues

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `url_display_comparable_count` | Number of anchors whose visible text is a comparable web URL. | Count parsed URL occurrences / comparable visible URLs; domain and full URL comparisons kept separate. | Deterministic extraction from displayed message fields and HTML |
| `url_display_full_mismatch_count` | Number of comparable anchors where the shown full URL differs from the destination href. | Count parsed URL occurrences / comparable visible URLs; domain and full URL comparisons kept separate. | Deterministic extraction from displayed message fields and HTML |
| `url_unique_count` | Number of distinct normalized URL strings. | Count parsed URL occurrences / comparable visible URLs; domain and full URL comparisons kept separate. | Deterministic extraction from displayed message fields and HTML |
| `url_length_max` | Maximum of length of the URL string across extracted web links. | Unicode code points of href/visible URL, no trailing-punctuation changes to href; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_length_mean` | Mean of length of the URL string across extracted web links. | Unicode code points of href/visible URL, no trailing-punctuation changes to href; mean across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_hostname_length_max` | Maximum of hostname length across extracted web links. | len(IDNA normalized hostname); max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_domain_length_max` | Maximum of registrable domain length across extracted web links. | len(PSL registered domain); IP kept whole; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_path_length_max` | Maximum of URL path length across extracted web links. | len(urlsplit.path), excluding query/fragment; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_domain_token_mean_chars_max` | Maximum of mean hostname-label length across extracted web links. | Mean length of dot-separated hostname labels; not general lexical tokens; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_subdomain_count_max` | Maximum of number of subdomains across extracted web links. | Labels before PSL registered domain; IP: 0; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_digit_count_max` | Maximum of number of digits across extracted web links. | Count isdigit characters in raw URL; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_digit_letter_ratio_max` | Maximum of digit-to-letter ratio across extracted web links. | digit_count / alphabetic characters; blank if denominator=0; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_dash_count_max` | Maximum of number of hyphens across extracted web links. | Count -; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_underscore_count_max` | Maximum of number of underscore characters across extracted web links. | Count _; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_at_count_max` | Maximum of number of at-signs across extracted web links. | Count @; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_special_count_max` | Maximum of number of configured URL special characters across extracted web links. | Count characters not isalnum(), each counted once; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_sensitive_word_count_max` | Maximum of number of sensitive/security terms in URL across extracted web links. | Substring occurrences of fixed eight-term list in extract_url.py; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_query_component_count_max` | Maximum of number of query components across extracted web links. | Number of parse_qsl pairs, including blank values and repeated keys; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_entropy_max` | Maximum of Shannon entropy of URL character distribution across extracted web links. | Maximum Shannon entropy, in bits per character, across parsed URLs; blank when undefined. | Deterministic extraction from displayed message fields and HTML |
| `url_special_entropy_max` | Maximum of Shannon entropy of non-alphanumeric URL characters across extracted web links. | Maximum Shannon entropy, in bits per character, across parsed URLs; blank when undefined. | Deterministic extraction from displayed message fields and HTML |
| `url_longest_hostname_word_max` | Maximum of length of longest alphabetic run in hostname across extracted web links. | Longest alphabetic run in normalized hostname; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_longest_hostname_number_max` | Maximum of length of longest digit run in hostname across extracted web links. | Longest consecutive digit run in normalized hostname; max across valid web URL occurrences. | Deterministic extraction from displayed message fields and HTML |
| `url_is_http_any` | Any-occurrence indicator of presence of an explicit HTTP scheme across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_is_https_any` | Any-occurrence indicator of presence of an explicit HTTPS scheme across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_is_ip_any` | Any-occurrence indicator of IP-address host occurrence across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_has_domain_dash_any` | Any-occurrence indicator of hostname containing a hyphen across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_action_word_present_any` | Any-occurrence indicator of action-related keyword in a URL across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_nested_link_present_any` | Any-occurrence indicator of nested link or URL encoded in the query across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_mispositioned_tld_any` | Any-occurrence indicator of top-level-domain cue appearing in an unexpected location across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |
| `url_scheme_unknown_any` | Any-occurrence indicator of URL with an unknown or unstated scheme across extracted web links. | 1 = condition observed in at least one parsed URL; 0 = not observed when assessable; blank = indeterminate. | Deterministic extraction from displayed message fields and HTML |

## Thematic lexical signals

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `lex_urgency_count` | Number of recognized phrase matches related to urgency, deadlines and time pressure. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_threat_loss_count` | Number of recognized phrase matches related to threats, penalties or loss. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_gain_reward_count` | Number of recognized phrase matches related to gains and rewards. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_promotion_count` | Number of recognized phrase matches related to commercial offers or promotions. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_workflow_count` | Number of recognized phrase matches related to workflows and administrative tasks. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_internal_count` | Number of recognized phrase matches related to internal business communication. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_employment_count` | Number of recognized phrase matches related to employment and HR matters. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_security_count` | Number of recognized phrase matches related to account and security matters. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_financial_count` | Number of recognized phrase matches related to financial transactions and money. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |
| `lex_action_count` | Number of recognized phrase matches related to explicit action requests. | Non-negative integer; longest non-overlapping phrase matches in subject + visible body. | Deterministic extraction from displayed message fields and HTML |

## Readability and orthography

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `flesch_reading_ease` | English Flesch Reading Ease score; larger values conventionally indicate easier text. | English readability score: higher usually means easier text; 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words). | Deterministic extraction from displayed message fields and HTML |
| `flesch_kincaid_grade` | English Flesch–Kincaid approximate US grade level. | Approximate US grade level: 0.39*(words/sentences) + 11.8*(syllables/words) - 15.59. | Deterministic extraction from displayed message fields and HTML |
| `automated_readability_index` | Automated Readability Index (ARI) grade estimate. | Approximate grade level based on characters per word and words per sentence. | Deterministic extraction from displayed message fields and HTML |
| `spelling_unknown_token_count` | Number of word token occurrences not found in the selected English dictionaries. | English CMU or TextBlob dictionary membership; >=3-letter non-allcaps tokens; excludes URLs/email addresses and frozen brand list. | Deterministic extraction from displayed message fields and HTML |

## Lexicon-based sentiment

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `sentiment_valence` | Lexicon-derived TextBlob sentiment polarity; -1 (negative) to +1 (positive). | TextBlob(text).sentiment.polarity. | Deterministic extraction from displayed message fields and HTML |
| `sentiment_subjectivity` | Lexicon-derived TextBlob subjectivity estimate on 0–1 scale. | TextBlob(text).sentiment.subjectivity. | Deterministic extraction from displayed message fields and HTML |

## Contextual semantic dimensions

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `sem_organizational_relevance_final` | Workplace/organization relevance (not just brand presence). | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_routine_workflow_mimicry_final` | Similarity to a routine procedural transaction or work/service task. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_personalization_final` | Recipient- or transaction-specific details; unreplaced placeholders are weak evidence. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_contextual_plausibility_final` | Internal coherence of the message, NOT verification of authenticity. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_action_specificity_final` | How concrete and actionable the requested behavior is. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_consequence_severity_final` | Strength of explicitly threatened negative consequences. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_urgency_final` | Explicit temporal pressure or demands for immediacy, not the same as scarcity. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_promotional_style_final` | Sales promotion, incentives, prizes, gifts and offers. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_internal_communication_cues_final` | Explicit employee-to-employee internal communication signals. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_employment_relevance_final` | Employment, HR, staffing, work-related role content. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_security_relevance_final` | Login, account safety, credentials and compromise relevance. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |
| `sem_financial_relevance_final` | Payments, amounts, refunds, financial obligations or losses. | Ordinal rating: 0 = absent; 1 = weak; 2 = moderate; 3 = strong; 4 = very strong. | LLM-assisted Human-in-the-Loop annotation |

## Persuasion cues

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `sem_pp_authority_final` | An explicit appeal to institutional/official expertise, duty, regulation, or commanding authority; sender brand alone is not enough. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_pp_commitment_consistency_final` | Invokes a past commitment, previous behavior or established identity to motivate compliance, not just a greeting. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_pp_liking_final` | Uses personalized affiliation, praise, affinity or friendship to gain compliance, not basic politeness. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_pp_reciprocity_final` | Uses a previously provided favor or stated act of giving to create an obligation or exchange; a prize alone may be only a promotion. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_pp_scarcity_final` | Explicitly limited availability, quantity, or offer window. A penalty deadline alone is urgency, NOT scarcity. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_pp_social_proof_final` | Explicitly states that other people/groups adopt, recommend or approve the action; “all customers are eligible” is not proof. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |

## Emotional cues and overall tone

| Feature | Operational definition | Values | Acquisition method |
|---|---|---|---|
| `sem_et_anger_final` | Textual cues that evoke anger, blame, indignation or accusation (not a prediction of the recipient’s actual emotions). | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_et_fear_final` | Textual cues of threats, account compromise, losses or insecurity (not the recipient’s observed emotional response). | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_et_happiness_final` | Textual cues of joy, pleasant reward, success, benefit or relief. | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_et_surprise_final` | Textual cues of unexpected events, sudden gifts, or unfamiliar logins (can co-occur with fear or happiness). | Binary rating: 1 = cue evidenced in the message; 0 = not evidenced. | LLM-assisted Human-in-the-Loop annotation |
| `sem_sentiment_final` | Overall valence of the message. | neg = negative; neu = neutral; pos = positive. | LLM-assisted Human-in-the-Loop annotation |

