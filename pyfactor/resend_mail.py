"""Helpers for sending transactional emails via Resend."""

from __future__ import annotations

import os
from typing import Iterable, Sequence

import resend

DEFAULT_FROM_EMAIL = "onboarding@resend.dev"


def get_api_key() -> str:
    """Read the Resend API key from the environment."""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        raise ValueError(
            "RESEND_API_KEY is not set. Add it to the local .env file."
        )
    return api_key


resend.api_key = os.getenv("RESEND_API_KEY")


def send_email(
    to_email: str,
    subject: str,
    html_body: str,
    from_email: str = DEFAULT_FROM_EMAIL,
):
    """Send a single email."""
    resend.api_key = get_api_key()
    return resend.Emails.send(
        {
            "from": from_email,
            "to": [to_email],
            "subject": subject,
            "html": html_body,
        }
    )


def send_bulk_emails(
    emails: Iterable[str],
    subject: str,
    html_body: str,
    from_email: str = DEFAULT_FROM_EMAIL,
):
    """Send the same body to multiple recipients."""
    results = []
    for email in emails:
        result = send_email(email, subject, html_body, from_email=from_email)
        results.append({"email": email, "result": result})
    return results


if __name__ == "__main__":
    recipients = ["smirs0176@gmail.com", "user2@example.com"]
    result = send_bulk_emails(
        recipients,
        "Hello World",
        "<p>Congrats on sending your <strong>first email</strong>!</p>",
    )
    print(result)
