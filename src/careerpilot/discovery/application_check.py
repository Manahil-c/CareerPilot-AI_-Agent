from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup


def check_application_page(url: str) -> dict:

    checked_at = datetime.now(timezone.utc).isoformat()

    try:
        response = httpx.get(
            url,
            timeout=20.0,
            follow_redirects=True,
        )

        status_code = response.status_code

        if status_code != 200:
            return {
                "application_status": "unverified",
                "http_status": status_code,
                "checked_at": checked_at,
                "reason": "Application page did not return HTTP 200.",
            }

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        forms = soup.find_all("form")

        inputs = soup.find_all(
            ["input", "textarea", "select"]
        )

        page_text = soup.get_text(
            " ",
            strip=True,
        ).casefold()

        apply_text_found = (
            "apply for this job" in page_text
            or "submit application" in page_text
        )

        has_form = len(forms) > 0
        has_inputs = len(inputs) >= 3

        if has_form and has_inputs and apply_text_found:
            application_status = "form_detected"

            reason = (
                "Application form and application-related "
                "text detected in the official job page HTML."
            )

        else:
            application_status = "page_accessible"

            reason = (
                "Job page is accessible, but an application "
                "form could not be confidently detected."
            )

        return {
            "application_status": application_status,
            "http_status": status_code,
            "checked_at": checked_at,
            "form_count": len(forms),
            "input_count": len(inputs),
            "apply_text_found": apply_text_found,
            "reason": reason,
        }

    except httpx.RequestError as error:
        return {
            "application_status": "unverified",
            "http_status": None,
            "checked_at": checked_at,
            "reason": str(error),
        }