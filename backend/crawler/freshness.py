
from datetime import datetime, timezone


def check_freshness(published_date: str | None) -> dict:
    """Calculate the age of a published source."""

    if not published_date:
        return {
            "published_date": None,
            "age_days": None,
            "freshness": "unknown"
        }

    try:
        published = datetime.fromisoformat(
            published_date.replace("Z", "+00:00")
        )

        if published.tzinfo is None:
            published = published.replace(
                tzinfo=timezone.utc
            )

        now = datetime.now(timezone.utc)

        age_days = (now - published).days

        if age_days < 0:
            status = "future_date"
        elif age_days <= 30:
            status = "recent"
        elif age_days <= 365:
            status = "moderate"
        else:
            status = "old"

        return {
            "published_date": published_date,
            "age_days": age_days,
            "freshness": status
        }

    except (ValueError, TypeError, OverflowError):
        return {
            "published_date": None,
            "age_days": None,
            "freshness": "unknown"
        }
