# Official sources for `rules/tax_rules.yaml`

Every rule in the rules file must point to one row here (by `source_id`).
Only **official** rows may make a rule `confirmed`. Secondary rows are for
cross-checking and finding the text, never as the source of a number.

Put each PDF in this folder with the exact file name below, then run
`uv run python scripts/hash_sources.py` to (re)write `sources.lock.yaml`.

## Official (primary)

| source_id | What | Published in | Date | Where to get it | Local file |
|---|---|---|---|---|---|
| `LAW-6-2025` | قانون رقم 6 لسنة 2025 بشأن بعض الحوافز والتيسيرات الضريبية للمشروعات التي لا يتجاوز حجم أعمالها السنوي عشرين مليون جنيه | الجريدة الرسمية، العدد 6 مكرر (و)، ص 8–13 | 2025-02-12 (ساري 2025-03-01) | https://fra.gov.eg/wp-content/uploads/2025/05/alamiria_2025_6.pdf | `law_6_2025_gazette.pdf` |
| `MOF-DECREE-420-2025` | قرار وزير المالية رقم 420 لسنة 2025 (النموذج 1/10 للانضمام، و1/11 للعدول، والنموذج 20 للإقرار) | الوقائع المصرية، العدد 237 تابع (د) | 2025-10-23 | https://dspace.id.com.eg/bitstreams/77773889-c393-4543-9422-a32953d4228c/download | `mof_decree_420_2025.pdf` |
| `LAW-7-2024` | قانون رقم 7 لسنة 2024 بتعديل المادتين 8 و13 بند 1 من قانون الضريبة على الدخل | الجريدة الرسمية، العدد 7 مكرر (أ)، ص 3–4 | 2024-02-21 | نص القانون كامل: https://alberonsy.com/?p=4703 (Ctrl+P ثم Save as PDF). وPDF الجريدة: https://dspace.id.com.eg/items/d06d757b-f011-40df-a5fd-b56d356f82e4/full (Request a copy على `Law.No.7-2024-AR.pdf`) | `law_7_2024_gazette.pdf` |
| `LAW-91-2005` | قانون الضريبة على الدخل رقم 91 لسنة 2005 (المادة 49: سعر الشركات، آخر تعديل بالقانون 96 لسنة 2015) | نص مجمّع لحد القانون 16 لسنة 2020 (WIPO Lex) | — | https://www.wipo.int/wipolex/es/text/578784 (Ctrl+P ثم Save as PDF) | `law_91_2005_consolidated.pdf` |
| `LAW-151-2026` | قانون رقم 151 لسنة 2026 بتعديل بعض أحكام قانون الضريبة على الدخل | الجريدة الرسمية، العدد 30 مكرر (أ)، ص 10–19 (ساري 2026-07-29) | 2026-07-28 | النص الكامل: https://lawyeregypt.net/?p=39585 (Ctrl+P ثم Save as PDF). ونسخة الجريدة غالبًا على موقع المصلحة جنب القوانين 149–154 (مثلًا https://eta.gov.eg/sites/default/files/2026-08/law.no_.150.of_.2026.pdf) | `law_151_2026.pdf` |

### Notes on the files we actually have
- `law_6_2025_gazette.pdf`: صورة من الجريدة فيها نص قانون 6 كامل (ص 8–12). **النسخة الأولى كانت بايظة** (آخرها صفحة HTML لزقت فيها وقت التحميل)، فنزّلي نسخة نضيفة قبل `hash_sources.py`.
- `law_7_2024_gazette.pdf`: نسخة من نص القانون منشورة على alberonsy.com (3 صفحات)، وهي بتذكر الجريدة العدد 7 مكرر (أ). ولو وصلك PDF الجريدة من dspace، استبدليها بيه.
- `mof_decree_420_2025.pdf`: نشرة مركز المعلومات (id.com.eg) للربع الرابع 2025. القرار 420 في ص 4–5، منقول من الوقائع المصرية العدد 237 تابع (د).
- `law_91_2005_consolidated.pdf`: صفحة WIPO محفوظة PDF (صور من غير نص). المادة 49 منقولة في `t1_findings.md`.

## Secondary (cross-check only)

| source_id | What | Where | Local file |
|---|---|---|---|
| `ANDERSEN-LAW6-EN` | ترجمة Andersen الإنجليزية لقانون 6 | https://eg.andersen.com/translation-of-law-no-6-of-2025/ | `law_6_2025_andersen_en.pdf` |
| `PWC-PACKAGE2-2026` | ملخص PwC للحزمة الضريبية التانية (القوانين 148–154 لسنة 2026) | https://www.pwc.com/m1/en/tax/documents/2026/egypt-second-tax-facilitation-package.pdf | `pwc_second_package_2026.pdf` |

## Not needed for F1

تعليمات المصلحة رقم 17 و25 لسنة 2025 بتشرح القانون 5 (توفيق أوضاع غير
المسجلين) والمادة 45 مكرر من القانون 7 لسنة 2025 (حد أقصى لمقابل التأخير).
مفيهاش أي رقم بنحسب بيه في F1، فمش هنعتمد عليها كمصدر.
