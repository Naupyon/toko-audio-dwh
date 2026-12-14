import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Muat environment variables dari .env (untuk lokal)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="Toko Audio DWH - Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

def _has_secrets_file() -> bool:
    """Cek keberadaan secrets.toml agar st.secrets tidak memunculkan banner error di UI."""
    candidates = [
        BASE_DIR / ".streamlit" / "secrets.toml",
        Path.home() / ".streamlit" / "secrets.toml",
    ]
    return any(p.exists() for p in candidates)


def get_config(key: str, default: str = "") -> str:
    """Ambil konfigurasi dari environment (.env) atau st.secrets (jika secrets.toml ada)."""
    env_val = os.getenv(key)
    if env_val:
        return env_val
    if _has_secrets_file():
        try:
            if key in st.secrets:
                return str(st.secrets[key])
        except Exception:
            pass
    return default


@st.cache_resource
def get_engine():
    database_url = get_config("DATABASE_URL")
    if database_url:
        return create_engine(database_url)

    host = get_config("POSTGRES_HOST", "localhost")
    port = get_config("POSTGRES_PORT", "5433")
    db = get_config("POSTGRES_DB", "toko_audio_db")
    user = get_config("POSTGRES_USER", "admin_audio")
    password = get_config("POSTGRES_PASSWORD", "audio_secret_123")
    url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"
    return create_engine(url, connect_args={"connect_timeout": 5})


@st.cache_data(ttl=300)
def load_dwh_data():
    engine = get_engine()
    sales_query = """
        SELECT
            fs.sales_key,
            fs.order_number,
            dd.full_date,
            dd.year_num,
            dd.month_num,
            dd.month_name,
            TO_CHAR(dd.full_date, 'YYYY-MM') AS year_month,
            ds.store_code,
            ds.store_name,
            ds.city AS store_city,
            ds.channel_type,
            dc.customer_code,
            dc.full_name AS customer_name,
            dc.segment AS customer_segment,
            dp.sku,
            dp.product_name,
            dp.category_name,
            dp.brand_name,
            dp.supplier_name,
            fs.order_status,
            fs.payment_method,
            fs.quantity,
            fs.unit_price_idr,
            fs.discount_idr,
            fs.gross_revenue_idr,
            fs.net_revenue_idr,
            fs.total_cost_idr,
            fs.gross_margin_idr,
            fs.usd_to_idr_rate
        FROM dwh.fact_sales fs
        JOIN dwh.dim_date dd ON fs.date_key = dd.date_key
        JOIN dwh.dim_store ds ON fs.store_key = ds.store_key
        JOIN dwh.dim_customer dc ON fs.customer_key = dc.customer_key
        JOIN dwh.dim_product dp ON fs.product_key = dp.product_key
        ORDER BY dd.full_date DESC, fs.sales_key DESC;
    """
    target_query = """
        SELECT
            ft.year_month,
            ds.store_name,
            ds.channel_type,
            ft.category_name,
            ft.target_revenue_idr
        FROM dwh.fact_sales_target ft
        JOIN dwh.dim_store ds ON ft.store_key = ds.store_key;
    """
    sales_df = pd.read_sql_query(sales_query, engine)
    target_df = pd.read_sql_query(target_query, engine)
    sales_df["full_date"] = pd.to_datetime(sales_df["full_date"])
    return sales_df, target_df


@st.cache_data
def load_demo_fallback():
    """Data demo cadangan jika Streamlit Cloud belum terhubung ke PostgreSQL publik."""
    demo_sales = pd.DataFrame(
        [
            ("ORD-2026-0001", "2026-09-05", "Nada Audio Flagship Senayan", "Offline Store", "Andi Pratama", "Audiophile", "Sennheiser HD 600 Open-Back", "Headphone", "Sennheiser", 1, 6200000, 2120000, "Completed"),
            ("ORD-2026-0002", "2026-09-12", "Nada Audio Dago", "Offline Store", "Budi Santoso", "Studio Pro", "Audio-Technica ATH-M50x", "Headphone", "Audio-Technica", 2, 4700000, 1400000, "Completed"),
            ("ORD-2026-0003", "2026-09-18", "Tokopedia Official Store", "Marketplace", "Citra Lestari", "Regular", "Moondrop Aria 2 IEM", "IEM (In-Ear Monitor)", "Moondrop", 1, 1300000, 468000, "Completed"),
            ("ORD-2026-0004", "2026-10-02", "Nada Audio Official Web", "E-Commerce", "Dimas Wijaya", "Audiophile", "Sony WH-1000XM5 Wireless", "Headphone", "Sony", 1, 5349000, 1249000, "Completed"),
            ("ORD-2026-0006", "2026-10-25", "Nada Audio Dago", "Offline Store", "Fajar Nugroho", "Studio Pro", "Shure SM7B Dynamic Vocal Mic", "Microphone & Audio Interface", "Shure", 1, 6250000, 1770000, "Completed"),
            ("ORD-2026-0008", "2026-11-11", "Nada Audio Official Web", "E-Commerce", "Hendra Kusuma", "Audiophile", "JBL 305P MkII Studio Monitor (Pair)", "Speaker", "JBL", 1, 4550000, 1190000, "Completed"),
            ("ORD-2026-0011", "2026-12-06", "Nada Audio Flagship Senayan", "Offline Store", "Dimas Wijaya", "Audiophile", "FiiO K7 Desktop DAC/Amp", "DAC & Amplifier", "FiiO", 1, 3290000, 1130000, "Completed"),
        ],
        columns=[
            "order_number", "full_date", "store_name", "channel_type", "customer_name",
            "customer_segment", "product_name", "category_name", "brand_name",
            "quantity", "net_revenue_idr", "gross_margin_idr", "order_status",
        ],
    )
    demo_sales["full_date"] = pd.to_datetime(demo_sales["full_date"])
    demo_sales["year_month"] = demo_sales["full_date"].dt.strftime("%Y-%m")
    demo_sales["usd_to_idr_rate"] = 16000.0

    targets_path = BASE_DIR / "data" / "raw" / "sales_targets.csv"
    if targets_path.exists():
        demo_target = pd.read_csv(targets_path)
    else:
        demo_target = pd.DataFrame(columns=["year_month", "category_name", "target_revenue_idr"])
    return demo_sales, demo_target


def format_idr(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


# ==================== HEADER, TEMA & BANNER DINAMIS ====================
if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Ringkasan"

PAGE_META = {
    "Ringkasan": ("ANALISIS", "Ringkasan Penjualan", "Omzet, margin keuntungan, top brand, dan kontribusi channel toko audio."),
    "Tren Penjualan": ("ANALISIS", "Tren Penjualan Bulanan", "Pergerakan Net Revenue, Gross Margin, dan total unit terjual dari waktu ke waktu."),
    "Target vs Realisasi": ("ANALISIS", "Target vs Realisasi Penjualan", "Perbandingan pencapaian omzet aktual terhadap target bulanan per kategori audio."),
    "Performa Channel": ("ANALISIS", "Performa Channel & Toko", "Evaluasi kontribusi cabang fisik, e-commerce, marketplace, dan segmen pelanggan."),
    "Kualitas Data": ("DATA", "Kualitas Data Warehouse", "Pemeriksaan kelengkapan kolom, nilai kosong, dan jumlah baris pada skema dwh."),
    "Unduh Data": ("DATA", "Unduh Data Transaksi", "Eksplorasi tabel fakta penjualan terfilter dan ekspor data ke format CSV."),
    "Tentang": ("DATA", "Tentang Dashboard Ini", "Sumber data, cara data mengalir dari sumber ke dashboard, dan arti istilah yang dipakai."),
}
page_group, page_title, page_sub = PAGE_META.get(
    st.session_state["active_page"], PAGE_META["Ringkasan"]
)

top_left, top_right = st.columns([6, 1.3], vertical_alignment="center")
with top_left:
    st.caption("PT Nada Nusantara Audio — Data Warehouse")
with top_right:
    is_dark = st.toggle("Dark Mode", value=False, key="ui_dark_mode")

if is_dark:
    bg_app = "#0b1324"
    bg_sidebar = "#111c33"
    bg_card = "#15223d"
    border_card = "#263a5e"
    text_color = "#e2e8f0"
    accent_color = "#38bdf8"
    header_bg = "rgba(11, 19, 36, 0.88)"
    plotly_template = "plotly_dark"
    banner_grad = "linear-gradient(90deg, #0f172a 0%, #1e3a8a 60%, #2563eb 100%)"
    callout_bg = "rgba(37, 99, 235, 0.14)"
    callout_border = "#38bdf8"
else:
    bg_app = "#eaf2fb"
    bg_sidebar = "#dce8f7"
    bg_card = "#f5f9ff"
    border_card = "#c3d7ef"
    text_color = "#0f172a"
    accent_color = "#2563eb"
    header_bg = "rgba(234, 242, 251, 0.88)"
    plotly_template = "plotly_white"
    banner_grad = "linear-gradient(90deg, #1e3a8a 0%, #2563eb 65%, #3b82f6 100%)"
    callout_bg = "rgba(37, 99, 235, 0.08)"
    callout_border = "#2563eb"

st.markdown(
    f"""
    <div style="background:{banner_grad}; padding:1.35rem 1.75rem; border-radius:0.85rem; margin-bottom:1.1rem;">
        <div style="font-size:0.75rem; font-weight:700; letter-spacing:0.08em; color:#bfdbfe; margin-bottom:0.2rem;">{page_group}</div>
        <div style="font-size:1.65rem; font-weight:700; color:#ffffff; margin-bottom:0.2rem;">{page_title}</div>
        <div style="font-size:0.95rem; color:#e0f2fe;">{page_sub}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <style>
        .block-container {{ padding-top: 1.5rem; padding-bottom: 2rem; }}
        .stApp {{ background-color: {bg_app}; color: {text_color}; }}
        header[data-testid="stHeader"] {{ background-color: {header_bg}; }}
        section[data-testid="stSidebar"] {{
            background-color: {bg_sidebar};
            border-right: 1px solid {border_card};
        }}
        section[data-testid="stSidebar"] * {{ color: {text_color}; }}
        div[data-testid="stMetric"] {{
            background-color: {bg_card};
            border: 1px solid {border_card};
            border-left: 4px solid {callout_border};
            padding: 0.85rem 1rem;
            border-radius: 0.65rem;
        }}
        div[data-testid="stMetricLabel"] p {{ font-size: 0.85rem; color: {text_color}; opacity: 0.8; }}
        div[data-testid="stMetricValue"] {{ color: {text_color}; font-size: 1.45rem !important; }}
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {bg_card};
            border-color: {border_card} !important;
            border-radius: 0.75rem;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {accent_color} !important;
            border-bottom-color: {accent_color} !important;
        }}
        .nav-section-label {{
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: {accent_color};
            opacity: 0.85;
            margin: 0.75rem 0 0.35rem 0.25rem;
        }}
        section[data-testid="stSidebar"] button[kind="primary"] {{
            background-color: rgba(37, 99, 235, 0.14) !important;
            color: {text_color} !important;
            border: 1px solid rgba(37, 99, 235, 0.28) !important;
            border-radius: 0.55rem !important;
            justify-content: flex-start !important;
            font-weight: 600 !important;
            padding-left: 0.85rem !important;
        }}
        section[data-testid="stSidebar"] button[kind="secondary"] {{
            background-color: transparent !important;
            color: {text_color} !important;
            border: none !important;
            border-radius: 0.55rem !important;
            justify-content: flex-start !important;
            font-weight: 400 !important;
            padding-left: 0.85rem !important;
        }}
        section[data-testid="stSidebar"] button[kind="secondary"]:hover {{
            background-color: rgba(128, 128, 128, 0.10) !important;
        }}
        h1, h2, h3, h4, p, label, span {{ color: {text_color}; }}
    </style>
    """,
    unsafe_allow_html=True,
)

is_demo = False
try:
    sales_df, target_df = load_dwh_data()
    st.caption("Terhubung langsung ke PostgreSQL Data Warehouse (`schema: dwh` Star Schema)")
except Exception as exc:
    is_demo = True
    sales_df, target_df = load_demo_fallback()
    st.warning(
        "Mode Demo Aktif (database PostgreSQL tidak terjangkau dari host ini). "
        "Pastikan Docker PostgreSQL menyala & `python etl\\run_etl.py` sudah dijalankan (jika lokal), "
        "atau tambahkan `DATABASE_URL` pada **App Settings → Secrets** di Streamlit Community Cloud."
    )
    with st.expander("Lihat detail error koneksi PostgreSQL"):
        st.code(str(exc))

if sales_df.empty:
    st.warning("Tabel `dwh.fact_sales` masih kosong. Jalankan `python etl\\run_etl.py` terlebih dahulu.")
    st.stop()

# ==================== NAVIGASI SIDEBAR (ATM) & FILTER ====================
if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Ringkasan"

def _nav_button(label: str, icon: str, key: str) -> None:
    is_active = st.session_state["active_page"] == label
    if st.sidebar.button(
        label,
        icon=icon,
        key=f"nav_{key}",
        use_container_width=True,
        type="primary" if is_active else "secondary",
    ):
        st.session_state["active_page"] = label
        st.rerun()

st.sidebar.markdown('<div class="nav-section-label">ANALISIS</div>', unsafe_allow_html=True)
ANALISIS_ITEMS = [
    ("Ringkasan", ":material/grid_view:"),
    ("Tren Penjualan", ":material/trending_up:"),
    ("Target vs Realisasi", ":material/track_changes:"),
    ("Performa Channel", ":material/storefront:"),
]
for idx, (item, icon) in enumerate(ANALISIS_ITEMS):
    _nav_button(item, icon, f"a_{idx}")

st.sidebar.markdown('<div class="nav-section-label">DATA</div>', unsafe_allow_html=True)
DATA_ITEMS = [
    ("Kualitas Data", ":material/fact_check:"),
    ("Unduh Data", ":material/download:"),
    ("Tentang", ":material/info:"),
]
for idx, (item, icon) in enumerate(DATA_ITEMS):
    _nav_button(item, icon, f"d_{idx}")

st.sidebar.divider()
st.sidebar.markdown('<div class="nav-section-label">FILTER DATA</div>', unsafe_allow_html=True)
ALL_OPTION = "Semua Pilihan"

df_step = sales_df.copy()

# Cascading filter step 1: Tanggal (dropdown pilihan)
date_opts = [ALL_OPTION] + sorted(
    df_step["full_date"].dt.strftime("%Y-%m-%d").dropna().unique().tolist(),
    reverse=True,
)
selected_date = st.sidebar.selectbox("Tanggal", date_opts, key="f_date")
if selected_date != ALL_OPTION:
    df_step = df_step[df_step["full_date"].dt.strftime("%Y-%m-%d") == selected_date]

# Cascading filter step 2: Channel Penjualan
channel_opts = [ALL_OPTION] + sorted(df_step["channel_type"].dropna().unique().tolist())
selected_channel = st.sidebar.selectbox("Channel Penjualan", channel_opts, key="f_channel")
if selected_channel != ALL_OPTION:
    df_step = df_step[df_step["channel_type"] == selected_channel]

# Cascading filter step 3: Kategori Audio (hanya tampilkan kategori yang ada datanya)
category_opts = [ALL_OPTION] + sorted(df_step["category_name"].dropna().unique().tolist())
selected_category = st.sidebar.selectbox("Kategori Audio", category_opts, key="f_category")
if selected_category != ALL_OPTION:
    df_step = df_step[df_step["category_name"] == selected_category]

# Cascading filter step 4: Brand Audio (hanya tampilkan brand yang ada datanya)
brand_opts = [ALL_OPTION] + sorted(df_step["brand_name"].dropna().unique().tolist())
selected_brand = st.sidebar.selectbox("Brand Audio", brand_opts, key="f_brand")
if selected_brand != ALL_OPTION:
    df_step = df_step[df_step["brand_name"] == selected_brand]

# Cascading filter step 5: Status Order (hanya tampilkan status yang ada datanya)
status_opts = [ALL_OPTION] + sorted(df_step["order_status"].dropna().unique().tolist())
selected_status = st.sidebar.selectbox("Status Order", status_opts, key="f_status")
if selected_status != ALL_OPTION:
    df_step = df_step[df_step["order_status"] == selected_status]

filtered_df = df_step.copy()

st.sidebar.divider()
st.sidebar.caption(f"Menampilkan **{len(filtered_df):,}** dari **{len(sales_df):,}** baris data.")
if st.sidebar.button("Refresh Data DWH", icon=":material/refresh:", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

if filtered_df.empty:
    st.info("Tidak ada data penjualan untuk kombinasi filter yang dipilih. Silakan pilih **Semua Pilihan** pada filter.")
    st.stop()

# ==================== KPI METRICS (HALAMAN ANALISIS) ====================
active_page = st.session_state["active_page"]
if active_page in ("Ringkasan", "Tren Penjualan", "Target vs Realisasi", "Performa Channel"):
    total_net_rev = filtered_df["net_revenue_idr"].sum()
    total_margin = filtered_df["gross_margin_idr"].sum()
    margin_pct = (total_margin / total_net_rev * 100) if total_net_rev > 0 else 0.0
    total_units = int(filtered_df["quantity"].sum())
    total_orders = filtered_df["order_number"].nunique()
    latest_rate = float(filtered_df["usd_to_idr_rate"].iloc[0]) if not filtered_df.empty else 0.0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Net Revenue", format_idr(total_net_rev))
    col2.metric("Gross Margin", format_idr(total_margin), f"{margin_pct:.1f}% margin")
    col3.metric("Unit Terjual", f"{total_units:,} unit")
    col4.metric("Transaksi", f"{total_orders:,} order")
    col5.metric("Kurs USD -> IDR", format_idr(latest_rate))

    st.write("")

# ==================== KONTEN HALAMAN SESUAI MENU SIDEBAR ====================
CHART_MARGIN = dict(t=20, b=20, l=10, r=10)

if active_page == "Ringkasan":
    c1, c2 = st.columns((3, 2))
    with c1:
        with st.container(border=True):
            st.markdown("#### Top Brand Audio (Net Revenue)")
            brand_df = (
                filtered_df.groupby("brand_name", as_index=False)[["net_revenue_idr", "gross_margin_idr"]]
                .sum()
                .sort_values("net_revenue_idr", ascending=True)
            )
            fig_brand = px.bar(
                brand_df,
                x="net_revenue_idr",
                y="brand_name",
                orientation="h",
                labels={"net_revenue_idr": "Net Revenue (IDR)", "brand_name": ""},
                color="gross_margin_idr",
                color_continuous_scale="Tealgrn",
                height=340,
            )
            fig_brand.update_layout(
                template=plotly_template,
                font=dict(color=text_color),
                margin=CHART_MARGIN,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_brand, use_container_width=True)

    with c2:
        with st.container(border=True):
            st.markdown("#### Kontribusi Channel Penjualan")
            channel_df = filtered_df.groupby("channel_type", as_index=False)["net_revenue_idr"].sum()
            fig_channel = px.pie(
                channel_df,
                names="channel_type",
                values="net_revenue_idr",
                hole=0.5,
                color_discrete_sequence=px.colors.qualitative.Set2,
                height=340,
            )
            fig_channel.update_traces(textposition="inside", textinfo="percent+label")
            fig_channel.update_layout(
                template=plotly_template,
                font=dict(color=text_color),
                margin=CHART_MARGIN,
                paper_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(fig_channel, use_container_width=True)

    with st.container(border=True):
        st.markdown("#### Penjualan per Kategori Audio")
        cat_df = (
            filtered_df.groupby("category_name", as_index=False)[["net_revenue_idr", "quantity"]]
            .sum()
            .sort_values("net_revenue_idr", ascending=True)
        )
        fig_cat = px.bar(
            cat_df,
            x="net_revenue_idr",
            y="category_name",
            orientation="h",
            text="quantity",
            labels={"net_revenue_idr": "Net Revenue (IDR)", "category_name": "", "quantity": "Unit"},
            color_discrete_sequence=["#6366f1"],
            height=300,
        )
        fig_cat.update_traces(texttemplate="%{text} unit", textposition="outside")
        fig_cat.update_layout(
            template=plotly_template,
            font=dict(color=text_color),
            margin=CHART_MARGIN,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_cat, use_container_width=True)

elif active_page == "Tren Penjualan":
    with st.container(border=True):
        st.markdown("#### Tren Net Revenue & Gross Margin Bulanan")
        monthly_df = (
            filtered_df.groupby("year_month", as_index=False)[["net_revenue_idr", "gross_margin_idr", "quantity"]]
            .sum()
            .sort_values("year_month")
        )
        monthly_melt = monthly_df.melt(
            id_vars="year_month",
            value_vars=["net_revenue_idr", "gross_margin_idr"],
            var_name="Metrik",
            value_name="Nilai (IDR)",
        )
        monthly_melt["Metrik"] = monthly_melt["Metrik"].replace(
            {"net_revenue_idr": "Net Revenue", "gross_margin_idr": "Gross Margin"}
        )
        fig_trend = px.bar(
            monthly_melt,
            x="year_month",
            y="Nilai (IDR)",
            color="Metrik",
            barmode="group",
            labels={"year_month": "Bulan"},
            color_discrete_map={"Net Revenue": "#38bdf8", "Gross Margin": "#10b981"},
            height=380,
        )
        fig_trend.update_layout(
            template=plotly_template,
            font=dict(color=text_color),
            margin=CHART_MARGIN,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with st.container(border=True):
        st.markdown("#### Ringkasan Bulanan")
        m_disp = monthly_df.copy()
        m_disp["net_revenue_idr"] = m_disp["net_revenue_idr"].apply(format_idr)
        m_disp["gross_margin_idr"] = m_disp["gross_margin_idr"].apply(format_idr)
        st.dataframe(
            m_disp,
            use_container_width=True,
            hide_index=True,
            column_config={
                "year_month": st.column_config.TextColumn("Bulan"),
                "net_revenue_idr": st.column_config.TextColumn("Net Revenue"),
                "gross_margin_idr": st.column_config.TextColumn("Gross Margin"),
                "quantity": st.column_config.NumberColumn("Total Unit", format="%d"),
            },
        )

elif active_page == "Target vs Realisasi":
    with st.container(border=True):
        st.markdown("#### Perbandingan Realisasi vs Target Penjualan")
        actual_cat = (
            filtered_df.groupby(["year_month", "category_name"], as_index=False)["net_revenue_idr"]
            .sum()
            .rename(columns={"net_revenue_idr": "Realisasi"})
        )
        target_cat = (
            target_df.groupby(["year_month", "category_name"], as_index=False)["target_revenue_idr"]
            .sum()
            .rename(columns={"target_revenue_idr": "Target"})
        )
        vs_df = pd.merge(actual_cat, target_cat, on=["year_month", "category_name"], how="inner")
        if not vs_df.empty:
            vs_df["Pencapaian (%)"] = (vs_df["Realisasi"] / vs_df["Target"] * 100).round(1)
            vs_df = vs_df.sort_values(["year_month", "category_name"])

            vs_melt = vs_df.melt(
                id_vars=["year_month", "category_name"],
                value_vars=["Target", "Realisasi"],
                var_name="Jenis",
                value_name="Nilai (IDR)",
            )
            vs_melt["Periode - Kategori"] = vs_melt["year_month"] + " | " + vs_melt["category_name"]
            fig_vs = px.bar(
                vs_melt,
                x="Periode - Kategori",
                y="Nilai (IDR)",
                color="Jenis",
                barmode="group",
                color_discrete_map={"Target": "#94a3b8", "Realisasi": "#10b981"},
                height=340,
            )
            fig_vs.update_layout(
                template=plotly_template,
                font=dict(color=text_color),
                margin=CHART_MARGIN,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_vs, use_container_width=True)

            vs_display = vs_df.copy()
            vs_display["Realisasi"] = vs_display["Realisasi"].apply(format_idr)
            vs_display["Target"] = vs_display["Target"].apply(format_idr)

            st.dataframe(
                vs_display,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "year_month": st.column_config.TextColumn("Bulan"),
                    "category_name": st.column_config.TextColumn("Kategori Audio"),
                    "Realisasi": st.column_config.TextColumn("Realisasi (IDR)"),
                    "Target": st.column_config.TextColumn("Target (IDR)"),
                    "Pencapaian (%)": st.column_config.ProgressColumn(
                        "Pencapaian", format="%.1f%%", min_value=0, max_value=150
                    ),
                },
            )
        else:
            st.info("Tidak ada data target yang cocok dengan filter saat ini.")

elif active_page == "Performa Channel":
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### Performa per Toko & Channel")
            store_df = (
                filtered_df.groupby(["store_name", "channel_type"], as_index=False)[["net_revenue_idr", "quantity"]]
                .sum()
                .sort_values("net_revenue_idr", ascending=True)
            )
            fig_store = px.bar(
                store_df,
                x="net_revenue_idr",
                y="store_name",
                color="channel_type",
                orientation="h",
                labels={"net_revenue_idr": "Net Revenue (IDR)", "store_name": "", "channel_type": "Channel"},
                height=350,
            )
            fig_store.update_layout(
                template=plotly_template,
                font=dict(color=text_color),
                margin=CHART_MARGIN,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_store, use_container_width=True)

    with c2:
        with st.container(border=True):
            st.markdown("#### Segmen Pelanggan")
            seg_df = filtered_df.groupby("customer_segment", as_index=False)["net_revenue_idr"].sum()
            fig_seg = px.pie(
                seg_df,
                names="customer_segment",
                values="net_revenue_idr",
                hole=0.45,
                height=350,
            )
            fig_seg.update_traces(textposition="inside", textinfo="percent+label")
            fig_seg.update_layout(
                template=plotly_template,
                font=dict(color=text_color),
                margin=CHART_MARGIN,
                paper_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(fig_seg, use_container_width=True)

elif active_page == "Kualitas Data":
    with st.container(border=True):
        st.markdown("#### Pemeriksaan Kualitas Data (`dwh.fact_sales`)")
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Total Baris Fakta", f"{len(sales_df):,}")
        q2.metric("Baris Terfilter", f"{len(filtered_df):,}")
        q3.metric("Nilai Kosong (Null)", f"{int(filtered_df.isna().sum().sum()):,}")
        q4.metric("Order Unik", f"{filtered_df['order_number'].nunique():,}")

        st.markdown("##### Ringkasan Kelengkapan Kolom")
        null_summary = pd.DataFrame(
            {
                "Kolom": filtered_df.columns,
                "Tipe Data": [str(t) for t in filtered_df.dtypes],
                "Jumlah Null": [int(filtered_df[c].isna().sum()) for c in filtered_df.columns],
                "Nilai Unik": [int(filtered_df[c].nunique()) for c in filtered_df.columns],
            }
        )
        st.dataframe(null_summary, use_container_width=True, hide_index=True)

elif active_page == "Unduh Data":
    with st.container(border=True):
        h1, h2 = st.columns([4, 1])
        h1.markdown("#### Detail & Unduh Transaksi Penjualan (`dwh.fact_sales`)")
        display_cols = [
            "order_number",
            "full_date",
            "store_name",
            "channel_type",
            "customer_name",
            "customer_segment",
            "product_name",
            "category_name",
            "brand_name",
            "quantity",
            "net_revenue_idr",
            "gross_margin_idr",
            "order_status",
        ]
        csv_bytes = filtered_df[display_cols].to_csv(index=False).encode("utf-8")
        h2.download_button(
            label="Download CSV",
            data=csv_bytes,
            file_name="toko_audio_dwh_export.csv",
            mime="text/csv",
            use_container_width=True,
        )

        detail_display = filtered_df[display_cols].copy()
        detail_display["net_revenue_idr"] = detail_display["net_revenue_idr"].apply(format_idr)
        detail_display["gross_margin_idr"] = detail_display["gross_margin_idr"].apply(format_idr)

        st.dataframe(
            detail_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "order_number": st.column_config.TextColumn("No. Order"),
                "full_date": st.column_config.DateColumn("Tanggal", format="YYYY-MM-DD"),
                "store_name": st.column_config.TextColumn("Toko / Channel"),
                "channel_type": st.column_config.TextColumn("Channel"),
                "customer_name": st.column_config.TextColumn("Pelanggan"),
                "customer_segment": st.column_config.TextColumn("Segmen"),
                "product_name": st.column_config.TextColumn("Produk"),
                "category_name": st.column_config.TextColumn("Kategori"),
                "brand_name": st.column_config.TextColumn("Brand"),
                "quantity": st.column_config.NumberColumn("Qty", format="%d"),
                "net_revenue_idr": st.column_config.TextColumn("Net Revenue"),
                "gross_margin_idr": st.column_config.TextColumn("Gross Margin"),
                "order_status": st.column_config.TextColumn("Status"),
            },
        )

elif active_page == "Tentang":
    st.markdown("#### Sumber data")
    sumber_df = pd.DataFrame(
        [
            ("OLTP Toko Audio", "Sales & Omnichannel", "Transaksi order, produk audio, pelanggan, dan cabang toko (schema: oltp)", "Harian (Batch 02:00 WIB)"),
            ("Katalog Supplier", "Warehouse & Procurement", "Pemetaan SKU, pemasok, dan harga modal USD/IDR (supplier_catalog.csv)", "Mingguan / Saat Restock"),
            ("Target Penjualan", "Finance & Accounting", "Target omzet bulanan per cabang dan kategori audio (sales_targets.csv)", "Bulanan"),
            ("Dataset Penjualan Kaggle", "Kaggle (Sales Product Data)", "Data historis penjualan produk audio & elektronik (kaggle_audio_sales.csv)", "Periodik / Batch"),
            ("Exchange Rate API", "Open Exchange Rates (open.er-api.com)", "Kurs konversi live USD ke IDR untuk standardisasi HPP produk impor", "Setiap Eksekusi ETL"),
        ],
        columns=["Sumber", "Pemilik", "Isi", "Pembaruan"],
    )
    st.dataframe(sumber_df, use_container_width=True, hide_index=True)

    st.write("")
    st.markdown("#### Alur data")
    st.markdown(
        f"""
        <div style="background:{callout_bg}; border:1px solid {border_card}; border-left:4px solid {callout_border}; padding:1rem 1.2rem; border-radius:0.6rem; margin-bottom:1rem; font-size:0.92rem; line-height:1.55;">
            <b>OLTP + CSV + Kaggle + API Kurs</b> &rarr; <b>ETL Python</b> (Extract, Transform, Load) &rarr;
            <b>PostgreSQL</b> <code>toko_audio_db</code> (<code>schema: dwh</code> Star Schema) &rarr; <b>Dashboard ini</b> (Streamlit &amp; Metabase).<br>
            Dashboard hanya membaca skema <code>dwh</code> untuk analisis sehingga tidak mengubah data operasional.
            Bila database PostgreSQL tidak terjangkau (misalnya di Streamlit Community Cloud tanpa DB publik),
            dashboard otomatis memakai <b>Mode Demo (Snapshot)</b>.
        </div>
        """,
        unsafe_allow_html=True,
    )

    sumber_aktif = "Mode Demo (Snapshot)" if is_demo else "PostgreSQL DWH (Live)"
    sub_sumber = "snapshot offline" if is_demo else f"{get_config('POSTGRES_HOST', 'localhost')}:{get_config('POSTGRES_PORT', '5433')}"
    min_d = sales_df["full_date"].min().strftime("%Y-%m-%d")
    max_d = sales_df["full_date"].max().strftime("%Y-%m-%d")
    total_days = int(sales_df["full_date"].dt.date.nunique())

    a1, a2, a3 = st.columns(3)
    for col, title_c, val_c, sub_c in [
        (a1, "Sumber yang dipakai sekarang", sumber_aktif, sub_sumber),
        (a2, "Baris transaksi fakta", f"{len(sales_df):,}", "dwh.fact_sales"),
        (a3, "Tanggal pengamatan", f"{total_days:,} hari", f"{min_d} s.d. {max_d}"),
    ]:
        with col:
            st.markdown(
                f"""
                <div style="background:{bg_card}; border:1px solid {border_card}; border-left:4px solid {callout_border}; padding:0.95rem 1.1rem; border-radius:0.65rem; margin-bottom:1rem;">
                    <div style="font-size:0.82rem; opacity:0.8; margin-bottom:0.25rem;">{title_c}</div>
                    <div style="font-size:1.35rem; font-weight:700; margin-bottom:0.2rem;">{val_c}</div>
                    <div style="font-size:0.8rem; opacity:0.7;">{sub_c}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("#### Istilah")
    istilah_df = pd.DataFrame(
        [
            ("OLTP", "Online Transaction Processing: database operasional yang mencatat transaksi harian toko audio."),
            ("DWH", "Data Warehouse: basis data analitik terpusat yang dioptimalkan untuk pelaporan dan BI."),
            ("Kimball (Star Schema)", "Pemodelan data berpusat pada tabel fakta (fact_sales) yang dikelilingi tabel dimensi (dim_product, dim_store, dim_customer, dim_date)."),
            ("ETL", "Extract, Transform, Load: proses ekstraksi multi-sumber, pembersihan/konversi kurs, lalu pemuatan ke DWH."),
            ("Gross Revenue", "Pendapatan kotor sebelum dikurangi diskon transaksi (quantity x unit_price_idr)."),
            ("Net Revenue", "Pendapatan bersih setelah dikurangi diskon (gross_revenue_idr - discount_idr)."),
            ("Gross Margin", "Laba kotor dari penjualan setelah dikurangi total harga modal (net_revenue_idr - total_cost_idr)."),
            ("Surrogate Key", "Kunci pengganti unik (product_key, store_key, customer_key) di DWH yang terpisah dari ID sistem sumber."),
            ("Mode Demo (Snapshot)", "Data cadangan statis yang dipakai otomatis saat database PostgreSQL tidak terjangkau dari cloud."),
        ],
        columns=["Istilah", "Arti"],
    )
    st.dataframe(istilah_df, use_container_width=True, hide_index=True)
