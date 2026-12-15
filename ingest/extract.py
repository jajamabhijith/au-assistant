"""
AEM-aware extraction for AU Bank's pages (Fix 1, chosen over generic extractors on Dec 6).

- removes comments, scripts, styles, forms, buttons
- removes the header/footer experience fragments (~87% of each page), breadcrumbs, blog-category widget
- KEEPS pop-ups (.popupModule) - they hold product benefits
- tables -> Markdown with the first row as header (the site has no <th>)
- the service-fee page: every fee table is labelled with its account (names live in data attributes)
"""

import json
import re

from bs4 import BeautifulSoup, Comment
from markdownify import markdownify

TRACKING = re.compile(r"googletagmanager|doubleclick|facebook\.com/tr|analytics", re.I)


def breadcrumb_from_jsonld(html):
    """Section path from the page's BreadcrumbList structured data, e.g. 'Home > Interest Rates > FD'."""
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        items = data if isinstance(data, list) else [data]
        for it in items:
            if isinstance(it, dict) and it.get("@type") == "BreadcrumbList":
                parts = sorted(it.get("itemListElement", []), key=lambda x: x.get("position", 0))
                return " > ".join(p.get("name", "").strip() for p in parts)
    return ""


def content_root(html):
    """Parse once. Returns (soup, content element, info dict)."""
    info = {"all_words": 0, "iframes": [], "popups": 0}
    soup = BeautifulSoup(html, "html.parser")
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    # embedded frames: record where they load from before removing them
    for fr in soup.find_all("iframe") + soup.select('[data-original-tag="iframe"]'):
        src = fr.get("src") or fr.get("data-src") or ""
        if not TRACKING.search(src):           # ignore analytics/tag-manager frames
            info["iframes"].append(src or "(no src)")
    for t in soup(["script", "style", "noscript", "svg", "iframe", "template", "form", "button"]):
        t.decompose()
    body = soup.body or soup
    info["all_words"] = len(body.get_text(" ", strip=True).split())
    root = soup.find("main") or soup.body or soup
    for sel in [".cmp-experiencefragment--header", ".cmp-experiencefragment--footer",
                "[class*=breadcrumb]", "header", "footer", "[class*=blogcategories]"]:
        for el in root.select(sel):
            el.decompose()
    info["popups"] = len(root.select(".popupModule"))
    return soup, root, info


def table_to_md(tbl):
    rows = []
    for tr in tbl.find_all("tr"):
        cells = [re.sub(r"\s+", " ", c.get_text(" ", strip=True)).replace("|", "/")
                 for c in tr.find_all(["td", "th"])]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    md = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]   # first row = header
    md += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(md)


def extract(html):
    """Return (markdown text, info)."""
    soup, root, info = content_root(html)
    links = [a.get("href") for a in root.find_all("a", href=True)]
    tables = {}
    for i, tbl in enumerate(root.find_all("table")):
        key = f"TABLEPLACEHOLDER{i}X"
        tables[key] = table_to_md(tbl)
        p = soup.new_tag("p")
        p.string = key
        tbl.replace_with(p)
    info["tables"] = len(tables)
    info["headings"] = len(root.find_all(["h1", "h2", "h3"]))
    info["h1"] = " | ".join(h.get_text(" ", strip=True) for h in root.find_all("h1"))[:200]
    for sup in root.find_all("sup"):          # 1<sup>st</sup> -> 1st
        sup.unwrap()
    md = markdownify(str(root), heading_style="ATX", strip=["a", "img"])
    for key, t in tables.items():
        md = md.replace(key, "\n" + t + "\n")
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = "\n".join(line.rstrip() for line in md.splitlines()).strip()
    info["links"] = links
    return md, info


def clean_spaces(text):
    from core.common.text import clean_spaces as _c
    return _c(text)


def service_fee_md(html):
    """The fee page holds 42 account types in hidden panels; their names are only in data attributes.
    Add a heading per account and per accordion section so every fee table says which account it is for."""
    soup = BeautifulSoup(html, "html.parser")
    names = {li["data-service-id"]: li.get_text(" ", strip=True) for li in soup.select("li[data-service-id]")}
    for li in soup.select("li[data-service-id]"):            # drop the dropdown list itself
        li.decompose()
    for w in soup.select(".servicefeesaccordion__content-wrapper[data-service-id]"):
        sid = w["data-service-id"]
        name = names.get(sid) or sid.replace("-", " ").title()
        h2 = soup.new_tag("h2")
        h2.string = f"{name} - Service Fees and Charges"
        w.insert(0, h2)
        for item in w.select(".servicefeesaccordion__accordion-item"):
            t = item.select_one(".servicefeesaccordion__accordion-title")
            if t:
                h3 = soup.new_tag("h3")
                h3.string = f"{name}: {t.get_text(' ', strip=True)}"
                t.replace_with(h3)
    md, info = extract(str(soup))
    info["breadcrumb"] = breadcrumb_from_jsonld(html)
    return clean_spaces(md), info


def page_title(html):
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def extract_page(url, html):
    """Entry point for the pipeline: (markdown, info) with the right method for the page."""
    if url.rstrip("/").endswith("/service-fee"):
        md, info = service_fee_md(html)
    else:
        md, info = extract(html)
        md = clean_spaces(md)
        info["breadcrumb"] = breadcrumb_from_jsonld(html)
    info["title"] = page_title(html)
    info["words"] = len(md.split())
    return md, info