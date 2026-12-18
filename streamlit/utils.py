"""Formatting, statistical testing, and insight helpers for Cart2Insights."""

import html
import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats


DEFAULT_BRL_TO_INR = 16.0


def currency_symbol(currency: str) -> str:
    """Return currency symbol for BRL or INR."""
    return "₹" if currency == "INR" else "R$"


def convert_amount(value: float, currency: str = "BRL", rate: float = DEFAULT_BRL_TO_INR) -> float:
    """Convert a BRL monetary amount into the active display currency."""
    return float(value) * (rate if currency == "INR" else 1.0)


def format_currency(value: float, currency: str = "BRL", rate: float = DEFAULT_BRL_TO_INR) -> str:
    """Format a BRL monetary value in either BRL (R$) or INR (₹)."""
    converted = convert_amount(value, currency=currency, rate=rate)
    return f"{currency_symbol(currency)} {converted:,.2f}"


def convert_currency_df(
    df: pd.DataFrame,
    cols: list[str],
    currency: str = "BRL",
    rate: float = DEFAULT_BRL_TO_INR,
) -> pd.DataFrame:
    """Return a copy of df with specified BRL monetary columns converted to the active currency."""
    out = df.copy()
    if currency == "INR":
        for col in cols:
            if col in out.columns:
                out[col] = (pd.to_numeric(out[col], errors="coerce") * rate).round(2)
    return out


def format_int(value: float | int) -> str:
    """Format an integer with thousand separators."""
    return f"{int(value):,}"


def render_kpi_card(
    label: str,
    value: str,
    icon: str,
    badge_bg: str,
) -> None:
    """Render an elevated KPI card with a soft-tinted icon badge, label, and bold value."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    st.markdown(
        f"""
        <div style="
            background: #ffffff;
            border: 1px solid #e6e8ec;
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            margin-bottom: 12px;
        ">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
                <span style="
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    width: 38px;
                    height: 38px;
                    border-radius: 10px;
                    background: {badge_bg};
                    font-size: 19px;
                    line-height: 1;
                ">{icon}</span>
                <span style="
                    color: #5b6270;
                    font-size: 0.95rem;
                    font-weight: 500;
                ">{safe_label}</span>
            </div>
            <div style="
                color: #1f2937;
                font-size: 1.85rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                line-height: 1.2;
            ">{safe_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(title: str, observation: str, interpretation: str, impact: str) -> None:
    """Render a structured Observation -> Interpretation -> Business Impact insight block."""
    st.markdown(
        f"""
        **{title}**
        - **Observation:** {observation}
        - **Interpretation:** {interpretation}
        - **Business Impact:** {impact}
        """
    )


def run_delivery_ttest(df: pd.DataFrame) -> dict | None:
    """Run Welch's independent two-sample T-test comparing Delayed vs On-Time review scores."""
    sub = df[df["delivery_status"].isin(["On Time", "Delayed"]) & df["review_score"].notna()]
    on_time = sub.loc[sub["delivery_status"] == "On Time", "review_score"]
    delayed = sub.loc[sub["delivery_status"] == "Delayed", "review_score"]
    if len(on_time) < 2 or len(delayed) < 2:
        return None
    t_stat, p_val = stats.ttest_ind(delayed, on_time, equal_var=False, alternative="less")
    return {
        "n_on_time": len(on_time),
        "mean_on_time": float(on_time.mean()),
        "n_delayed": len(delayed),
        "mean_delayed": float(delayed.mean()),
        "t_stat": float(t_stat),
        "p_val": float(p_val),
    }


def run_category_anova(df: pd.DataFrame, min_group_size: int = 30) -> dict | None:
    """Run One-Way ANOVA comparing total order value across product categories."""
    sub = df[df["primary_category"].notna() & df["total_order_value"].notna()]
    counts = sub["primary_category"].value_counts()
    valid = counts[counts >= min_group_size].index
    if len(valid) < 2:
        return None
    sub_valid = sub[sub["primary_category"].isin(valid)]
    groups = [g["total_order_value"].values for _, g in sub_valid.groupby("primary_category")]
    f_stat, p_val = stats.f_oneway(*groups)
    grand_mean = sub_valid["total_order_value"].mean()
    ss_between = sum(len(g) * (g.mean() - grand_mean) ** 2 for g in groups)
    ss_total = ((sub_valid["total_order_value"] - grand_mean) ** 2).sum()
    eta_sq = float(ss_between / ss_total) if ss_total > 0 else 0.0
    return {
        "num_categories": len(valid),
        "n_orders": len(sub_valid),
        "f_stat": float(f_stat),
        "p_val": float(p_val),
        "eta_sq": eta_sq,
    }


def run_payment_chi_square(pay_df: pd.DataFrame) -> dict | None:
    """Run Chi-Square Test of Independence between payment_type and grouped order_status."""
    if pay_df.empty or pay_df["payment_type"].nunique() < 2:
        return None
    df = pay_df.copy()
    df["status_group"] = np.where(
        df["order_status"].isin(["delivered", "canceled"]),
        df["order_status"],
        "other_non_delivered",
    )
    ct = pd.crosstab(df["payment_type"], df["status_group"])
    if ct.shape[0] < 2 or ct.shape[1] < 2:
        return None
    chi2, p_val, dof, exp = stats.chi2_contingency(ct)
    n_obs = ct.to_numpy().sum()
    min_dim = min(ct.shape) - 1
    cramers_v = float(np.sqrt(chi2 / (n_obs * min_dim))) if n_obs * min_dim > 0 else 0.0
    pct_df = (pd.crosstab(df["payment_type"], df["status_group"], normalize="index") * 100).round(2)
    return {
        "chi2": float(chi2),
        "dof": int(dof),
        "p_val": float(p_val),
        "cramers_v": cramers_v,
        "min_expected": float(exp.min()),
        "row_pct": pct_df,
    }
