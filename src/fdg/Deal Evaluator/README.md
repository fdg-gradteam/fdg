# Deal Evaluator (F6)

كل الملفات في الفولدر ده، ومفيش فولدرات جوّاه.

## الملفات

| الملف | بيعمل إيه |
|---|---|
| `deal_policy.yaml` | حدود الشركة: أقل هامش، أكبر خصم، أطول فترة سداد... |
| `history.csv` | 40 صفقة قديمة تجريبية |
| `policy.py` | بيقرا ملف الحدود |
| `models.py` | شكل الصفقة (العميل، المنتجات، الخصم، السداد) |
| `economics.py` | بيحسب الربح الحقيقي |
| `history.py` | بيقرا الصفقات القديمة ويحسب سجل العميل |
| `anomaly.py` | بيكشف الصفقة الغريبة |
| `evaluator.py` | بيجمع كل الفحوصات ويطلّع التوصية |
| `tool.py` | نفس التقييم بس كـ tool للمستشار |
| `app.py` | صفحة الويب (Streamlit) |
| `test_*.py` | الـ tests (6 ملفات، 34 test) |
| `golden_cases.yaml` + `run_eval.py` | التقييم: 10 حالات ذهبية ومقارنة بـ Isolation Forest |

## التشغيل (من جوه الفولدر)

```bash
pip install -r requirements.txt
python -m pytest            # المطلوب: 34 passed
python run_eval.py          # المطلوب: Golden cases: passed 10 of 10.
streamlit run app.py        # الصفحة
```
