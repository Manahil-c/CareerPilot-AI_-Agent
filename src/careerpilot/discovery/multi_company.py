from careerpilot.discovery.companies import COMPANY_BOARDS
from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs


def fetch_all_company_jobs() -> dict:
    all_jobs = []
    errors = []

    for company, board_token in COMPANY_BOARDS.items():
        print(f"Searching {company}...")

        try:
            jobs = fetch_greenhouse_jobs(board_token)

            for job in jobs:
                job["company"] = company

            all_jobs.extend(jobs)

            print(f"Found {len(jobs)} jobs at {company}")

        except Exception as error:
            errors.append({
                "company": company,
                "error": str(error),
            })

            print(f"Failed to search {company}: {error}")

    return {
        "total_jobs": len(all_jobs),
        "jobs": all_jobs,
        "errors": errors,
    }


def verify_company_board(board_token: str) -> dict:
    try:
        jobs = fetch_greenhouse_jobs(board_token)

        return {
            "board_token": board_token,
            "valid": True,
            "published_jobs": len(jobs),
        }

    except Exception as error:
        return {
            "board_token": board_token,
            "valid": False,
            "error": str(error),
        }
