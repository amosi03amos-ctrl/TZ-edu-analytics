"""Validation and statistics. Pass = divisions I-IV (candidate), grades A-D (subject)."""
import pandas as pd
from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep
from src.parsers.csee import DIVS

GRADES = ["A", "B", "C", "D", "F"]

def validate(d):
    """Return a list of differences from NECTA's own summary (empty = all match)."""
    c, s, problems = d["candidates"], d["subjects"], []
    for sex, official in d["official_div"].items():
        ours = [int(((c.sex == sex) & (c.division == x)).sum()) for x in DIVS]
        if ours != official:
            problems.append(f"{sex} divisions: ours {ours}, NECTA {official}")
    v = s[s.grade.isin(GRADES)]
    ours = sorted((len(g), int((g.grade != "F").sum())) for _, g in v.groupby("subject"))
    if ours != sorted(d["official_sub"]):
        problems.append("Subject totals differ from NECTA's subject summary")
    return problems

def overview(c):
    sat = c[c.division.isin(DIVS)]
    passed = int((sat.division != "0").sum())
    return {"Registered": len(c), "With a division": len(sat),
            "Absent": int((c.division == "ABS").sum()),
            "Other status": int((~c.division.isin(DIVS + ["ABS"])).sum()),
            "Girls": int((c.sex == "F").sum()), "Boys": int((c.sex == "M").sum()),
            "Pass rate %": round(100 * passed / len(sat), 1) if len(sat) else 0.0}

def divisions(c):
    n = c[c.division.isin(DIVS)].division.value_counts().reindex(DIVS, fill_value=0)
    return pd.DataFrame({"Division": DIVS, "Candidates": n.values,
                         "Percent": (100 * n / max(n.sum(), 1)).round(1).values})

def subject_table(s):
    v = s[s.grade.isin(GRADES)]
    t = pd.crosstab(v.subject, v.grade).reindex(columns=GRADES, fill_value=0)
    n = t.sum(axis=1)
    pct = t.div(n, axis=0) * 100
    out = t.assign(n=n, pass_pct=100 - pct["F"], A_B_pct=pct["A"] + pct["B"])
    out.columns.name = None
    return out.sort_values(["pass_pct", "A_B_pct"], ascending=False).round(1).reset_index()

def gender_divisions(c):
    v = c[c.division.isin(DIVS)]
    t = pd.crosstab(v.sex, v.division).reindex(columns=DIVS, fill_value=0)
    t.columns.name = None
    pct = (t.div(t.sum(axis=1), axis=0) * 100).round(1)
    return t.reset_index(), pct.reset_index()

def gender_subjects(s):
    out = []
    for name, g in s[s.grade.isin(GRADES)].groupby("subject"):
        f, m = g[g.sex == "F"], g[g.sex == "M"]
        if len(f) == 0 or len(m) == 0:
            continue
        fp, mp = int((f.grade != "F").sum()), int((m.grade != "F").sum())
        low, high = confint_proportions_2indep(fp, len(f), mp, len(m), method="newcomb")
        out.append({"subject": name, "girls_n": len(f), "boys_n": len(m),
                    "girls_pass_pct": 100 * fp / len(f), "boys_pass_pct": 100 * mp / len(m),
                    "diff_points": 100 * (fp / len(f) - mp / len(m)),
                    "ci_low": 100 * low, "ci_high": 100 * high,
                    "p": fisher_exact([[fp, len(f) - fp], [mp, len(m) - mp]])[1]})
    t = pd.DataFrame(out)
    if not t.empty:
        t["p_adjusted"] = multipletests(t["p"], method="holm")[1]
    return t.round(3)
