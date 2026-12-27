
"""
LINKEDIN JOB MARKET INTELLIGENCE
Professional Dark Dashboard
Big Data Analytics Project
"""

from datetime import date, datetime
from pathlib import Path
from html import escape
import json
import os
import shutil
import tempfile
import threading
from urllib.request import Request, urlopen

import duckdb
import plotly.express as px
import streamlit as st

from src import queries


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="LinkedIn Job Market Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "processed"

POSTINGS_FILE = DATA_DIR / "linkedin_job_postings_cleaned.parquet"
SKILLS_FILE = DATA_DIR / "job_skills_cleaned.parquet"

# Nama file harus sama persis dengan nama asset pada GitHub Release.
DATASET_FILENAMES = (
    "linkedin_job_postings_cleaned.parquet",
    "job_skills_cleaned.parquet",
)

PRIMARY = "#4C8DFF"
SECONDARY = "#2FB7A3"

PALETTE = [
    "#4C8DFF",
    "#2FB7A3",
    "#A78BFA",
    "#D6A84B",
    "#E07A7A",
]


# ============================================================
# 2. PROFESSIONAL DARK MODE
# ============================================================

st.markdown("""
<style>

:root {
    --background: #0D1117;
    --surface: #151E2B;
    --surface-light: #1B2636;
    --border: #2B394D;
    --text: #E6EDF5;
    --muted: #91A0B4;
    --primary: #4C8DFF;
    --secondary: #2FB7A3;
}

/* MAIN BACKGROUND */

.stApp,
[data-testid="stAppViewContainer"] {
    background: var(--background);
    color: var(--text);
}

[data-testid="stHeader"] {
    background: rgba(13,17,23,0.96);
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: #111823;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: #C5D0DE !important;
}

/* TYPOGRAPHY */

h1, h2, h3, h4 {
    color: #F0F4F9 !important;
    font-weight: 650 !important;
    letter-spacing: -0.4px;
}

p, li {
    color: #D0D9E5;
}

[data-testid="stCaptionContainer"] p {
    color: var(--muted) !important;
}

/* HERO HEADER */

.hero {
    background: linear-gradient(
        115deg,
        #172337 0%,
        #1B2B42 65%,
        #183A3C 100%
    );

    border: 1px solid #35465D;
    border-radius: 12px;

    padding: 32px 36px;
    margin-bottom: 22px;

    box-shadow:
        0 5px 10px rgba(0,0,0,0.20),
        0 15px 30px rgba(0,0,0,0.16);
}

.hero-label {
    color: #91B6FA;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.7px;
    text-transform: uppercase;
    margin-bottom: 12px;
}

.hero-title {
    color: #FFFFFF;
    font-size: 30px;
    font-weight: 700;
    margin-bottom: 10px;
    letter-spacing: -0.8px;
}

.hero-description {
    color: #B9C7D9;
    font-size: 14px;
    margin: 0;
    line-height: 1.7;
}

/* KPI CARDS */

.metric-card {
    background: linear-gradient(
        145deg,
        #1B2636,
        #151E2B
    );

    border: 1px solid #303E51;
    border-radius: 11px;

    padding: 20px 17px;
    min-height: 118px;

    box-shadow:
        0 3px 5px rgba(0,0,0,0.22),
        0 8px 15px rgba(0,0,0,0.15),
        inset 0 1px 0 rgba(255,255,255,0.035);

    transition:
        transform 0.2s ease,
        box-shadow 0.2s ease;
}

.metric-card:hover {
    transform: translateY(-3px);

    box-shadow:
        0 5px 9px rgba(0,0,0,0.25),
        0 15px 24px rgba(0,0,0,0.22);
}

.metric-label {
    color: #A3B0C1;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
    margin-bottom: 12px;
}

.metric-value {
    color: #F1F5F9;
    font-size: 25px;
    font-weight: 700;
    letter-spacing: -0.7px;
}

.metric-detail {
    color: #788BA3;
    font-size: 11px;
    margin-top: 7px;
}

/* ANALYTICS PANELS */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #151E2B;
    border: 1px solid #2B394D !important;
    border-radius: 11px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.12);
}

/* INPUTS */

[data-baseweb="select"] > div {
    background: #182333 !important;
    border-color: #34445A !important;
    color: #E6EDF5 !important;
}

[data-baseweb="select"] span {
    color: #E6EDF5 !important;
}

[data-testid="stDateInput"] input {
    background: #182333 !important;
    color: #E6EDF5 !important;
    border-color: #34445A !important;
}

/* BUTTONS */

.stButton button {
    background: #1C2A3D;
    color: #DDE7F3;
    border: 1px solid #34465E;
    border-radius: 7px;
    font-weight: 600;
}

.stButton button:hover {
    background: #263A54;
    border-color: #4C8DFF;
    color: #FFFFFF;
}

/* TABLES */

[data-testid="stDataFrame"] {
    border: 1px solid #2B394D;
    border-radius: 9px;
    overflow: hidden;
}

/* NAVIGATION */

[data-testid="stRadio"] label {
    color: #CFD8E5 !important;
    font-weight: 500;
}

/* DIVIDER */

hr {
    border-color: #2B3647 !important;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #718096;
    font-size: 11px;
    padding: 15px 0;
    line-height: 1.8;
}

/* RESPONSIVE */

@media (max-width: 768px) {
    .hero {
        padding: 22px;
    }

    .hero-title {
        font-size: 23px;
    }

    .metric-value {
        font-size: 21px;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. DATASET LOADER & DATABASE CONNECTION
# ============================================================

def get_github_release_settings():
    """
    Read GitHub Release configuration.

    Local Parquet files are used first. GitHub Release is only required
    when one or both local files are missing.
    """
    release_api = os.getenv("GITHUB_RELEASE_API", "").strip()
    github_token = os.getenv("GITHUB_TOKEN", "").strip()

    # Streamlit Cloud secrets are optional. Local execution still works
    # without a secrets.toml file when both Parquet files exist locally.
    try:
        release_api = st.secrets.get(
            "GITHUB_RELEASE_API",
            release_api
        ).strip()

        github_token = st.secrets.get(
            "GITHUB_TOKEN",
            github_token
        ).strip()
    except Exception:
        pass

    return release_api, github_token


@st.cache_resource(show_spinner="Preparing Parquet datasets...")
def resolve_dataset_files():
    """
    Find Parquet files locally or download missing files from GitHub Release.

    Downloaded files are stored in the operating system's temporary
    directory and reused on subsequent Streamlit reruns.
    """
    resolved_paths = {}

    # --------------------------------------------------------
    # A. USE LOCAL DATASETS WHEN AVAILABLE
    # --------------------------------------------------------
    for filename in DATASET_FILENAMES:
        local_path = DATA_DIR / filename

        if local_path.is_file() and local_path.stat().st_size > 0:
            resolved_paths[filename] = local_path.resolve()

    if len(resolved_paths) == len(DATASET_FILENAMES):
        return tuple(
            str(resolved_paths[name])
            for name in DATASET_FILENAMES
        )

    # --------------------------------------------------------
    # B. GET RELEASE CONFIGURATION
    # --------------------------------------------------------
    release_api, github_token = get_github_release_settings()

    if not release_api:
        missing_local = [
            name for name in DATASET_FILENAMES
            if name not in resolved_paths
        ]
        raise RuntimeError(
            "Dataset Parquet tidak ditemukan di folder lokal dan "
            "GITHUB_RELEASE_API belum dikonfigurasi. "
            "Tambahkan GITHUB_RELEASE_API pada Streamlit Cloud > "
            "App settings > Secrets. File yang belum tersedia: "
            + ", ".join(missing_local)
        )

    # --------------------------------------------------------
    # C. PREPARE TEMPORARY CACHE
    # --------------------------------------------------------
    cache_root = (
        Path(tempfile.gettempdir())
        / "linkedin_job_market_analytics"
    )
    cache_root.mkdir(parents=True, exist_ok=True)

    api_headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "LinkedIn-Job-Market-Analytics",
    }

    if github_token:
        api_headers["Authorization"] = f"Bearer {github_token}"

    api_request = Request(
        release_api,
        headers=api_headers,
    )

    # --------------------------------------------------------
    # D. READ RELEASE METADATA
    # --------------------------------------------------------
    try:
        with urlopen(api_request, timeout=30) as response:
            release = json.loads(
                response.read().decode("utf-8")
            )
    except Exception as exc:
        raise RuntimeError(
            "Gagal membaca GitHub Release. Periksa URL release, "
            "tag, akses repository, dan konfigurasi token bila "
            f"repository bersifat private. Detail: {exc}"
        ) from exc

    assets = {
        asset.get("name"): asset
        for asset in release.get("assets", [])
        if asset.get("name")
    }

    missing_assets = [
        filename
        for filename in DATASET_FILENAMES
        if filename not in resolved_paths and filename not in assets
    ]

    if missing_assets:
        available_assets = ", ".join(sorted(assets)) or "(belum ada asset)"
        raise RuntimeError(
            "File dataset belum ditemukan pada GitHub Release. "
            "Unggah file dengan nama yang sama persis: "
            + ", ".join(missing_assets)
            + ". Asset yang tersedia saat ini: "
            + available_assets
        )

    # Use release ID and asset ID to avoid reusing stale files if an
    # asset is replaced while keeping the same release tag.
    release_id = str(release.get("id", "release")).replace("/", "_")
    cache_dir = cache_root / release_id
    cache_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # E. DOWNLOAD ONLY MISSING LOCAL FILES
    # --------------------------------------------------------
    for filename in DATASET_FILENAMES:
        if filename in resolved_paths:
            continue

        asset = assets[filename]
        expected_size = int(asset.get("size") or 0)
        asset_id = str(asset.get("id", "asset"))
        destination = cache_dir / f"{asset_id}_{filename}"

        # Reuse a completed download if the expected size matches.
        if (
            destination.is_file()
            and destination.stat().st_size > 0
            and (
                expected_size == 0
                or destination.stat().st_size == expected_size
            )
        ):
            resolved_paths[filename] = destination.resolve()
            continue

        download_url = asset.get("browser_download_url")
        if not download_url:
            raise RuntimeError(
                f"URL unduhan untuk {filename} tidak tersedia."
            )

        temporary_file = destination.with_name(
            destination.name + ".part"
        )

        download_headers = {
            "User-Agent": "LinkedIn-Job-Market-Analytics",
        }
        if github_token:
            download_headers["Authorization"] = f"Bearer {github_token}"

        download_request = Request(
            download_url,
            headers=download_headers,
        )

        try:
            with urlopen(download_request, timeout=600) as response:
                with temporary_file.open("wb") as output:
                    shutil.copyfileobj(
                        response,
                        output,
                        length=1024 * 1024,
                    )

            actual_size = temporary_file.stat().st_size

            if actual_size <= 0:
                raise RuntimeError(
                    f"File {filename} yang diunduh kosong."
                )

            if expected_size > 0 and actual_size != expected_size:
                raise RuntimeError(
                    f"Ukuran {filename} tidak sesuai. "
                    f"Seharusnya {expected_size} byte, "
                    f"tetapi diterima {actual_size} byte."
                )

            # Atomic replacement prevents Streamlit from using a
            # partially downloaded Parquet file.
            temporary_file.replace(destination)

        except Exception as exc:
            if temporary_file.exists():
                temporary_file.unlink()

            raise RuntimeError(
                f"Gagal mengunduh {filename}. Detail: {exc}"
            ) from exc

        resolved_paths[filename] = destination.resolve()

    return tuple(
        str(resolved_paths[name])
        for name in DATASET_FILENAMES
    )


# ------------------------------------------------------------
# F. RESOLVE DATASET PATHS
# ------------------------------------------------------------
try:
    POSTINGS_PATH, SKILLS_PATH = resolve_dataset_files()
    POSTINGS_FILE = Path(POSTINGS_PATH)
    SKILLS_FILE = Path(SKILLS_PATH)

except Exception as exc:
    st.error("Dataset Parquet tidak dapat dimuat.")
    st.code(str(exc))
    st.info(
        "Untuk penggunaan lokal, letakkan kedua file Parquet di "
        "folder data/processed/. Untuk deployment cloud, unggah "
        "kedua file sebagai Release Assets di GitHub, lalu isi "
        "GITHUB_RELEASE_API pada Streamlit Cloud > App settings > Secrets."
    )
    st.stop()


# ------------------------------------------------------------
# G. DUCKDB CONNECTION
# ------------------------------------------------------------
@st.cache_resource(show_spinner="Connecting to DuckDB...")
def get_connection(
    postings_path,
    skills_path,
    postings_size,
    skills_size,
    postings_modified,
    skills_modified,
):
    """Create one reusable DuckDB connection with Parquet views."""
    con = duckdb.connect(":memory:")
    con.execute("SET preserve_insertion_order = false")

    postings_path = (
        Path(postings_path)
        .resolve()
        .as_posix()
        .replace("'", "''")
    )
    skills_path = (
        Path(skills_path)
        .resolve()
        .as_posix()
        .replace("'", "''")
    )

    try:
        con.execute(f"""
            CREATE VIEW job_postings AS
            SELECT *
            FROM read_parquet('{postings_path}')
        """)

        con.execute(f"""
            CREATE VIEW job_skills AS
            SELECT *
            FROM read_parquet('{skills_path}')
        """)
    except Exception:
        con.close()
        raise

    return con, threading.RLock()


try:
    postings_stat = POSTINGS_FILE.stat()
    skills_stat = SKILLS_FILE.stat()

    con, db_lock = get_connection(
        str(POSTINGS_FILE),
        str(SKILLS_FILE),
        postings_stat.st_size,
        skills_stat.st_size,
        postings_stat.st_mtime_ns,
        skills_stat.st_mtime_ns,
    )

except Exception as exc:
    st.error("Gagal menghubungkan DuckDB atau membaca file Parquet.")
    st.code(str(exc))
    st.stop()


# ============================================================
# 4. GLOBAL METADATA
# ============================================================

def convert_to_date(value):

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    return date.fromisoformat(str(value)[:10])


@st.cache_data(ttl=600, show_spinner=False)
def load_global_metadata():

    with db_lock:

        coverage = queries.get_date_coverage(con)

        options = queries.get_filter_options(con)

        validation = queries.validate_database(con)

    if coverage.empty or coverage.iloc[0]["tanggal_awal"] is None:

        raise RuntimeError(
            "Dataset tidak memiliki tanggal valid."
        )

    return (
        coverage.iloc[0].to_dict(),
        options,
        validation.iloc[0].to_dict()
    )


try:

    global_coverage, filter_options, validation = (
        load_global_metadata()
    )

except Exception as exc:

    st.error("Gagal membaca metadata dataset.")
    st.exception(exc)
    st.stop()


min_date = convert_to_date(
    global_coverage["tanggal_awal"]
)

max_date = convert_to_date(
    global_coverage["tanggal_akhir"]
)


# ============================================================
# 5. DASHBOARD QUERY CACHE
# ============================================================

@st.cache_data(ttl=600, show_spinner=False)
def load_dashboard_data(
    country,
    job_type,
    job_level,
    start_date,
    end_date
):

    filters = {
        "country": country,
        "job_type": job_type,
        "job_level": job_level,
        "start_date": start_date,
        "end_date": end_date
    }

    with db_lock:

        kpi = queries.get_kpis(
            con, **filters
        )

        countries = queries.get_country_distribution(
            con, **filters
        )

        job_types = queries.get_job_type_distribution(
            con, **filters
        )

        job_levels = queries.get_job_level_distribution(
            con, **filters
        )

        skills = queries.get_top_skills(
            con,
            limit=15,
            **filters
        )

        companies = queries.get_top_companies(
            con,
            limit=10,
            **filters
        )

        positions = queries.get_top_positions(
            con,
            limit=10,
            **filters
        )

        trend = queries.get_postings_over_time(
            con, **filters
        )

        coverage = queries.get_date_coverage(
            con, **filters
        )

    return {
        "kpi": kpi.iloc[0].to_dict(),
        "countries": countries,
        "job_types": job_types,
        "job_levels": job_levels,
        "skills": skills,
        "companies": companies,
        "positions": positions,
        "trend": trend,
        "coverage": coverage.iloc[0].to_dict()
    }


# ============================================================
# 6. SIDEBAR FILTERS
# ============================================================

st.sidebar.markdown("## JOB MARKET ANALYTICS")

st.sidebar.caption(
    "Dashboard navigation and data filters"
)

st.sidebar.divider()

st.sidebar.markdown("### Filter Analysis")


selected_country = st.sidebar.selectbox(
    "Country",
    filter_options["countries"],
    key="filter_country"
)

selected_type = st.sidebar.selectbox(
    "Job Type",
    filter_options["job_types"],
    key="filter_type"
)

selected_level = st.sidebar.selectbox(
    "Job Level",
    filter_options["job_levels"],
    key="filter_level"
)


selected_dates = st.sidebar.date_input(
    "First Seen Period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    format="YYYY-MM-DD",
    key="filter_dates"
)


if isinstance(selected_dates, (tuple, list)):

    if len(selected_dates) == 2:

        start_date, end_date = selected_dates

    elif len(selected_dates) == 1:

        start_date = selected_dates[0]
        end_date = selected_dates[0]

    else:

        start_date, end_date = min_date, max_date

else:

    start_date = selected_dates
    end_date = selected_dates


if start_date > end_date:

    start_date, end_date = end_date, start_date


st.sidebar.divider()

st.sidebar.markdown("### Active Filters")

st.sidebar.caption(
    f"Country: {selected_country}"
)

st.sidebar.caption(
    f"Job Type: {selected_type}"
)

st.sidebar.caption(
    f"Job Level: {selected_level}"
)

st.sidebar.caption(
    f"Period: {start_date} to {end_date}"
)


def reset_filters():

    st.session_state["filter_country"] = "All"

    st.session_state["filter_type"] = "All"

    st.session_state["filter_level"] = "All"

    st.session_state["filter_dates"] = (
        min_date,
        max_date
    )


st.sidebar.button(
    "Reset All Filters",
    use_container_width=True,
    on_click=reset_filters
)

st.sidebar.divider()

st.sidebar.caption("Data Engine: DuckDB")

st.sidebar.caption("Storage: Apache Parquet")


# ============================================================
# 7. HEADER
# ============================================================

hero_html = (
    '<div class="hero">'
    '<div class="hero-label">BIG DATA ANALYTICS</div>'
    '<div class="hero-title">'
    'LinkedIn Job Market Intelligence'
    '</div>'
    '<p class="hero-description">'
    'An analytical overview of employment trends, '
    'in-demand skills, hiring companies, '
    'and job market characteristics.'
    '</p>'
    '</div>'
)

st.markdown(
    hero_html,
    unsafe_allow_html=True
)

st.caption(
    f"Dataset coverage: {min_date:%d %B %Y} – "
    f"{max_date:%d %B %Y} | "
    "Source: LinkedIn Job Postings Dataset"
)


# ============================================================
# 8. LOAD ANALYTICS
# ============================================================

try:

    with st.spinner("Loading market intelligence..."):

        dashboard = load_dashboard_data(
            selected_country,
            selected_type,
            selected_level,
            start_date,
            end_date
        )

except Exception as exc:

    st.error("Gagal menjalankan analisis.")
    st.exception(exc)
    st.stop()


kpi = dashboard["kpi"]

total_jobs = int(
    kpi["total_job_postings"] or 0
)


if total_jobs == 0:

    st.warning(
        "Tidak ada data untuk kombinasi filter yang dipilih. "
        "Silakan ubah filter analisis."
    )

    st.stop()


# ============================================================
# 9. KPI COMPONENT
# ============================================================

def metric_card(label, value, detail):

    card_html = (
        '<div class="metric-card">'
        f'<div class="metric-label">{escape(str(label))}</div>'
        f'<div class="metric-value">{escape(str(value))}</div>'
        f'<div class="metric-detail">{escape(str(detail))}</div>'
        '</div>'
    )

    st.markdown(
        card_html,
        unsafe_allow_html=True
    )


st.markdown("### Market Overview")

st.caption(
    "Key indicators based on the selected filters."
)


k1, k2, k3, k4, k5 = st.columns(5)


with k1:

    metric_card(
        "TOTAL JOB POSTINGS",
        f"{total_jobs:,}",
        "Available job listings"
    )


with k2:

    metric_card(
        "COMPANIES",
        f"{int(kpi['total_companies']):,}",
        "Unique hiring companies"
    )


with k3:

    metric_card(
        "COUNTRIES",
        f"{int(kpi['total_countries']):,}",
        "Countries represented"
    )


with k4:

    metric_card(
        "UNIQUE SKILLS",
        f"{int(kpi['total_unique_skills']):,}",
        "Normalized skill terms"
    )


with k5:

    metric_card(
        "SKILL ASSOCIATIONS",
        f"{int(kpi['total_skill_associations']):,}",
        "Job-skill relationships"
    )


st.divider()


# ============================================================
# 10. CHART DESIGN HELPER
# ============================================================

def style_chart(fig, height=380):

    fig.update_layout(

        template="plotly_dark",

        height=height,

        paper_bgcolor="rgba(0,0,0,0)",

        plot_bgcolor="rgba(0,0,0,0)",

        font=dict(
            family="Segoe UI, Arial",
            color="#CBD5E1",
            size=12
        ),

        title=dict(
            font=dict(
                size=16,
                color="#F1F5F9"
            )
        ),

        margin=dict(
            l=15,
            r=15,
            t=45,
            b=20
        ),

        legend=dict(
            font=dict(
                color="#CBD5E1"
            )
        ),

        hoverlabel=dict(
            bgcolor="#1C2635",
            bordercolor="#42516A",
            font_color="#FFFFFF"
        )
    )

    fig.update_xaxes(
        gridcolor="#293647",
        zeroline=False,
        linecolor="#35445A",
        tickfont=dict(color="#AAB7C8")
    )

    fig.update_yaxes(
        gridcolor="#293647",
        zeroline=False,
        linecolor="#35445A",
        tickfont=dict(color="#AAB7C8")
    )

    return fig


def show_chart(fig):

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False,
            "responsive": True
        }
    )


# ============================================================
# 11. NAVIGATION
# ============================================================

section = st.radio(
    "ANALYTICS SECTIONS",

    [
        "Overview",
        "Skills Intelligence",
        "Company Analysis",
        "Job Characteristics",
        "Data Quality"
    ],

    horizontal=True,

    label_visibility="collapsed"
)


# ============================================================
# 12. OVERVIEW
# ============================================================

if section == "Overview":

    st.markdown("### Employment Market Overview")

    st.caption(
        "Distribution of job opportunities across countries, "
        "employment types, and seniority levels."
    )

    left, right = st.columns(2)


    # COUNTRY DISTRIBUTION

    with left:

        with st.container(border=True):

            st.markdown("#### Job Postings by Country")

            df = dashboard["countries"]

            if not df.empty:

                fig = px.bar(
                    df.sort_values(
                        "jumlah_lowongan",
                        ascending=True
                    ),

                    x="jumlah_lowongan",

                    y="negara",

                    orientation="h",

                    color_discrete_sequence=[PRIMARY],

                    labels={
                        "jumlah_lowongan": "Job Postings",
                        "negara": "Country"
                    }
                )

                fig.update_layout(
                    showlegend=False,
                    xaxis_title=None,
                    yaxis_title=None
                )

                show_chart(
                    style_chart(fig, 360)
                )

            else:

                st.info("No country data available.")


    # EMPLOYMENT TYPE

    with right:

        with st.container(border=True):

            st.markdown("#### Employment Type Composition")

            df = dashboard["job_types"]

            if not df.empty:

                fig = px.pie(
                    df,

                    names="jenis_pekerjaan",

                    values="jumlah_lowongan",

                    hole=0.62,

                    color_discrete_sequence=PALETTE
                )

                fig.update_traces(
                    textposition="inside",
                    textinfo="percent+label",

                    marker=dict(
                        line=dict(
                            color="#151E2B",
                            width=3
                        )
                    )
                )

                show_chart(
                    style_chart(fig, 360)
                )

            else:

                st.info("No job type data available.")


    left, right = st.columns(2)


    # JOB LEVEL

    with left:

        with st.container(border=True):

            st.markdown("#### Job Seniority Distribution")

            df = dashboard["job_levels"]

            if not df.empty:

                fig = px.bar(
                    df.sort_values(
                        "jumlah_lowongan",
                        ascending=True
                    ),

                    x="jumlah_lowongan",

                    y="tingkat_pekerjaan",

                    orientation="h",

                    color_discrete_sequence=[SECONDARY],

                    labels={
                        "jumlah_lowongan": "Job Postings",
                        "tingkat_pekerjaan": "Job Level"
                    }
                )

                fig.update_layout(
                    showlegend=False,
                    xaxis_title=None,
                    yaxis_title=None
                )

                show_chart(
                    style_chart(fig, 340)
                )

            else:

                st.info("No seniority data available.")


    # JOB POSTING TREND

    with right:

        with st.container(border=True):

            st.markdown("#### Job Posting Trend")

            df = dashboard["trend"]

            if not df.empty:

                fig = px.line(
                    df,

                    x="tanggal",

                    y="jumlah_lowongan",

                    markers=True,

                    color_discrete_sequence=[PRIMARY],

                    labels={
                        "tanggal": "First Seen Date",
                        "jumlah_lowongan": "Job Postings"
                    }
                )

                fig.update_traces(
                    line=dict(width=2.5),
                    marker=dict(size=7)
                )

                fig.update_layout(
                    xaxis_title=None,
                    yaxis_title=None,
                    showlegend=False
                )

                show_chart(
                    style_chart(fig, 340)
                )

            else:

                st.info("No trend data available.")


# ============================================================
# 13. SKILLS INTELLIGENCE
# ============================================================

elif section == "Skills Intelligence":

    st.markdown("### Skills Intelligence")

    st.caption(
        "Identifying the most frequently requested skills "
        "across job postings."
    )

    df = dashboard["skills"]

    if not df.empty:

        with st.container(border=True):

            st.markdown("#### Most In-Demand Skills")

            fig = px.bar(
                df.sort_values(
                    "jumlah_lowongan",
                    ascending=True
                ),

                x="jumlah_lowongan",

                y="skill",

                orientation="h",

                color_discrete_sequence=[PRIMARY],

                hover_data={
                    "persentase_lowongan": ":.2f"
                },

                labels={
                    "jumlah_lowongan": "Job Postings",
                    "skill": "Skill",
                    "persentase_lowongan": "Job Coverage (%)"
                }
            )

            fig.update_layout(
                showlegend=False,
                xaxis_title=None,
                yaxis_title=None
            )

            show_chart(
                style_chart(fig, 520)
            )


        st.markdown("#### Skills Ranking")

        display_df = df.rename(
            columns={
                "skill": "Skill",
                "jumlah_lowongan": "Job Postings",
                "persentase_lowongan": "Job Coverage (%)"
            }
        )

        st.dataframe(
            display_df,

            use_container_width=True,

            hide_index=True,

            column_config={
                "Job Postings": st.column_config.NumberColumn(
                    format="%d"
                ),

                "Job Coverage (%)": st.column_config.NumberColumn(
                    format="%.2f%%"
                )
            }
        )

        st.caption(
            "A job posting may require multiple skills. "
            "Therefore, skill percentages are not expected "
            "to sum to 100%. Similar terms have not necessarily "
            "been merged into one semantic category."
        )

    else:

        st.info("No skill information available.")


# ============================================================
# 14. COMPANY ANALYSIS
# ============================================================

elif section == "Company Analysis":

    st.markdown("### Company Landscape")

    st.caption(
        "Companies with the highest number of job postings."
    )

    df = dashboard["companies"]

    if not df.empty:

        with st.container(border=True):

            st.markdown("#### Top Hiring Companies")

            fig = px.bar(
                df.sort_values(
                    "jumlah_lowongan",
                    ascending=True
                ),

                x="jumlah_lowongan",

                y="perusahaan",

                orientation="h",

                color_discrete_sequence=[SECONDARY],

                labels={
                    "jumlah_lowongan": "Job Postings",
                    "perusahaan": "Company"
                }
            )

            fig.update_layout(
                showlegend=False,
                xaxis_title=None,
                yaxis_title=None
            )

            show_chart(
                style_chart(fig, 480)
            )


        st.markdown("#### Company Ranking")

        st.dataframe(
            df.rename(
                columns={
                    "perusahaan": "Company",
                    "jumlah_lowongan": "Job Postings"
                }
            ),

            use_container_width=True,

            hide_index=True
        )

    else:

        st.info("No company information available.")


# ============================================================
# 15. JOB CHARACTERISTICS
# ============================================================

elif section == "Job Characteristics":

    st.markdown("### Job Characteristics")

    st.caption(
        "Detailed analysis of employment categories, "
        "seniority levels, and popular job positions."
    )

    left, right = st.columns(2)


    # EMPLOYMENT TYPE

    with left:

        with st.container(border=True):

            st.markdown("#### Employment Type")

            df = dashboard["job_types"]

            if not df.empty:

                fig = px.bar(
                    df.sort_values(
                        "jumlah_lowongan",
                        ascending=True
                    ),

                    x="jumlah_lowongan",

                    y="jenis_pekerjaan",

                    orientation="h",

                    color_discrete_sequence=[PRIMARY],

                    labels={
                        "jumlah_lowongan": "Job Postings",
                        "jenis_pekerjaan": "Job Type"
                    }
                )

                fig.update_layout(
                    showlegend=False,
                    xaxis_title=None,
                    yaxis_title=None
                )

                show_chart(
                    style_chart(fig, 330)
                )

            else:

                st.info("No employment type data available.")


    # JOB SENIORITY

    with right:

        with st.container(border=True):

            st.markdown("#### Job Seniority")

            df = dashboard["job_levels"]

            if not df.empty:

                fig = px.bar(
                    df.sort_values(
                        "jumlah_lowongan",
                        ascending=True
                    ),

                    x="jumlah_lowongan",

                    y="tingkat_pekerjaan",

                    orientation="h",

                    color_discrete_sequence=[SECONDARY],

                    labels={
                        "jumlah_lowongan": "Job Postings",
                        "tingkat_pekerjaan": "Job Level"
                    }
                )

                fig.update_layout(
                    showlegend=False,
                    xaxis_title=None,
                    yaxis_title=None
                )

                show_chart(
                    style_chart(fig, 330)
                )

            else:

                st.info("No job level data available.")


    # JOB POSITIONS

    st.markdown("#### Most Common Job Positions")

    df = dashboard["positions"]

    if not df.empty:

        with st.container(border=True):

            fig = px.bar(
                df.sort_values(
                    "jumlah_lowongan",
                    ascending=True
                ),

                x="jumlah_lowongan",

                y="posisi",

                orientation="h",

                color_discrete_sequence=["#A78BFA"],

                labels={
                    "jumlah_lowongan": "Job Postings",
                    "posisi": "Position"
                }
            )

            fig.update_layout(
                showlegend=False,
                xaxis_title=None,
                yaxis_title=None
            )

            show_chart(
                style_chart(fig, 480)
            )


        st.dataframe(
            df.rename(
                columns={
                    "posisi": "Position",
                    "jumlah_lowongan": "Job Postings"
                }
            ),

            use_container_width=True,

            hide_index=True
        )

    else:

        st.info("No position information available.")


# ============================================================
# 16. DATA QUALITY
# ============================================================

elif section == "Data Quality":

    st.markdown("### Data Quality & Validation")

    st.caption(
        "Dataset integrity and structural validation."
    )

    total_postings = int(
        validation["total_job_postings"]
    )

    unique_links = int(
        validation["unique_job_links"]
    )

    total_associations = int(
        validation["total_skill_associations"]
    )

    unique_skills = int(
        validation["total_unique_skills"]
    )

    difference = total_postings - unique_links


    q1, q2, q3, q4 = st.columns(4)


    with q1:

        metric_card(
            "TOTAL POSTINGS",
            f"{total_postings:,}",
            "Records in postings"
        )


    with q2:

        metric_card(
            "UNIQUE JOB LINKS",
            f"{unique_links:,}",
            "Distinct job identifiers"
        )


    with q3:

        metric_card(
            "SKILL ASSOCIATIONS",
            f"{total_associations:,}",
            "Job-skill relationships"
        )


    with q4:

        metric_card(
            "UNIQUE SKILLS",
            f"{unique_skills:,}",
            "Normalized skill terms"
        )


    st.markdown("#### Database Integrity")

    with st.container(border=True):

        if difference == 0:

            st.success(
                "Job posting count matches the number "
                "of unique job links."
            )

        else:

            st.warning(
                f"Difference detected: {difference:,} "
                "between posting records and unique job links. "
                "Further investigation is recommended."
            )


        quality_data = [

            {
                "Validation": "Total Job Postings",
                "Result": f"{total_postings:,}"
            },

            {
                "Validation": "Unique Job Links",
                "Result": f"{unique_links:,}"
            },

            {
                "Validation": "Difference",
                "Result": f"{difference:,}"
            },

            {
                "Validation": "Total Skill Associations",
                "Result": f"{total_associations:,}"
            },

            {
                "Validation": "Unique Skills",
                "Result": f"{unique_skills:,}"
            }

        ]


        st.dataframe(
            quality_data,

            use_container_width=True,

            hide_index=True
        )


    st.markdown("#### Dataset Information")

    info1, info2 = st.columns(2)


    with info1:

        st.write("**Storage Format**")
        st.write("Apache Parquet")

        st.write("**Query Engine**")
        st.write("DuckDB")


    with info2:

        st.write("**Processing Framework**")
        st.write("Polars")

        st.write("**Date Coverage**")

        st.write(
            f"{min_date:%d %B %Y} – {max_date:%d %B %Y}"
        )


# ============================================================
# 17. FOOTER
# ============================================================

st.divider()

footer_html = (
    '<div class="footer">'
    'LinkedIn Job Market Analytics<br>'
    'Big Data Analytics Project<br>'
    'Data Processing: Polars | '
    'Query Engine: DuckDB | '
    'Visualization: Streamlit & Plotly'
    '</div>'
)

st.markdown(
    footer_html,
    unsafe_allow_html=True
)
