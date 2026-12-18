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


THEME_DISCRETE = ["#b83e48", "#26201e", "#d46a73", "#6b625f", "#e5a3a8"]
THEME_CONTINUOUS = ["#f5e4e6", "#df8c93", "#b83e48", "#7d232b", "#26201e"]


def style_plotly_fig(fig):
    """Apply the Charcoal (#26201e) & Crimson (#b83e48) visual theme to a Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        font=dict(color="#26201e"),
        title_font=dict(color="#26201e", size=16),
        xaxis=dict(gridcolor="#ede9e7", zerolinecolor="#ded8d5"),
        yaxis=dict(gridcolor="#ede9e7", zerolinecolor="#ded8d5"),
        hoverlabel=dict(bgcolor="#26201e", font_color="#ffffff", bordercolor="#b83e48"),
    )
    return fig


ICON_SPECS: dict[str, tuple[str, str, str]] = {
    "revenue": (
        "#f9e6e8",
        "#b83e48",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/></svg>',
    ),
    "orders": (
        "#efecea",
        "#26201e",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M8 7h8"/><path d="M8 11h8"/><path d="M8 15h5"/></svg>',
    ),
    "customers": (
        "#ebe7e5",
        "#4a4340",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    ),
    "aov": (
        "#faece6",
        "#b4533c",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/></svg>',
    ),
    "sellers": (
        "#f3eaee",
        "#7d232b",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2v0a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12v0a2 2 0 0 1-2-2V7"/></svg>',
    ),
    "rating": (
        "#f9eedc",
        "#9e5a16",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
    ),
    "delivered": (
        "#efecea",
        "#26201e",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16.5 9.4 7.55 4.24"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.29 7 12 12 20.71 7"/><line x1="12" y1="22" x2="12" y2="12"/></svg>',
    ),
    "delivery_time": (
        "#faece6",
        "#b4533c",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg>',
    ),
    "on_time": (
        "#e7f2ec",
        "#2e6f4e",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
    ),
    "delayed": (
        "#f9e6e8",
        "#b83e48",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    ),
}


def render_kpi_card(label: str, value: str, icon_key: str) -> None:
    """Render an elevated KPI card with a clean vector SVG icon badge, label, and bold value."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    badge_bg, icon_color, svg_markup = ICON_SPECS.get(icon_key, ICON_SPECS["orders"])
    st.markdown(
        f"""
        <div style="
            background: #ffffff;
            border: 1px solid #e6e0dd;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 2px 8px rgba(38, 32, 30, 0.04);
            margin-bottom: 8px;
        ">
            <div style="display: flex; align-items: center; gap: 11px; margin-bottom: 10px;">
                <span style="
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    width: 36px;
                    height: 36px;
                    border-radius: 10px;
                    background: {badge_bg};
                    color: {icon_color};
                ">{svg_markup}</span>
                <span style="
                    color: #6b625f;
                    font-size: 0.92rem;
                    font-weight: 500;
                ">{safe_label}</span>
            </div>
            <div style="
                color: #26201e;
                font-size: 1.78rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                line-height: 1.2;
            ">{safe_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(title: str, observation: str, interpretation: str, impact: str) -> None:
    """Render a Charcoal & Crimson themed Observation -> Interpretation -> Business Impact card."""
    safe_title = html.escape(title)
    safe_obs = html.escape(observation)
    safe_int = html.escape(interpretation)
    safe_imp = html.escape(impact)
    st.markdown(
        f"""
        <div style="
            background: #ffffff;
            border: 1px solid #e6e0dd;
            border-left: 4px solid #b83e48;
            border-radius: 12px;
            padding: 16px 20px;
            box-shadow: 0 2px 8px rgba(38, 32, 30, 0.04);
            margin-bottom: 12px;
        ">
            <div style="color: #26201e; font-size: 1.02rem; font-weight: 700; margin-bottom: 8px;">{safe_title}</div>
            <div style="color: #4a4340; font-size: 0.93rem; line-height: 1.55;">
                <div><strong style="color: #26201e;">Observation:</strong> {safe_obs}</div>
                <div><strong style="color: #26201e;">Interpretation:</strong> {safe_int}</div>
                <div><strong style="color: #b83e48;">Business Impact:</strong> {safe_imp}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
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
