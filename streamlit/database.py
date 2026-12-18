"""MySQL database connectivity and query execution helpers for Cart2Insights."""

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@lru_cache(maxsize=1)
def get_mysql_engine() -> Engine:
    """Create and cache a SQLAlchemy MySQL engine using environment variables."""
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "cart2insights")

    auth = f"{quote_plus(user)}:{quote_plus(password)}" if password else quote_plus(user)
    conn_url = f"mysql+pymysql://{auth}@{host}:{port}/{database}?charset=utf8mb4"
    return create_engine(conn_url, pool_pre_ping=True)


@st.cache_data(ttl=600, show_spinner=False)
def run_query(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Execute a parameterized SQL query against MySQL and return a DataFrame."""
    engine = get_mysql_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})
