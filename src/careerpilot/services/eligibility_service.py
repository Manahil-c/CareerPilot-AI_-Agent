"""
CareerPilot AI - International Job Eligibility

Checks explicit remote-work and sponsorship signals.
Does not independently verify employer eligibility.
"""

import re

from careerpilot.schemas.job import JobRecord
from careerpilot.schemas.candidate import CandidateProfile


def assess_job_eligibility(
    candidate: CandidateProfile,
    job: JobRecord,
) -> dict:

    description = re.sub(
        r"\s+", " ", job.description
    ).casefold()

    remote = (job.remote_type or "unknown").casefold()
    sponsorship = (job.sponsorship or "unknown").casefold()

    # Remote eligibility
    remote_status = "unknown"

    if re.search(
        r"\b(remote worldwide|worldwide remote|"
        r"work from anywhere|remote globally)\b",
        description,
    ):
        remote_status = "potentially_eligible"

    elif remote == "worldwide":
        remote_status = "potentially_eligible"

    elif re.search(
        r"\b(remote (?:us|usa|uk|eu) only|"
        r"must be based in (?:the )?(?:us|usa|uk|eu))\b",
        description,
    ):
        remote_status = "location_restricted"

    elif remote in ("onsite", "hybrid"):
        remote_status = "relocation_or_local_presence_required"

    # Sponsorship eligibility
    sponsorship_status = "unknown"

    if re.search(
        r"\b(no visa sponsorship|"
        r"visa sponsorship not available|"
        r"we do not sponsor visas)\b",
        description,
    ):
        sponsorship_status = "not_offered"

    elif re.search(
        r"\b(visa sponsorship available|"
        r"visa sponsorship provided|"
        r"we sponsor visas)\b",
        description,
    ):
        sponsorship_status = "potentially_available"

    elif sponsorship in ("yes", "available", "provided"):
        sponsorship_status = "potentially_available"

    elif sponsorship in ("no", "not available"):
        sponsorship_status = "not_offered"

    review_notes = []

    if remote_status == "unknown":
        review_notes.append(
            "Confirm whether applicants based in Pakistan are eligible."
        )

    if remote_status == "potentially_eligible":
        review_notes.append(
            "Verify that worldwide remote work includes Pakistan."
        )

    if remote_status == "location_restricted":
        review_notes.append(
            "Check the employer's geographic work restrictions."
        )

    if remote_status == "relocation_or_local_presence_required":
        review_notes.append(
            "Confirm relocation and work authorization requirements."
        )

    if sponsorship_status == "unknown":
        review_notes.append(
            "Confirm whether visa sponsorship is offered."
        )

    if sponsorship_status == "potentially_available":
        review_notes.append(
            "Verify sponsorship for this role and applicant."
        )

    return {
        "candidate_country": candidate.current_country,
        "job_location": job.location,
        "remote_status": remote_status,
        "sponsorship_status": sponsorship_status,
        "eligibility_status": "unverified",
        "review_notes": review_notes,
    }