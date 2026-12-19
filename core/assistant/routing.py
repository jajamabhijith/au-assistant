"""
Routing (Day 3, step 6): special cases before / alongside the grounded answer.

Fixed reply - no search, no model call:
  greeting      'hi', 'namaste'                         -> welcome + example questions
  thanks        'thanks', 'dhanyavad', 'bye'            -> short reply
  out_of_scope  weather, cricket, films ...             -> 'only AU Bank topics'
  no_advice     stock tips, crypto, 'which shares'      -> 'no investment advice; here is what AU offers'
  personal      'my balance', 'my statement', 'my transactions' (the customer's own data, not how-to)
                -> we can't see accounts: AU 0101 app / net banking / customer care

Grounded answer + action buttons:
  urgent        lost / stolen card, fraud, unauthorised transaction, hacked  -> customer care first, report page
  complaint     complaint, grievance, escalate, ombudsman                     -> raise-complaint page, customer care
  service       change mobile / address / email, update KYC, nominee, close account -> contact options
  apply         open / apply for an account, card, loan, FD               -> the product page the answer cites
  answer        everything else

Detection runs on the masked message AND the English search query (Hindi/Hinglish are rewritten to English).
Every action URL is checked against the crawled pages (must exist, not removed) - a link AU doesn't have is never
shown. Customer care is a phone link.
"""

import re
from dataclasses import dataclass, field

from core.answering.replies import CARE

SITE = "https://www.au.bank.in"
CARE_ACTION = {"label": "Call customer care", "url": "tel:" + CARE.replace(" ", ""), "kind": "call"}
CANDIDATE_LINKS = {           # checked against the pages table; missing ones are dropped
    "report": [SITE + "/report-unauthorised-transactions"],
    "complaint": [SITE + "/support/contact-us/raise-complaint", SITE + "/support/contact-us/grievance-redressal",
                  SITE + "/grievance-redressal"],
    "contact": [SITE + "/support/contact-us", SITE + "/contact-us"],
    "app": [SITE + "/personal-banking/digital-banking/au-0101-mobile-banking-app",
            SITE + "/personal-banking/digital-banking/au-0101"],
    "netbanking": [SITE + "/personal-banking/digital-banking/au-0101/au-0101-netbanking"],
    "video": [SITE + "/personal-banking/digital-banking/video-banking", SITE + "/video-banking"],
    "safe": [SITE + "/safe-banking"],
}
LABELS = {"report": "Report unauthorised transaction", "complaint": "Raise a complaint", "contact": "Contact us",
          "app": "AU 0101 app", "netbanking": "AU 0101 NetBanking", "video": "Video banking",
          "safe": "Safe banking tips", "apply": "Go to the product page"}

FIXED = {"greeting", "thanks", "out_of_scope", "no_advice", "personal", "clarify"}

GREETING = re.compile(r"^\s*(hi+|hello+|hey+|hii+|namaste|namaskar|good\s+(morning|afternoon|evening)|hola|yo|"
                      r"नमस्ते|नमस्कार|हेलो)\b[\s!.,]*(there|ji|sir|madam|bot|auro)?[\s!.?]*$", re.I)
THANKS = re.compile(r"^\s*(thanks?|thank\s+you|thx|ty|dhanyavaa?d|shukriya|ok(ay)?\s+thanks?|bye|goodbye|"
                    r"धन्यवाद|शुक्रिया)\b[\s!.,]*(so\s+much|a\s+lot|ji|bye)?[\s!.]*$", re.I)
OUT_OF_SCOPE = re.compile(
    r"\b(weather|temperature\s+(in|today)|cricket|ipl|match\s+score|football|movie|film|song|lyrics|recipe|"
    r"horoscope|astrology|joke|poem|politics|election|prime\s+minister|write\s+(a\s+)?(code|program|essay)|"
    r"python\s+code)\b", re.I)
INVESTMENT_TIPS = re.compile(r"\b(which\s+(stocks?|shares?|crypto\w*|coins?)|stock\s+tips?|share\s+price|"
                             r"shares?\s+to\s+buy|(should|can)\s+i\s+(buy|invest\s+in)\s+(stocks?|shares?|crypto\w*|"
                             r"bitcoin)|multibagger|intraday\s+tips?)\b", re.I)    # 'does AU offer crypto?' is NOT advice
HOW_TO = re.compile(r"\b(how|kaise|kaisa|steps?|process|procedure|where\s+can|can\s+i|what\s+is\s+the\s+way)\b|कैसे", re.I)
PERSONAL = re.compile(
    r"\b(my|mera|meri|mere|mujhe\s+mera)\b.{0,25}\b(balance|statement|transactions?|last\s+\d+\s+transactions|"
    r"emi\s+(due|amount)|loan\s+(status|balance|outstanding)|application\s+status|credit\s+limit|reward\s+points?\s+balance|"
    r"cibil|credit\s+score)\b|\bcheck\s+(my\s+)?balance\b|\bbalance\s+(kitna|batao|check)\b|मेरा\s+बैलेंस|मेरी\s+शेष", re.I)
# Dec 19 (benchmark B327): "What if my balance is 15 lakh?" is a rate question with an example amount, not a request
# to see the account - a condition ('if', 'agar') or a stated amount ('balance is 15 lakh') means it is hypothetical
HYPOTHETICAL = re.compile(r"\b(what\s+if|if|suppose|assuming|agar|maan\s+lo|maan\s+lijiye)\b|अगर|मान\s+लीजिए"
                          r"|\bbalance\s+(is|of|hai|ho|rakh\w*)\s+(rs\.?|inr|₹)?\s*\d", re.I)
URGENT = re.compile(r"\b(lost|stolen|theft|misplaced|fraud|scam|hacked|unauthori[sz]ed|phishing|cheated|"
                    r"money\s+(debited|deducted|gone)\s+without|kho\s+gaya|kho\s+gayi|chori|dhokha)\b|खो\s+गया|चोरी|धोखा", re.I)
COMPLAINT = re.compile(r"\b(complaint|complain|grievance|escalat\w*|ombudsman|not\s+resolved|shikayat)\b|शिकायत", re.I)
SERVICE = re.compile(
    r"\b(change|update|modify|correct|add|link)\b.{0,25}\b(mobile|phone|number|address|email|kyc|pan|aadhaa?r|nominee|"
    r"name|signature|dob|date\s+of\s+birth)\b|\bre-?kyc\b|\bclose\s+(my\s+)?(account|fd|card)\b|\bbadalna\b", re.I)
APPLY = re.compile(r"\b(apply|open|opening|get)\b.{0,20}\b(account|card|loan|fd|fixed\s+deposit|rd|locker|demat)\b"
                   r"|\b(account|khata)\s+kholna\b", re.I)


# Dec 19 (benchmark B320 'limit kitna hai?', B325 'शुल्क कितना है?'): a short question that asks for a fee / limit /
# rate / documents but names no product, with no earlier conversation, was answered by guessing a product.
ATTRIBUTE = re.compile(r"\b(fees?|charges?|limits?|rates?|interest|byaj|shulk|balance|documents?|eligibility|eligible|"
                       r"apply|close|cancel|tenure|penalty|kitna|kitni)\b|शुल्क|सीमा|ब्याज|दर|दस्तावेज़|बैलेंस|आवेदन|बंद", re.I)
# every word of a vague question is one of these; any other word (a product, 'repo', 'DICGC', 'Zenith') makes it specific
VAGUE_WORDS = set("""what whats is are the a an how do i can to for my me of it its which required needed need much many
does charge charges fee fees annual joining limit limits rate rates interest minimum balance documents document
eligibility eligible apply close cancel stop kitna kitni hai kya kaise kare karu karein lagta lagega lagti tenure
penalty byaj shulk please tell batao bataiye""".split()) | {"क्या", "है", "कितना", "कितनी", "शुल्क", "सीमा", "ब्याज",
                                                            "दर", "दस्तावेज़", "न्यूनतम", "बैलेंस", "कैसे", "करें",
                                                            "आवेदन", "बंद", "लगता", "लगेगा", "बताइए"}
VAGUE_MAX_WORDS = 6


def is_vague(masked: str, search_query: str, history: list | None) -> bool:
    """A short attribute question that names nothing ('limit kitna hai?', 'शुल्क कितना है?', 'How do I apply?'),
    with nothing earlier in the conversation to resolve it."""
    if history:
        return False
    words = [w.lower() for w in re.findall(r"[\w\u0900-\u097F]+", masked)]
    return 0 < len(words) <= VAGUE_MAX_WORDS and bool(ATTRIBUTE.search(masked)) and all(w in VAGUE_WORDS for w in words)


@dataclass
class Route:
    name: str
    fixed: bool = False
    actions: list[dict] = field(default_factory=list)


def detect(masked: str, search_query: str) -> str:
    text = f"{masked}\n{search_query}"
    if GREETING.match(masked):
        return "greeting"
    if THANKS.match(masked):
        return "thanks"
    if URGENT.search(text):
        return "urgent"                       # before 'personal': 'my card is stolen' is urgent, not a data request
    if PERSONAL.search(text) and not HOW_TO.search(text) and not HYPOTHETICAL.search(text):
        return "personal"
    if INVESTMENT_TIPS.search(text):
        return "no_advice"
    if OUT_OF_SCOPE.search(text):
        return "out_of_scope"
    if COMPLAINT.search(text):
        return "complaint"
    if SERVICE.search(text):
        return "service"
    if APPLY.search(text):
        return "apply"
    return "answer"


ROUTE_ACTIONS = {
    "urgent": ["care", "report", "safe"],
    "complaint": ["complaint", "care", "contact"],
    "service": ["video", "app", "contact", "care"],
    "personal": ["app", "netbanking", "care"],
    "apply": ["apply", "contact"],
}


class Router:
    def __init__(self, settings=None, connect=None, verify: bool = True):
        self.links: dict[str, str] = {}
        if verify:
            from core.db import connect as db_connect
            conn_factory = connect or (lambda: db_connect(settings))
            wanted = [u for urls in CANDIDATE_LINKS.values() for u in urls]
            with conn_factory() as conn:
                live = {r[0] for r in conn.execute(
                    "SELECT url FROM pages WHERE url = ANY(%s) AND removed_at IS NULL", (wanted,)).fetchall()}
        else:
            live = {u for urls in CANDIDATE_LINKS.values() for u in urls}
        for key, urls in CANDIDATE_LINKS.items():
            hit = next((u for u in urls if u in live), None)
            if hit:
                self.links[key] = hit

    def route(self, masked: str, search_query: str, history: list | None = None) -> Route:
        name = detect(masked, search_query)
        if name == "answer" and is_vague(masked, search_query, history):
            name = "clarify"
        return Route(name, fixed=name in FIXED, actions=self.actions(name))

    def actions(self, name: str, cited_url: str | None = None) -> list[dict]:
        out = []
        for key in ROUTE_ACTIONS.get(name, []):
            if key == "care":
                out.append(dict(CARE_ACTION))
            elif key == "apply":
                if cited_url:
                    out.append({"label": LABELS["apply"], "url": cited_url, "kind": "link"})
            elif key in self.links:
                out.append({"label": LABELS[key], "url": self.links[key], "kind": "link"})
        return out