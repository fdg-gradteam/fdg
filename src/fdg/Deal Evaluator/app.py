"""Deal Evaluator page: check a sales deal before approving it."""

from datetime import date

import pandas as pd
import streamlit as st
from evaluator import evaluate_deal
from history import HistoryFileError, demo_history_csv, load_deal_history
from models import Deal
from policy import load_policy
from pydantic import ValidationError

st.set_page_config(page_title="تقييم صفقة", page_icon="🤝", layout="wide")
st.markdown(
    "<style>html, body, [class*='css'] {direction: rtl; text-align: right;}</style>",
    unsafe_allow_html=True,
)

st.title("تقييم صفقة قبل الموافقة")
st.caption("الأسعار من غير ضريبة القيمة المضافة. FDG بيدي توصية، والقرار ليك.")

col1, col2, col3 = st.columns(3)
customer = col1.text_input("العميل", "Nile Foods")
deal_date = col2.date_input("تاريخ الصفقة", date.today())
payment_days = col3.number_input("فترة السداد (يوم)", 0, 365, 30)

col4, col5 = st.columns(2)
freight = col4.text_input("الشحن (جنيه)", "0")
other = col5.text_input("تكاليف خدمة تانية: تركيب، تغليف خاص (جنيه)", "0")

st.subheader("المنتجات")
lines = st.data_editor(
    pd.DataFrame(
        [
            {
                "product": "Oil 1L",
                "quantity": "600",
                "unit_list_price": "100",
                "discount_pct": "5",
                "unit_cost": "70",
            }
        ]
    ),
    column_config={
        "product": "المنتج",
        "quantity": "الكمية",
        "unit_list_price": "سعر القايمة للوحدة",
        "discount_pct": "الخصم %",
        "unit_cost": "تكلفة الوحدة",
    },
    num_rows="dynamic",
    hide_index=True,
)

source = st.radio("الصفقات القديمة", ["بيانات تجريبية", "ارفع CSV", "من غير"], horizontal=True)
history_text = None
if source == "بيانات تجريبية":
    history_text = demo_history_csv()
elif source == "ارفع CSV":
    uploaded = st.file_uploader("ملف CSV بالصفقات القديمة", type=["csv"])
    history_text = uploaded.getvalue().decode("utf-8-sig") if uploaded else None

if st.button("قيّم الصفقة", type="primary"):
    try:
        deal = Deal.model_validate(
            {
                "deal_id": "UI-1",
                "customer": customer,
                "deal_date": deal_date,
                "lines": lines.dropna(how="all").astype(str).to_dict("records"),
                "freight_cost": freight,
                "other_cost_to_serve": other,
                "payment_days": int(payment_days),
            }
        )
        history = load_deal_history(history_text) if history_text else None
    except ValidationError as e:
        first = e.errors()[0]
        st.error(f"البيانات فيها مشكلة في {'.'.join(map(str, first['loc']))}: {first['msg']}")
        st.stop()
    except HistoryFileError as e:
        st.error(f"ملف الصفقات القديمة فيه مشكلة: {e}")
        st.stop()

    report = evaluate_deal(deal, load_policy(), history)
    show = {"approve": st.success, "review": st.warning, "reject": st.error}[report.verdict]
    show(f"التوصية: {report.verdict_ar}")

    e = report.economics
    m1, m2, m3 = st.columns(3)
    m1.metric("صافي الإيراد", f"{e.net_revenue:,} جنيه")
    m2.metric("الربح الحقيقي", f"{e.pocket_margin:,} جنيه")
    m3.metric(
        "هامش الربح الحقيقي", "-" if e.pocket_margin_pct is None else f"{e.pocket_margin_pct}%"
    )

    st.subheader("من سعر القايمة للربح الحقيقي")
    st.dataframe(
        pd.DataFrame([{"البند": s.label, "المبلغ (جنيه)": f"{s.amount:,}"} for s in e.waterfall()]),
        hide_index=True,
    )

    st.subheader("الملاحظات")
    if not report.flags:
        st.write("مفيش ملاحظات.")
    for f in report.flags:
        icon = {"reject": "⛔", "review": "⚠️", "info": "ℹ️"}[f.severity]
        st.write(f"{icon} {f.message}" + (f" (`{f.rule_id}`)" if f.rule_id else ""))
    for w in report.policy_warnings:
        st.caption(w)
