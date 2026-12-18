"""
One charge across every account (Dec 18).

The Service Fee page has a separate schedule for each of its ~42 accounts. A question like "What are the RTGS
charges?" names no account, and 8 sources can only hold a few of them - so answers listed 4-8 accounts and
sometimes said "all". When a charge question names no account, search builds ONE extra source: the matching
row from every account's tables, grouped by amount, plus the accounts whose schedule doesn't list it.

    "RTGS charges"  ->  | RTGS - Branch | INR 10 per transaction | 31 accounts: AU Digital ..., ... |
                        | RTGS - Branch | Free                   |  4 accounts: AU Royale ..., ...   |
General logic only: the charge words come from the question, the rows from the tables.
"""

import re

from core.retrieval.ranking import FEE_SUFFIX, product_name

MIN_ACCOUNTS = 3          # fewer matching accounts: the normal sources already cover it
MAX_GROUPS = 20          # beyond this the table stops being readable; the normal sources answer instead

# Words that say "a charge" or "which accounts", not WHICH charge. Channel words (online, branch) are kept
# out of the required words: the rows show both channels and the answer can pick.
NOT_CHARGE_WORDS = {
    "charge", "charges", "charged", "fee", "fees", "cost", "costs", "price", "pricing", "tariff", "tariffs",
    "amount", "much", "how", "what", "which", "all", "every", "each", "various", "different", "type", "types",
    "variant", "variants", "account", "accounts", "savings", "saving", "current", "list", "show", "tell", "give",
    "applicable", "apply", "per", "transaction", "transactions", "bank", "au", "small", "finance", "customer",
    "customers", "kitna", "kya", "hai", "lagta", "lagega", "online", "branch", "internet", "mobile", "net",
    "banking", "app", "via", "through", "both", "options", "option", "service", "services", "schedule", "rs",
    "inr", "rupees", "only", "also", "do", "does", "is", "are", "there", "any", "my", "me", "i", "for",
}
CHANNEL_WORDS = {"online", "branch", "internet", "mobile", "net", "app"}


def prefix(word: str) -> str:
    """Crude stem shared by query and rows: 'maintaining'/'maintenance' -> 'maint', 'alerts' -> 'alert'."""
    w = word.lower()
    if len(w) >= 7:
        return w[:5]
    return w[:-1] if len(w) > 4 and w.endswith("s") else w


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def charge_words(question: str) -> list[str]:
    """Which charge the question is about: 'What are the RTGS charges for all accounts?' -> ['rtgs']."""
    from core.common.text import STOP
    out = []
    for w in words(question):
        if w in NOT_CHARGE_WORDS or w in STOP or (len(w) < 2 and not w.isdigit()):
            continue
        p = prefix(w)
        if p not in out:
            out.append(p)
    return out


def tsquery(prefixes: list[str]) -> str:
    """Every charge word, as a prefix: 'rtgs:* & maint:*' ('simple' config, so plurals need the prefix)."""
    return " & ".join(f"{p}:*" for p in prefixes)


def table_rows(text: str) -> tuple[list[str], list[list[str]]]:
    """Markdown table -> (header cells, row cells). Separator lines and non-table lines are skipped."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip().startswith("|")]
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in lines]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{2,}:?", x or "--") for x in c)]
    if not cells:
        return [], []
    return cells[0], cells[1:]


def matches(prefixes: list[str], text: str) -> bool:
    have = words(text)
    return all(any(w.startswith(p) for w in have) for p in prefixes)


def account_of(name_or_chunk) -> str:
    """'Service Fees > AU Value Savings Account' (heading path) -> 'AU Value Savings Account'."""
    name = product_name(name_or_chunk) if isinstance(name_or_chunk, dict) else name_or_chunk
    return (name or "").split(" > ")[-1].strip()


def section_of(heading: str) -> str:
    """'... > AU Value Savings Account: Payment And Collection Services' -> 'Payment And Collection Services'."""
    last = (heading or "").split(" > ")[-1]
    return last.split(": ", 1)[1] if ": " in last else ""


def amount_text(header: list[str], cells: list[str]) -> str:
    """The row's amount cells; with several amount columns, each says which column it is."""
    values = [(h, c) for h, c in zip(header[1:], cells[1:], strict=False) if c and c not in {"-", "–"}]
    if len(values) <= 1:
        return values[0][1] if values else ""
    return "; ".join(f"{h}: {c}" if h else c for h, c in values)


NO_CHARGE = re.compile(r"^(nil|free|no charges?|zero|inr 0|rs\.? ?0|₹ ?0|not chargeable|waived)$", re.I)


def amount_key(amount: str) -> str:
    """Same amount, different wording, one group: 'NIL' / 'Free' / 'No charge' -> 'free'."""
    a = re.sub(r"\s+", " ", amount).strip().rstrip(".")
    return "free" if NO_CHARGE.match(a) else a.lower()


def most_common(values):
    values = [v for v in values if v]
    return max(set(values), key=values.count) if values else None


def build(question: str, chunks: list[dict], all_accounts: list[str]) -> dict | None:
    """The extra source (a chunk-like dict) for a charge across all accounts, or None."""
    want = charge_words(question)
    if not want:
        return None
    groups: dict[tuple[str, str], dict] = {}
    found: set[str] = set()
    for c in chunks:
        if FEE_SUFFIX not in (c.get("heading") or ""):
            continue
        account = account_of(c)
        section = section_of(c["heading"])
        header, rows = table_rows(c.get("text", ""))
        for cells in rows:
            if not cells or not matches(want, f"{section} {' '.join(cells)}"):
                continue
            label = cells[0] if matches(want, " ".join(cells)) else f"{section}: {cells[0]}"   # section only if needed
            amount = amount_text(header, cells)
            if not amount:
                continue
            key = (re.sub(r"\s+", " ", label.lower()), amount_key(amount))
            g = groups.setdefault(key, {"label": label, "amount": "Free (NIL)" if key[1] == "free" else amount,
                                        "accounts": []})
            if account not in g["accounts"]:
                g["accounts"].append(account)
            found.add(account)
    if len(found) < MIN_ACCOUNTS or len(groups) > MAX_GROUPS:
        return None
    ordered = sorted(groups.values(), key=lambda g: (g["label"].lower(), -len(g["accounts"])))
    listed = sorted({account_of(a) for a in all_accounts} | found)
    missing = [a for a in listed if a not in found]
    first = next(c for c in chunks if FEE_SUFFIX in (c.get("heading") or ""))
    lines = [f"This source lists the matching charge from EVERY account's schedule on the Service Fee page "
             f"({len(listed)} accounts on the page; {len(found)} list this charge).", "",
             "| Charge | Amount | Accounts |", "|---|---|---|"]
    for g in ordered:
        names = ", ".join(sorted(g["accounts"]))
        lines.append(f"| {g['label']} | {g['amount']} | {len(g['accounts'])}: {names} |")
    if missing:
        lines += ["", f"Accounts whose schedule does not list this charge ({len(missing)}): {', '.join(missing)}."]
    used = [c for c in chunks if FEE_SUFFIX in (c.get("heading") or "") and account_of(c) in found]
    effective = most_common([c.get("effective_date") for c in used])
    checked = most_common([c.get("checked_date") for c in used])
    asked = " ".join(w for w in words(question) if prefix(w) in want)
    heading = f"Service Fee page > {asked.upper() or 'This'} charges ACROSS ALL ACCOUNTS"
    title = re.sub(r"\s*\|.*$", "", first.get("title") or "Service Fees").strip()
    meta = "Type: charges" + (f" | Effective: {effective}" if effective else "") + \
        (f" | Checked: {checked}" if checked else "")
    return {
        "id": -1, "url": first["url"], "title": first.get("title") or "Service Fees",
        "heading": heading, "kind": "table", "content_type": "charges",
        "effective_date": effective, "checked_date": checked,
        "header": f"Page: {title}\nSection: {heading}\n{meta}",
        "text": "\n".join(lines), "score": 1.0, "similarity": None, "meaning_rank": None,
        "keyword_rank": None, "table_rank": None, "across_accounts": len(found),
    }