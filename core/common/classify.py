"""Content type of a page, from its URL (drives source priority: official pages over blogs/campaigns/legacy)."""

CONTENT_TYPES = ("product", "rates", "charges", "support", "policy", "partner product", "blog", "campaign", "legacy")


def content_type(url: str) -> str:
    u = url.lower()
    if "/blogs/" in u:
        return "blog"
    if "/campaign" in u or "/offer" in u:
        return "campaign"
    if "fincare" in u:
        return "legacy"
    if "/interest-rate" in u:
        return "rates"
    if "service-fee" in u or "schedule-of-charges" in u or "charges-for" in u or "schedule-of-mbl" in u:
        return "charges"
    if "insurance" in u or "future-generali" in u:
        return "partner product"
    if ("/support/" in u or "/faq" in u or "-faq" in u or "/safe-banking" in u or "glossary" in u
            or "report-unauthorised" in u or "deceased-claim" in u):
        return "support"
    if "tnc" in u or "terms" in u or "policy" in u or "disclaimer" in u or "officially-valid-documents" in u:
        return "policy"
    return "product"
