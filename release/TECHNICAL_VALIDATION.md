# Technical validation report

This document reports only checks supported by the distributed files and code.

- **Stimuli:** 36 HTML emails (18 genuine; 18 phishing).
- **Feature matrix:** 36 rows, 142 columns, one Excel worksheet.
- **Methods:** 81 deterministic features; 54 HITL-method features; 7 study metadata fields.
- **Email identifiers:** unique; 12 reciprocal counterpart pairs.
- **Schema:** CSV/XLSX headers match the machine-readable feature catalog exactly.
- **Constant columns in this sample:** 3: `sem_internal_communication_cues_final`, `sem_pp_social_proof_final`, `sem_et_anger_final`.
- **Identical value-pattern groups in this sample:** 2. This is not evidence of conceptual equivalence.
- **Recorded contextual judgments:** 2484 individual votes; 808 unanimous final categories, 20 two-of-three, 0 without a majority.
- **Independence caveat:** all three recorded annotation readings came from the same assistant. No inter-human agreement statistics can be supported by these records.
- **Unified HITL method (54 fields):** the code implements model candidates, independent human ratings, and consensus in one shared review workflow.
- **Evidence availability:** the included archive has model readings for 23 feature dimensions. A complete 1,944-slot independent human review and reconciliation record is not bundled.
- **Human review status:** no complete independently double-reviewed, consensus-adjudicated 54-field dataset is claimed; no kappa value can be inferred.
- **Behavioral response data:** not included; email `id` provides the future relationship key.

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

## Reproduction and scope

Run `python -m unittest discover -s tests -v`, then execute the command in the top-level README.
No network requests to email links are made. The code cannot infer MIME, DNS, certificate, WHOIS or live website properties from these HTML stimuli.
The optional OpenAI API path has an interface-level mocked test, but no live API execution is claimed.
Source mode imports baseline feature values for comparison; it does not execute the model or human validation stages.

## Sample-dependent equal-value groups

- `sem_internal_communication_cues_final`, `sem_pp_social_proof_final`, `sem_et_anger_final`
- `sem_pp_commitment_consistency_final`, `sem_pp_liking_final`, `sem_pp_scarcity_final`
