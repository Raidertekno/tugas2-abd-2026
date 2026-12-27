
"""
Preprocessing Pipeline
LinkedIn Job Market Analytics

Technologies:
- Polars
- Parquet
- Lazy Evaluation
"""

from pathlib import Path
import argparse
import polars as pl


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

POSTINGS_FILE = "linkedin_job_postings.csv"
SKILLS_FILE = "job_skills.csv"

POSTINGS_OUTPUT = "linkedin_job_postings_cleaned.parquet"
SKILLS_OUTPUT = "job_skills_cleaned.parquet"

POSTINGS_TEXT_COLUMNS = [
    "job_link",
    "job_title",
    "company",
    "job_location",
    "search_city",
    "search_country",
    "search_position",
    "job_level",
    "job_type",
]

BOOLEAN_COLUMNS = [
    "got_summary",
    "got_ner",
    "is_being_worked",
]

POSTINGS_REQUIRED_COLUMNS = [
    "job_link",
    "last_processed_time",
    *BOOLEAN_COLUMNS,
    "job_title",
    "company",
    "job_location",
    "first_seen",
    "search_city",
    "search_country",
    "search_position",
    "job_level",
    "job_type",
]

FIRST_SEEN_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S%.f%#z"


# ==================================================
# 2. CSV READER
# ==================================================

def scan_csv(file_path):

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {file_path}"
        )

    return pl.scan_csv(
        file_path,
        infer_schema_length=10000,
        null_values=["", "NULL", "null"],
    )


def validate_columns(lf, required_columns, name):

    actual = set(lf.collect_schema().names())

    missing = sorted(
        set(required_columns) - actual
    )

    if missing:
        raise ValueError(
            f"Kolom {name} tidak lengkap: {missing}"
        )


# ==================================================
# 3. VALIDASI TANGGAL SEBELUM CLEANING
# ==================================================

def validate_date_parsing(input_path):

    lf = scan_csv(input_path)

    first_raw = (
        pl.col("first_seen")
        .cast(pl.String)
        .str.strip_chars()
    )

    datetime_raw = (
        pl.col("last_processed_time")
        .cast(pl.String)
        .str.strip_chars()
    )

    result = lf.select([

        (
            first_raw.is_not_null()
            & (first_raw != "")
            & first_raw.str.to_date(
                format=FIRST_SEEN_FORMAT,
                strict=False
            ).is_null()
        )
        .sum()
        .alias("first_seen_gagal_parse"),

        (
            datetime_raw.is_not_null()
            & (datetime_raw != "")
            & datetime_raw.str.to_datetime(
                format=DATETIME_FORMAT,
                strict=False
            ).is_null()
        )
        .sum()
        .alias("last_processed_gagal_parse"),

        (
            first_raw.is_null()
            | (first_raw == "")
        )
        .sum()
        .alias("first_seen_kosong"),

        (
            datetime_raw.is_null()
            | (datetime_raw == "")
        )
        .sum()
        .alias("last_processed_kosong"),

    ]).collect(engine="streaming").row(
        0,
        named=True
    )

    return {
        key: int(value or 0)
        for key, value in result.items()
    }


# ==================================================
# 4. CLEANING JOB POSTINGS
# ==================================================

def clean_postings(input_path):

    lf = scan_csv(input_path)

    validate_columns(
        lf,
        POSTINGS_REQUIRED_COLUMNS,
        "Job Postings"
    )

    # Membersihkan spasi pada kolom teks
    cleaned = (

        lf

        .with_columns([

            pl.col(c)
            .cast(pl.String)
            .str.strip_chars()
            .alias(c)

            for c in POSTINGS_TEXT_COLUMNS

        ])

        # Mengonversi tanggal dan datetime
        .with_columns([

            pl.col("first_seen")
            .str.to_date(
                format=FIRST_SEEN_FORMAT,
                strict=False
            )
            .alias("first_seen"),

            pl.col("last_processed_time")
            .str.to_datetime(
                format=DATETIME_FORMAT,
                strict=False
            )
            .alias("last_processed_time"),

        ])

        # Mengonversi indikator Boolean
        .with_columns([

            pl.when(
                pl.col(c)
                .cast(pl.String)
                .str.strip_chars()
                .str.to_lowercase()
                .is_in(["t", "true", "1"])
            )
            .then(True)

            .when(
                pl.col(c)
                .cast(pl.String)
                .str.strip_chars()
                .str.to_lowercase()
                .is_in(["f", "false", "0"])
            )
            .then(False)

            .otherwise(None)
            .cast(pl.Boolean)
            .alias(c)

            for c in BOOLEAN_COLUMNS

        ])

        # Normalisasi teks
        .with_columns([

            pl.col("company")
            .str.to_lowercase()
            .alias("company_norm"),

            pl.col("job_title")
            .str.to_lowercase()
            .alias("job_title_norm"),

            pl.col("job_location")
            .str.to_lowercase()
            .alias("job_location_norm"),

            pl.col("search_country")
            .str.to_lowercase()
            .alias("search_country_norm"),

            pl.col("job_level")
            .str.to_lowercase()
            .alias("job_level_norm"),

            pl.col("job_type")
            .str.to_lowercase()
            .alias("job_type_norm"),

        ])

    )

    return cleaned


# ==================================================
# 5. CLEANING JOB SKILLS
# ==================================================

def clean_skills(input_path):

    lf = scan_csv(input_path)

    validate_columns(
        lf,
        ["job_link", "job_skills"],
        "Job Skills"
    )

    tokens = (

        lf

        # Membersihkan job_link
        .with_columns(

            pl.col("job_link")
            .cast(pl.String)
            .str.strip_chars()
            .alias("job_link")

        )

        # Menghapus baris skills NULL
        .filter(
            pl.col("job_skills").is_not_null()
        )

        # Memisahkan daftar skills
        .select([

            "job_link",

            pl.col("job_skills")
            .cast(pl.String)
            .str.split(",")
            .alias("skill_list"),

        ])

        # Mengubah list menjadi baris
        .explode("skill_list")

        # Membersihkan spasi
        .with_columns(

            pl.col("skill_list")
            .str.strip_chars()
            .alias("skill_display")

        )

        # Normalisasi lowercase
        .with_columns(

            pl.col("skill_display")
            .str.to_lowercase()
            .alias("skill_norm")

        )

    )

    # Menghapus token kosong dan duplikasi
    cleaned = (

        tokens

        .filter(

            pl.col("skill_norm").is_not_null()

            & (pl.col("skill_norm") != "")

        )

        .unique(

            subset=[
                "job_link",
                "skill_norm"
            ],

            keep="first",
            maintain_order=False

        )

        .select([

            "job_link",
            "skill_display",
            "skill_norm"

        ])

    )

    return cleaned


# ==================================================
# 6. VALIDASI RELASI DATASET
# ==================================================

def validate_relationships(
    postings_lf,
    skills_lf
):

    # Statistik job postings
    posting_stats = (

        postings_lf

        .select([

            pl.len()
            .alias("total_job_postings"),

            (
                pl.col("job_link").is_null()
                |
                (pl.col("job_link").str.strip_chars() == "")
            )
            .sum()
            .alias("posting_job_link_kosong"),

        ])

        .collect(engine="streaming")
        .row(0, named=True)

    )

    # Statistik job skills
    skill_stats = (

        skills_lf

        .select([

            pl.len()
            .alias("total_asosiasi_skill"),

            (
                pl.col("job_link").is_null()
                |
                (pl.col("job_link").str.strip_chars() == "")
            )
            .sum()
            .alias("skill_job_link_kosong"),

            pl.col("skill_norm")
            .n_unique()
            .alias("total_skill_unik"),

        ])

        .collect(engine="streaming")
        .row(0, named=True)

    )

    # Link postings unik
    posting_links = (

        postings_lf

        .select("job_link")

        .filter(

            pl.col("job_link").is_not_null()

            & (pl.col("job_link").str.strip_chars() != "")

        )

        .unique()

    )

    # Link skills unik
    skill_links = (

        skills_lf

        .select("job_link")

        .filter(

            pl.col("job_link").is_not_null()

            & (pl.col("job_link").str.strip_chars() != "")

        )

        .unique()

    )

    # Jumlah posting dengan link unik
    unique_postings = (

        posting_links

        .select(pl.len())

        .collect(engine="streaming")
        .item()

    )

    # Validasi relasi menggunakan LEFT JOIN
    relation = (

        posting_links

        .join(

            skill_links.with_columns(
                pl.lit(True).alias("has_skills")
            ),

            on="job_link",
            how="left"

        )

        .select([

            pl.len()
            .alias("total_link_postings"),

            pl.col("has_skills")
            .is_not_null()
            .sum()
            .alias("lowongan_memiliki_skills"),

            pl.col("has_skills")
            .is_null()
            .sum()
            .alias("lowongan_tanpa_skills"),

        ])

        .collect(engine="streaming")
        .row(0, named=True)

    )

    # Validasi skills tanpa pasangan postings
    unmatched = (

        skill_links

        .join(
            posting_links,
            on="job_link",
            how="anti"
        )

        .select(

            pl.len().alias(
                "skills_tanpa_pasangan_postings"
            )

        )

        .collect(engine="streaming")
        .item()

    )

    total_postings = int(
        posting_stats["total_job_postings"] or 0
    )

    unique_postings = int(
        unique_postings or 0
    )

    result = {

        "total_job_postings":
            total_postings,

        "job_link_unik":
            unique_postings,

        "duplikasi_job_link_postings":
            total_postings - unique_postings,

        "posting_job_link_kosong":
            int(posting_stats["posting_job_link_kosong"] or 0),

        "total_asosiasi_skill":
            int(skill_stats["total_asosiasi_skill"] or 0),

        "total_skill_unik":
            int(skill_stats["total_skill_unik"] or 0),

        "skill_job_link_kosong":
            int(skill_stats["skill_job_link_kosong"] or 0),

        "lowongan_memiliki_skills":
            int(relation["lowongan_memiliki_skills"] or 0),

        "lowongan_tanpa_skills":
            int(relation["lowongan_tanpa_skills"] or 0),

        "skills_tanpa_pasangan_postings":
            int(unmatched or 0),

    }

    return result


# ==================================================
# 7. EXPORT PARQUET
# ==================================================

def export_parquet(
    lazy_frame,
    output_path,
    dataset_name
):

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print(f"\nEXPORT {dataset_name}")
    print("=" * 60)

    lazy_frame.sink_parquet(
        output_path,
        compression="zstd",
        engine="streaming"
    )

    if not output_path.is_file():

        raise RuntimeError(
            f"File Parquet gagal dibuat: {output_path}"
        )

    size_mb = (
        output_path.stat().st_size
        / (1024 ** 2)
    )

    print("Berhasil:", output_path)
    print(f"Ukuran: {size_mb:.2f} MB")


# ==================================================
# 8. VALIDASI PARQUET
# ==================================================

def validate_parquet(
    file_path,
    expected_columns
):

    if not file_path.is_file():

        raise FileNotFoundError(
            f"File Parquet tidak ditemukan: {file_path}"
        )

    lf = pl.scan_parquet(file_path)

    columns = lf.collect_schema().names()

    missing = sorted(
        set(expected_columns) - set(columns)
    )

    if missing:

        raise RuntimeError(
            f"Skema Parquet tidak lengkap: {missing}"
        )

    count = (

        lf.select(
            pl.len().alias("total_baris")
        )

        .collect(engine="streaming")
        .item()

    )

    return int(count)


# ==================================================
# 9. MAIN PIPELINE
# ==================================================

def run_pipeline(
    raw_dir=DEFAULT_RAW_DIR,
    output_dir=DEFAULT_OUTPUT_DIR
):

    raw_dir = Path(raw_dir).resolve()
    output_dir = Path(output_dir).resolve()

    postings_input = raw_dir / POSTINGS_FILE
    skills_input = raw_dir / SKILLS_FILE

    postings_output = output_dir / POSTINGS_OUTPUT
    skills_output = output_dir / SKILLS_OUTPUT

    print("=" * 60)
    print("LINKEDIN JOB MARKET ANALYTICS")
    print("PREPROCESSING PIPELINE")
    print("=" * 60)

    print("Project:", PROJECT_ROOT)
    print("Polars:", pl.__version__)

    # ----------------------------------------------
    # STEP 1. VALIDASI TANGGAL
    # ----------------------------------------------

    print("\nVALIDASI TANGGAL DAN DATETIME")

    date_validation = validate_date_parsing(
        postings_input
    )

    for key, value in date_validation.items():

        print(f"{key}: {value:,}")

    if (
        date_validation["first_seen_gagal_parse"] > 0
        or
        date_validation["last_processed_gagal_parse"] > 0
    ):

        raise RuntimeError(
            "Terdapat tanggal atau datetime yang gagal diproses."
        )

    # ----------------------------------------------
    # STEP 2. CLEANING
    # ----------------------------------------------

    print("\nMEMBANGUN DATASET BERSIH")

    postings = clean_postings(
        postings_input
    )

    skills = clean_skills(
        skills_input
    )

    print("Cleaning job postings berhasil dibangun.")
    print("Cleaning job skills berhasil dibangun.")

    # ----------------------------------------------
    # STEP 3. VALIDASI RELASI
    # ----------------------------------------------

    print("\nVALIDASI RELASI DATASET")
    print("=" * 60)

    relation = validate_relationships(
        postings,
        skills
    )

    for key, value in relation.items():

        print(f"{key}: {value:,}")

    # Validasi job_link kosong
    if relation["posting_job_link_kosong"] > 0:

        raise RuntimeError(
            "Terdapat job_link kosong pada job postings."
        )

    if relation["skill_job_link_kosong"] > 0:

        raise RuntimeError(
            "Terdapat job_link kosong pada job skills."
        )

    # Validasi duplikasi posting
    if relation["duplikasi_job_link_postings"] > 0:

        raise RuntimeError(
            "Terdapat job_link duplikat pada job postings."
        )

    # Validasi relasi
    if relation["skills_tanpa_pasangan_postings"] > 0:

        raise RuntimeError(
            "Terdapat skills tanpa pasangan job postings."
        )

    if relation["total_asosiasi_skill"] == 0:

        raise RuntimeError(
            "Dataset job skills kosong."
        )

    # ----------------------------------------------
    # STEP 4. EXPORT JOB POSTINGS
    # ----------------------------------------------

    export_parquet(
        postings,
        postings_output,
        "JOB POSTINGS"
    )

    # ----------------------------------------------
    # STEP 5. EXPORT JOB SKILLS
    # ----------------------------------------------

    export_parquet(
        skills,
        skills_output,
        "JOB SKILLS"
    )

    # ----------------------------------------------
    # STEP 6. VALIDASI HASIL EXPORT
    # ----------------------------------------------

    print("\nVALIDASI FILE PARQUET")
    print("=" * 60)

    postings_count = validate_parquet(

        postings_output,

        POSTINGS_REQUIRED_COLUMNS + [

            "company_norm",
            "job_title_norm",
            "job_location_norm",
            "search_country_norm",
            "job_level_norm",
            "job_type_norm"

        ]

    )

    skills_count = validate_parquet(

        skills_output,

        [
            "job_link",
            "skill_display",
            "skill_norm"
        ]

    )

    print(
        f"Total Job Postings: {postings_count:,}"
    )

    print(
        f"Total Skill Associations: {skills_count:,}"
    )

    # ----------------------------------------------
    # STEP 7. VALIDASI KONSISTENSI JUMLAH
    # ----------------------------------------------

    if postings_count != relation["total_job_postings"]:

        raise RuntimeError(
            "Jumlah job postings berubah setelah export."
        )

    if skills_count != relation["total_asosiasi_skill"]:

        raise RuntimeError(
            "Jumlah skill associations berubah setelah export."
        )

    # ----------------------------------------------
    # STEP 8. FINAL REPORT
    # ----------------------------------------------

    print("\n" + "=" * 60)
    print("PREPROCESSING FINAL REPORT")
    print("=" * 60)

    print(
        f"Total Job Postings      : {postings_count:,}"
    )

    print(
        f"Unique Job Links        : {relation['job_link_unik']:,}"
    )

    print(
        f"Total Skill Associations: {skills_count:,}"
    )

    print(
        f"Unique Skills           : {relation['total_skill_unik']:,}"
    )

    print(
        f"Jobs With Skills        : {relation['lowongan_memiliki_skills']:,}"
    )

    print(
        f"Jobs Without Skills     : {relation['lowongan_tanpa_skills']:,}"
    )

    print(
        f"Unmatched Skill Links   : {relation['skills_tanpa_pasangan_postings']:,}"
    )

    print("\n" + "=" * 60)
    print("PREPROCESSING BERHASIL!")
    print("=" * 60)

    return relation


# ==================================================
# 10. COMMAND LINE EXECUTION
# ==================================================

def main():

    parser = argparse.ArgumentParser(
        description="LinkedIn Job Market Preprocessing"
    )

    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR
    )

    args = parser.parse_args()

    run_pipeline(
        raw_dir=args.raw_dir,
        output_dir=args.output_dir
    )


if __name__ == "__main__":

    main()
