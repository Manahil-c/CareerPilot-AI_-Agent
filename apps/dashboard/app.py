import os
from datetime import datetime

import httpx
import streamlit as st


API_URL = os.getenv(
    "CAREERPILOT_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


st.set_page_config(
    page_title="CareerPilot AI",
    page_icon="🌍",
    layout="wide",
)


def format_status(value):
    if not value:
        return "Unknown"

    return str(value).replace("_", " ").title()


def format_date(value):
    if not value:
        return "Not available"

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).strftime("%d %b %Y, %H:%M UTC")
    except (ValueError, TypeError):
        return str(value)


def fetch_recommendations(country, limit):
    response = httpx.get(
        f"{API_URL}/jobs/recommend",
        params={
            "country": country,
            "limit": limit,
        },
        timeout=120.0,
    )

    response.raise_for_status()
    return response.json()


def show_job(job):
    title = job.get("title") or "Untitled position"
    company = job.get("company") or "Unknown company"

    with st.container(border=True):
        st.subheader(f"{title}")

        st.caption(
            f"{company} | "
            f"{job.get('location') or 'Location unknown'}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Career Priority",
                job.get("international_priority_score", "N/A"),
            )

        with col2:
            st.metric(
                "Remote Eligibility",
                format_status(
                    job.get("remote_eligibility")
                ),
            )

        with col3:
            st.metric(
                "Sponsorship",
                format_status(
                    job.get("sponsorship")
                ),
            )

        st.write(
            "**Career level:**",
            format_status(job.get("seniority")),
        )

        st.write(
            "**Vacancy status:**",
            format_status(job.get("availability")),
        )

        st.write(
            "**Application status:**",
            format_status(job.get("application_status")),
        )

        st.write(
            "**Last checked:**",
            format_date(
                job.get("application_checked_at")
                or job.get("availability_checked_at")
            ),
        )

        with st.expander("Eligibility and verification details"):
            st.write(
                "**Remote evidence:**",
                job.get("remote_reason") or "Not available",
            )

            st.write(
                "**Sponsorship evidence:**",
                job.get("sponsorship_reason") or "Not available",
            )

            st.write(
                "**Application evidence:**",
                job.get("application_reason") or "Not available",
            )

            st.write(
                "**Published listing:**",
                job.get("availability_reason") or "Not available",
            )

        official_url = job.get("official_url")

        if official_url and official_url.startswith(
            ("https://", "http://")
        ):
            st.link_button(
                "Open Official Application",
                official_url,
            )


st.title("🌍 CareerPilot AI")

st.write(
    "Your international job discovery and "
    "career intelligence dashboard."
)

st.info(
    "Results are preliminary. Published vacancies and "
    "detected application forms do not guarantee that "
    "applications are open or that you meet work "
    "authorization requirements."
)


with st.sidebar:
    st.header("Search Preferences")

    country = st.text_input(
        "Your current country",
        value="Pakistan",
    )

    limit = st.slider(
        "Number of jobs",
        min_value=1,
        max_value=50,
        value=10,
    )

    remote_filter = st.selectbox(
        "Remote eligibility",
        [
            "All",
            "Potentially Eligible",
            "Needs Verification",
            "Unknown",
        ],
    )

    search_button = st.button(
        "Find Jobs",
        type="primary",
        use_container_width=True,
    )


if "recommendations" not in st.session_state:
    st.session_state.recommendations = []

if "search_summary" not in st.session_state:
    st.session_state.search_summary = {}


if search_button:
    with st.spinner(
        "Searching company career websites and "
        "checking vacancies..."
    ):
        try:
            result = fetch_recommendations(
                country,
                limit,
            )

            st.session_state.recommendations = result.get(
                "recommendations", []
            )

            st.session_state.search_summary = result

        except httpx.RequestError as error:
            st.error(
                "Could not connect to CareerPilot API. "
                "Make sure FastAPI is running."
            )
            st.caption(str(error))

        except httpx.HTTPStatusError as error:
            st.error(
                f"CareerPilot API returned an error: "
                f"{error.response.status_code}"
            )

        except (ValueError, TypeError):
            st.error(
                "The API returned an unexpected response."
            )


jobs = st.session_state.recommendations
summary = st.session_state.search_summary


if summary:
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Discovered",
        summary.get("total_discovered", 0),
    )

    col2.metric(
        "Shortlisted",
        summary.get("total_shortlisted", 0),
    )

    col3.metric(
        "Published in Snapshot",
        summary.get("total_verified", 0),
    )

    errors = summary.get("errors") or []

    if errors:
        st.warning(
            "Some company job sources could not be searched."
        )

        with st.expander("Source errors"):
            st.json(errors)


if remote_filter != "All":
    selected_status = remote_filter.lower().replace(
        " ",
        "_",
    )

    jobs = [
        job
        for job in jobs
        if job.get("remote_eligibility") == selected_status
    ]


if jobs:
    st.subheader(f"Job Opportunities ({len(jobs)})")

    for job in jobs:
        show_job(job)

elif summary:
    st.warning(
        "No recommendations match the selected filters."
    )

else:
    st.write(
        "Select your preferences and click "
        "**Find Jobs** to begin."
    )


st.divider()

st.caption(
    "CareerPilot AI | Local development prototype | "
    "Official-source job discovery and preliminary matching"
)