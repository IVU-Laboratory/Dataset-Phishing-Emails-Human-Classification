# Technical validation report

Checks computed by the `validate` stage on the released files. The paper's Technical Validation section is the reference for their interpretation.

## Email corpus and features

- **Stimuli:** 36 HTML emails (18 legitimate; 18 phishing), 12 reciprocal counterpart pairs, unique identifiers.
- **Columns:** 143, matching the feature catalog in names and order (8 study metadata, 4 stimulus-design descriptors, 81 deterministic features, 27 directly coded cues, 23 LLM-assisted HITL semantic descriptors).
- **Emails per topic (phishing/legitimate):** Action required 3/3; Failed login attempts 3/3; Gift card 3/3; Payment required 3/3; Suspicious activity 3/3; Tracking information 3/3.
- **Emails per intended difficulty (phishing/legitimate):** easy 6/9; medium 6/9; hard 6/0.
- **Blank cells:** 70 of 5,148.
- **Constant columns:** 2: `sem_internal_communication_cues_final`, `sem_et_anger_final`.
- **LLM readings of the message-text descriptors:** 2,484 judgments, 808 unanimous and 20 two-to-one provisional labels, 0 without a majority. All readings come from one model, so this is consistency across prompts, not inter-rater reliability.

## Participants and responses

- **Participants:** 541, unique identifiers, 541 with responses; all values within the expected ranges.
- **Psychometric scores:** compared with the source participant table, 0 participants differ.
- **Performance measures:** recomputed from the responses, 0 participants differ from the released values.
- **Responses:** 6,479; confidence from 1 to 7.
- **Topics:** all six appear in the set of 541 participants.
- **Class composition per participant:** 6 phishing / 6 legitimate: 532; 6 phishing / 5 legitimate: 4; 5 phishing / 5 legitimate: 3; 5 phishing / 6 legitimate: 1; 6 phishing / 4 legitimate: 1.
- **Difficulty composition per participant:** 5 easy / 5 medium / 2 hard: 532; 5 easy / 4 medium / 2 hard: 3; 4 easy / 5 medium / 2 hard: 2; 5 easy / 3 medium / 2 hard: 1; 5 easy / 4 medium / 1 hard: 1; 4 easy / 4 medium / 2 hard: 1; 4 easy / 5 medium / 1 hard: 1.
- **Evaluations per email:** 30 to 420 (median 144).
- **Repeated participant--email records:** 0 pairs, 0 additional rows; identical classification and confidence within each pair.
- **Overall accuracy:** 75.5% on all records, 75.5% without the repeats.

### Accuracy by class and intended difficulty

| Class | Intended difficulty | Emails | Evaluations | Accuracy (%) |
|---|---|---:|---:|---:|
| Phishing | Easy | 6 | 1,082 | 89.2 |
| Phishing | Medium | 6 | 1,080 | 76.4 |
| Phishing | Hard | 6 | 1,080 | 59.2 |
| Legitimate | Easy | 9 | 1,619 | 68.9 |
| Legitimate | Medium | 9 | 1,618 | 83.3 |

## Missing observations

Blank values indicate missing, inapplicable or undefined information, not zero.

| Column | Missing cells |
|---|---:|
| `counterpart_email_id` | 12 |
| `sender_link_domain_mismatch` | 2 |
| `url_action_word_present_any` | 2 |
| `url_at_count_max` | 2 |
| `url_dash_count_max` | 2 |
| `url_digit_count_max` | 2 |
| `url_digit_letter_ratio_max` | 2 |
| `url_domain_length_max` | 2 |
| `url_domain_token_mean_chars_max` | 2 |
| `url_entropy_max` | 2 |
| `url_has_domain_dash_any` | 2 |
| `url_hostname_length_max` | 2 |
| `url_is_http_any` | 3 |
| `url_is_https_any` | 3 |
| `url_is_ip_any` | 2 |
| `url_length_max` | 2 |
| `url_length_mean` | 2 |
| `url_longest_hostname_number_max` | 2 |
| `url_longest_hostname_word_max` | 2 |
| `url_mispositioned_tld_any` | 2 |
| `url_nested_link_present_any` | 2 |
| `url_path_length_max` | 2 |
| `url_query_component_count_max` | 2 |
| `url_scheme_unknown_any` | 2 |
| `url_sensitive_word_count_max` | 2 |
| `url_special_count_max` | 2 |
| `url_special_entropy_max` | 2 |
| `url_subdomain_count_max` | 2 |
| `url_underscore_count_max` | 2 |

## Scope

No network requests to email links are made. The code cannot infer MIME, DNS, certificate, WHOIS or live website properties from these HTML stimuli.
