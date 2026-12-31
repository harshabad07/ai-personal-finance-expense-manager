"""Page 5: AI Expense Categorization — NLP Playground, Metrics & Manual Corrections."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="AI Expense Categorization | FinTrack", page_icon="🤖", layout="wide")

from database import db
from ml.categorization import (
    clear_model_cache,
    load_model_metrics,
    predict_categories_batch,
    predict_category,
)
from ml.train_model import train_and_evaluate
from utils.constants import COLORS, EXPENSE_CATEGORIES
from utils.formatting import format_date_display, format_inr, format_pct
from utils.ui import render_kpi_card, render_page_header, require_auth

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "AI Expense Categorization",
    "NLP + TF-IDF classification across 12 expense categories, model benchmarking, confusion matrix & manual overrides.",
)

tab_try, tab_eval, tab_fix = st.tabs([
    "🧪 Live NLP Classifier",
    "📊 Model Comparison & Evaluation",
    "✏️ Review & Correct Categories",
])

with tab_try:
    st.subheader("Test a Transaction Description")
    c_in, c_out = st.columns([1.2, 1.0], gap="large")
    with c_in:
        sample_choice = st.selectbox(
            "Load an example (optional)",
            [
                "— Type your own —",
                "Swiggy food order",
                "Uber ride payment",
                "Amazon headphones purchase",
                "Electricity bill payment",
                "IndiGo flight booking to Goa",
                "Apollo pharmacy vitamin refill",
                "Mutual fund SIP Groww",
                "Coursera data science course",
            ],
        )
        default_desc = "" if sample_choice.startswith("—") else sample_choice
        desc_input = st.text_input("Transaction Description", value=default_desc, placeholder="e.g., Zomato lunch biryani")
        merch_input = st.text_input("Merchant Name (Optional)", placeholder="e.g., Zomato")
        run_pred = st.button("Predict Category", type="primary")

    with c_out:
        if desc_input.strip() or run_pred:
            res = predict_category(desc_input, merch_input)
            if not res["model_available"]:
                st.warning("Trained model not found. Open the Model Comparison tab to train it now.")
            else:
                render_kpi_card(
                    "Predicted Category",
                    res["category"],
                    f"Confidence: {format_pct(res['confidence'] * 100)}",
                    "emerald",
                )
                st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
                st.markdown(f"**Cleaned Text:** `{res['cleaned_text'] or '(empty)'}`")
                st.markdown(f"**Tokens:** {', '.join(f'`{t}`' for t in res['tokens']) if res['tokens'] else '—'}")
                top_df = pd.DataFrame(res["top_3"], columns=["Category", "Probability"])
                top_df["Probability (%)"] = top_df["Probability"] * 100
                fig_top = px.bar(
                    top_df,
                    x="Probability (%)",
                    y="Category",
                    orientation="h",
                    color_discrete_sequence=[COLORS["emerald"]],
                    text=top_df["Probability (%)"].apply(lambda v: f"{v:.1f}%"),
                )
                fig_top.update_layout(
                    height=200,
                    margin=dict(l=10, r=10, t=10, b=10),
                    yaxis=dict(autorange="reversed"),
                    xaxis=dict(range=[0, 105]),
                    plot_bgcolor="#FFFFFF",
                )
                st.plotly_chart(fig_top, use_container_width=True)
        else:
            st.info("Enter any Indian transaction description to inspect NLP preprocessing and top-3 predicted categories.")

with tab_eval:
    metrics = load_model_metrics()
    if not metrics:
        st.warning("No saved evaluation metrics found yet.")
        if st.button("Train & Evaluate All Models Now", type="primary"):
            with st.spinner("Training Logistic Regression, Multinomial Naive Bayes, and Random Forest..."):
                train_and_evaluate()
                clear_model_cache()
            st.success("Training complete!")
            st.rerun()
    else:
        best_name = metrics["best_model"]
        best_m = metrics["leak_free_results"][best_name]
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Selected Best Model", best_name, "Leak-free GroupShuffleSplit", "emerald")
        with k2:
            render_kpi_card("Unseen Accuracy", format_pct(best_m["accuracy"] * 100), f"{metrics['group_split_test_size']:,} unseen test rows", "navy")
        with k3:
            render_kpi_card("Macro F1-Score", format_pct(best_m["f1_macro"] * 100), "Primary selection metric", "navy")
        with k4:
            render_kpi_card("Dataset Size", f"{metrics['total_expense_rows']:,}", f"{metrics['unique_descriptions']} unique descriptions", "amber")

        st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
        st.info(
            "**Data Leakage Prevention:** FinTrack evaluates candidate models using a **GroupShuffleSplit** "
            "on cleaned transaction descriptions (`description` only), guaranteeing **zero identical descriptions** "
            "appear in both train and test sets. Standard stratified 80/20 results (description + merchant) "
            "are also reported below for transparent comparison."
        )

        # Build comparison DataFrame
        lf_rows = []
        for name, m in metrics["leak_free_results"].items():
            lf_rows.append({
                "Model": name,
                "Accuracy (%)": round(m["accuracy"] * 100, 2),
                "Precision Macro (%)": round(m["precision_macro"] * 100, 2),
                "Recall Macro (%)": round(m["recall_macro"] * 100, 2),
                "F1 Macro (%)": round(m["f1_macro"] * 100, 2),
                "F1 Weighted (%)": round(m["f1_weighted"] * 100, 2),
            })
        lf_df = pd.DataFrame(lf_rows).sort_values("F1 Macro (%)", ascending=False)
        st.subheader("Leak-Free Evaluation (Unseen Descriptions Only)")
        st.dataframe(lf_df, use_container_width=True, hide_index=True)

        c_chart, c_cm = st.columns([1.0, 1.15])
        with c_chart:
            melted = lf_df.melt(
                id_vars="Model",
                value_vars=["Accuracy (%)", "Precision Macro (%)", "Recall Macro (%)", "F1 Macro (%)"],
                var_name="Metric",
                value_name="Score",
            )
            fig_cmp = px.bar(
                melted,
                x="Model",
                y="Score",
                color="Metric",
                barmode="group",
                color_discrete_sequence=[COLORS["navy"], COLORS["navy_light"], COLORS["emerald"], COLORS["teal"]],
            )
            fig_cmp.update_layout(
                height=380,
                yaxis=dict(range=[0, 108], title="Score (%)"),
                plot_bgcolor="#FFFFFF",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_cmp, use_container_width=True)

        with c_cm:
            labels = metrics["labels"]
            cm = best_m["confusion_matrix"]
            fig_cm = go.Figure(data=go.Heatmap(
                z=cm,
                x=labels,
                y=labels,
                colorscale=[[0, "#F4F7FA"], [0.5, "#6EE7B7"], [1, "#0F2B46"]],
                text=cm,
                texttemplate="%{text}",
                hovertemplate="Actual: %{y}<br>Predicted: %{x}<br>Count: %{z}<extra></extra>",
            ))
            fig_cm.update_layout(
                title=f"Confusion Matrix — {best_name}",
                height=380,
                xaxis=dict(title="Predicted", tickangle=-35),
                yaxis=dict(title="Actual", autorange="reversed"),
                margin=dict(l=10, r=10, t=40, b=10),
            )
            st.plotly_chart(fig_cm, use_container_width=True)

        with st.expander("View Reference Stratified 80/20 Split & Per-Class Metrics"):
            ref_rows = [
                {
                    "Model": n,
                    "Accuracy (%)": round(m["accuracy"] * 100, 2),
                    "Precision Weighted (%)": round(m["precision_weighted"] * 100, 2),
                    "Recall Weighted (%)": round(m["recall_weighted"] * 100, 2),
                    "F1 Weighted (%)": round(m["f1_weighted"] * 100, 2),
                    "F1 Macro (%)": round(m["f1_macro"] * 100, 2),
                }
                for n, m in metrics["stratified_reference_results"].items()
            ]
            st.dataframe(pd.DataFrame(ref_rows), use_container_width=True, hide_index=True)
            st.markdown(f"**Per-Class Report ({best_name} — Leak-Free Split)**")
            pc_df = pd.DataFrame.from_dict(best_m["per_class"], orient="index").reset_index().rename(columns={"index": "Category"})
            st.dataframe(pc_df, use_container_width=True, hide_index=True)

        if st.button("🔄 Retrain & Re-evaluate Models"):
            with st.spinner("Retraining models on data/transactions.csv..."):
                train_and_evaluate()
                clear_model_cache()
            st.success("Models retrained and cache refreshed!")
            st.rerun()

with tab_fix:
    st.subheader("Bulk Re-categorize & Manual Override")
    exp_df = db.get_transactions_df(user_id=user_id, transaction_types=["Expense"])
    if exp_df.empty:
        st.info("No expense transactions found yet.")
    else:
        st.write(
            "Compare your saved categories with the AI model's suggestions below, "
            "or manually correct any misclassified expense directly in SQLite."
        )
        sample_df = exp_df.head(50).copy()
        preds = predict_categories_batch(
            sample_df["description"].tolist(),
            sample_df["merchant"].tolist(),
        )
        sample_df["AI Suggested"] = [p["category"] for p in preds]
        sample_df["Confidence"] = [f"{p['confidence']*100:.1f}%" for p in preds]
        sample_df["Match"] = sample_df["category"] == sample_df["AI Suggested"]

        mismatches = sample_df[~sample_df["Match"]]
        st.caption(f"Checked your 50 most recent expenses: **{len(mismatches)}** differ from the model suggestion.")

        disp = sample_df.copy()
        disp["Date"] = disp["date"].apply(format_date_display)
        disp["Amount"] = disp["amount"].apply(format_inr)
        st.dataframe(
            disp[["transaction_id", "Date", "description", "Amount", "category", "AI Suggested", "Confidence", "Match"]].rename(
                columns={"transaction_id": "ID", "description": "Description", "category": "Saved Category"}
            ),
            use_container_width=True,
            hide_index=True,
            height=300,
        )

        st.markdown("#### Manual Category Correction")
        opts = {
            f"#{int(r.transaction_id)} | {r.date} | {r.description[:40]} (current: {r.category})": int(r.transaction_id)
            for r in sample_df.itertuples()
        }
        sel_lbl = st.selectbox("Select transaction to override", list(opts.keys()))
        sel_tx_id = opts[sel_lbl]
        cur_row = sample_df[sample_df["transaction_id"] == sel_tx_id].iloc[0]
        c_cat, c_btn = st.columns([2, 1])
        with c_cat:
            default_cat = cur_row["AI Suggested"] if cur_row["AI Suggested"] in EXPENSE_CATEGORIES else cur_row["category"]
            new_cat = st.selectbox(
                "Corrected Category",
                EXPENSE_CATEGORIES,
                index=EXPENSE_CATEGORIES.index(default_cat) if default_cat in EXPENSE_CATEGORIES else 0,
            )
        with c_btn:
            st.write("")
            st.write("")
            if st.button("Update Category", type="primary", use_container_width=True):
                if db.update_transaction_category(user_id, sel_tx_id, new_cat):
                    st.success(f"Updated transaction #{sel_tx_id} → **{new_cat}**.")
                    st.rerun()
