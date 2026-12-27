"""Turn a CSEE school page into tables. Candidate numbers are dropped."""
import re
import pandas as pd
from bs4 import BeautifulSoup

DIVS = ["I", "II", "III", "IV", "0"]

def rows(table):
    return [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            for tr in table.find_all("tr")]

def parse_csee(html):
    soup = BeautifulSoup(html, "lxml")
    tables = [rows(t) for t in soup.find_all("table")]
    cand = next((t for t in tables if t and t[0][:1] == ["CNO"]), None)
    summary = next((t for t in tables if t and t[0][:1] == ["SEX"]), None)
    if cand is None or summary is None:
        raise ValueError("Page layout not recognised")

    candidates, subjects = [], []
    for i, r in enumerate((r for r in cand[1:] if len(r) >= 5), start=1):
        _, sex, points, div, detail = r[:5]
        candidates.append({"id": i, "sex": sex, "points": points, "division": div})
        for name, grade in re.findall(r"([A-Z][A-Za-z0-9/&. ]*?)\s*-\s*'([^']*)'", detail):
            subjects.append({"id": i, "sex": sex, "subject": name.strip(), "grade": grade})

    c = pd.DataFrame(candidates)
    c["points"] = pd.to_numeric(c["points"], errors="coerce")
    s = pd.DataFrame(subjects, columns=["id", "sex", "subject", "grade"])

    text = list(soup.stripped_strings)
    school = next((x for x in text if re.match(r"[SP]\d{4}\s", x)), "Unknown school")
    gpa = next((text[i + 1] for i, x in enumerate(text[:-1]) if x == "EXAMINATION CENTRE GPA"), "Not shown")

    official_div = {r[0]: [int(x) for x in r[1:6]] for r in summary[1:] if r and r[0] in ("F", "M")}
    # Subject rows: 3-digit code followed by a NAME (the totals row has a number there)
    official_sub = [(int(r[3]), int(r[7])) for t in tables for r in t
                    if len(r) >= 10 and re.fullmatch(r"\d{3}", r[0]) and not r[1].isdigit()]
    return {"school": school, "gpa": gpa, "candidates": c, "subjects": s,
            "official_div": official_div, "official_sub": official_sub}
