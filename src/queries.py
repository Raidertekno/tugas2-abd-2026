
"""
Reusable DuckDB Query Functions
LinkedIn Job Market Analytics
"""

from datetime import date


# ============================================================
# 1. FILTER HELPERS
# ============================================================

def _normalise_filter(value):

    if value is None:
        return None

    if isinstance(value, str):
        if value.strip().lower() in {"", "all"}:
            return None

    return value


def _build_where_clause(
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
    alias="p",
):

    conditions = []
    params = []

    country = _normalise_filter(country)
    job_type = _normalise_filter(job_type)
    job_level = _normalise_filter(job_level)

    if country is not None:
        conditions.append(
            f"{alias}.search_country = ?"
        )
        params.append(country)

    if job_type is not None:
        conditions.append(
            f"{alias}.job_type = ?"
        )
        params.append(job_type)

    if job_level is not None:
        conditions.append(
            f"{alias}.job_level = ?"
        )
        params.append(job_level)

    if start_date is not None:
        conditions.append(
            f"{alias}.first_seen >= CAST(? AS DATE)"
        )
        params.append(start_date)

    if end_date is not None:
        conditions.append(
            f"{alias}.first_seen < "
            f"CAST(? AS DATE) + INTERVAL 1 DAY"
        )
        params.append(end_date)

    where_sql = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_sql, params


def _filtered_jobs_cte(
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    where_sql, params = _build_where_clause(
        country=country,
        job_type=job_type,
        job_level=job_level,
        start_date=start_date,
        end_date=end_date,
        alias="p",
    )

    cte = f"""
        WITH filtered_jobs AS (
            SELECT p.*
            FROM job_postings p
            {where_sql}
        )
    """

    return cte, params


# ============================================================
# 2. DATABASE VALIDATION
# ============================================================

def validate_database(con):

    return con.execute("""
        SELECT

            (
                SELECT COUNT(*)
                FROM job_postings
            ) AS total_job_postings,

            (
                SELECT COUNT(DISTINCT job_link)
                FROM job_postings
            ) AS unique_job_links,

            (
                SELECT COUNT(*)
                FROM job_skills
            ) AS total_skill_associations,

            (
                SELECT COUNT(DISTINCT skill_norm)
                FROM job_skills
                WHERE skill_norm IS NOT NULL
                  AND TRIM(skill_norm) <> ''
            ) AS total_unique_skills

    """).df()


# ============================================================
# 3. FILTER OPTIONS
# ============================================================

def get_filter_options(con):

    allowed_columns = {
        "search_country",
        "job_type",
        "job_level",
    }

    def distinct_values(column):

        if column not in allowed_columns:
            raise ValueError("Invalid filter column.")

        rows = con.execute(f"""
            SELECT DISTINCT {column}
            FROM job_postings
            WHERE {column} IS NOT NULL
              AND TRIM(CAST({column} AS VARCHAR)) <> ''
            ORDER BY {column}
        """).fetchall()

        return ["All"] + [
            row[0] for row in rows
        ]

    return {
        "countries": distinct_values("search_country"),
        "job_types": distinct_values("job_type"),
        "job_levels": distinct_values("job_level"),
    }


# ============================================================
# 4. DASHBOARD KPI
# ============================================================

def get_kpis(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            COUNT(*) AS total_job_postings,

            COUNT(
                DISTINCT NULLIF(
                    TRIM(company_norm), ''
                )
            ) AS total_companies,

            COUNT(
                DISTINCT NULLIF(
                    TRIM(search_country), ''
                )
            ) AS total_countries,

            (
                SELECT COUNT(DISTINCT s.skill_norm)

                FROM job_skills s

                INNER JOIN filtered_jobs f
                    USING (job_link)

                WHERE s.skill_norm IS NOT NULL
                  AND TRIM(s.skill_norm) <> ''

            ) AS total_unique_skills,

            (
                SELECT COUNT(*)

                FROM job_skills s

                INNER JOIN filtered_jobs f
                    USING (job_link)

            ) AS total_skill_associations

        FROM filtered_jobs

        """,
        params,
    ).df()


# ============================================================
# 5. TOP SKILLS
# ============================================================

def get_top_skills(
    con,
    limit=20,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    limit = max(1, min(int(limit), 100))

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            s.skill_norm AS skill,

            COUNT(DISTINCT s.job_link)
                AS jumlah_lowongan,

            ROUND(
                100.0 * COUNT(DISTINCT s.job_link)
                / NULLIF(
                    (SELECT COUNT(*) FROM filtered_jobs),
                    0
                ),
                2
            ) AS persentase_lowongan

        FROM job_skills s

        INNER JOIN filtered_jobs f
            USING (job_link)

        WHERE s.skill_norm IS NOT NULL
          AND TRIM(s.skill_norm) <> ''

        GROUP BY s.skill_norm

        ORDER BY
            jumlah_lowongan DESC,
            skill ASC

        LIMIT ?

        """,
        params + [limit],
    ).df()


# ============================================================
# 6. COUNTRY DISTRIBUTION
# ============================================================

def get_country_distribution(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            COALESCE(
                NULLIF(TRIM(search_country), ''),
                'Unknown'
            ) AS negara,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        GROUP BY 1

        ORDER BY jumlah_lowongan DESC

        """,
        params,
    ).df()


# ============================================================
# 7. JOB TYPE DISTRIBUTION
# ============================================================

def get_job_type_distribution(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            COALESCE(
                NULLIF(TRIM(job_type), ''),
                'Unknown'
            ) AS jenis_pekerjaan,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        GROUP BY 1

        ORDER BY jumlah_lowongan DESC

        """,
        params,
    ).df()


# ============================================================
# 8. JOB LEVEL DISTRIBUTION
# ============================================================

def get_job_level_distribution(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            COALESCE(
                NULLIF(TRIM(job_level), ''),
                'Unknown'
            ) AS tingkat_pekerjaan,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        GROUP BY 1

        ORDER BY jumlah_lowongan DESC

        """,
        params,
    ).df()


# ============================================================
# 9. TOP COMPANIES
# ============================================================

def get_top_companies(
    con,
    limit=15,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    limit = max(1, min(int(limit), 100))

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            MIN(company) AS perusahaan,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        WHERE company_norm IS NOT NULL
          AND TRIM(company_norm) <> ''

        GROUP BY company_norm

        ORDER BY
            jumlah_lowongan DESC,
            perusahaan ASC

        LIMIT ?

        """,
        params + [limit],
    ).df()


# ============================================================
# 10. TOP JOB POSITIONS
# ============================================================

def get_top_positions(
    con,
    limit=15,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    limit = max(1, min(int(limit), 100))

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            MIN(job_title) AS posisi,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        WHERE job_title_norm IS NOT NULL
          AND TRIM(job_title_norm) <> ''

        GROUP BY job_title_norm

        ORDER BY
            jumlah_lowongan DESC,
            posisi ASC

        LIMIT ?

        """,
        params + [limit],
    ).df()


# ============================================================
# 11. DATE COVERAGE
# ============================================================

def get_date_coverage(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            MIN(first_seen) AS tanggal_awal,

            MAX(first_seen) AS tanggal_akhir,

            COUNT(*) AS total_lowongan

        FROM filtered_jobs

        """,
        params,
    ).df()


# ============================================================
# 12. JOB POSTINGS OVER TIME
# ============================================================

def get_postings_over_time(
    con,
    country=None,
    job_type=None,
    job_level=None,
    start_date=None,
    end_date=None,
):

    cte, params = _filtered_jobs_cte(
        country,
        job_type,
        job_level,
        start_date,
        end_date,
    )

    return con.execute(
        cte + """

        SELECT

            CAST(first_seen AS DATE) AS tanggal,

            COUNT(*) AS jumlah_lowongan

        FROM filtered_jobs

        WHERE first_seen IS NOT NULL

        GROUP BY CAST(first_seen AS DATE)

        ORDER BY tanggal

        """,
        params,
    ).df()
