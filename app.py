import pandas as pd
import plotly.express as px
import streamlit as st
from src.fetch import fetch_csee
from src.parsers.csee import parse_csee
from src.analysis import csee_analysis as an
from src.reports.export import excel_report, pdf_report

st.set_page_config(page_title="Tanzania Edu-Analytics", layout="wide")
st.title("Tanzania Edu-Analytics")
st.caption("School performance from NECTA results. Not affiliated with NECTA.")

@st.cache_data(ttl=3600, show_spinner="Getting results...")
def load(centre, year):
    return parse_csee(fetch_csee(centre, year))

with st.form("search"):
    a, b, c_ = st.columns(3)
    a.selectbox("Examination level", ["CSEE"])
    year = b.selectbox("Year", [2025, 2024, 2023, 2022])
    centre = c_.text_input("Centre number", placeholder="S0101")
    if st.form_submit_button("Analyse"):
        st.session_state.query = (centre.strip().upper(), year)

if "query" not in st.session_state:
    st.stop()
centre, year = st.session_state.query
try:
    d = load(centre, year)
except Exception as error:
    st.error(f"Could not load results: {error}")
    st.stop()

c, s = d["candidates"], d["subjects"]
problems = an.validate(d)
st.subheader(f"{d['school']} - CSEE {year}")
if problems:
    st.warning("Figures do not fully match NECTA's summary:\n\n" + "\n\n".join(problems))
else:
    st.success("Division and subject totals match NECTA's summary.")

over, divs, subjects = an.overview(c), an.divisions(c), an.subject_table(s)
if subjects.empty:
    st.error("No subject grades available for this centre.")
    st.stop()
g_counts, g_pct = an.gender_divisions(c)
g_sub = an.gender_subjects(s)

tabs = st.tabs(["Overview", "General", "Subjects", "Gender", "History", "Candidates", "Reports"])
with tabs[0]:
    cols = st.columns(4)
    cols[0].metric("Registered", over["Registered"])
    cols[1].metric("With a division", over["With a division"])
    cols[2].metric("Absent", over["Absent"])
    cols[3].metric("Pass rate (I-IV)", f"{over['Pass rate %']}%")
    st.write(f"NECTA centre GPA: **{d['gpa']}**")
with tabs[1]:
    st.dataframe(divs, hide_index=True)
    st.plotly_chart(px.bar(divs, x="Division", y="Percent", title="Division distribution",
                           labels={"Percent": "Candidates (%)"}))
with tabs[2]:
    st.dataframe(subjects, hide_index=True)
    st.plotly_chart(px.bar(subjects, x="subject", y="pass_pct", hover_data=["n"], title="Pass rate by subject",
                           labels={"subject": "Subject", "pass_pct": "Pass rate (%)"}))
    grades = subjects.melt(id_vars=["subject", "n"], value_vars=an.GRADES, var_name="Grade", value_name="count")
    grades["Percent"] = 100 * grades["count"] / grades["n"]
    st.plotly_chart(px.bar(grades, x="subject", y="Percent", color="Grade", title="Grade mix by subject",
                           labels={"subject": "Subject", "Percent": "Candidates (%)"}))
with tabs[3]:
    st.write(f"Girls: {over['Girls']}, Boys: {over['Boys']}")
    st.write("Divisions: counts")
    st.dataframe(g_counts, hide_index=True)
    st.write("Divisions: percent within each sex")
    st.dataframe(g_pct, hide_index=True)
    if g_sub.empty:
        st.info("Gender comparison needs both girls and boys. This centre has only one in every subject.")
    else:
        st.dataframe(g_sub, hide_index=True)
        st.plotly_chart(px.bar(g_sub, x="subject", y=["girls_pass_pct", "boys_pass_pct"], barmode="group",
                               title="Subject pass rate by sex",
                               labels={"value": "Pass rate (%)", "variable": "Group", "subject": "Subject"}))
        st.caption("diff_points = girls minus boys. p_adjusted below 0.05 suggests a difference "
                   "unlikely to be chance; it says nothing about the cause.")
with tabs[4]:
    st.caption("Only years whose totals match NECTA are compared.")
    if st.button("Compare years 2022-2025"):
        hist, sub_hist = [], []
        for y in [2022, 2023, 2024, 2025]:
            try:
                h = load(centre, y)
                if an.validate(h):
                    raise ValueError("totals do not match NECTA")
                o = an.overview(h["candidates"])
                hist.append({"Year": y, **o})
                sub_hist.append(an.subject_table(h["subjects"]).assign(Year=y))
            except Exception as error:
                st.info(f"{y} left out: {error}")
        if hist:
            hist = pd.DataFrame(hist)
            hist["Change (points)"] = hist["Pass rate %"].diff().round(1)
            st.dataframe(hist, hide_index=True)
            st.plotly_chart(px.line(hist, x="Year", y="Pass rate %", markers=True, title="Pass rate by year"))
            st.plotly_chart(px.line(pd.concat(sub_hist), x="Year", y="pass_pct", color="subject",
                                    markers=True, title="Subject pass rate by year",
                                    labels={"pass_pct": "Pass rate (%)"}))
with tabs[5]:
    st.caption("Aggregated only. Lower points mean better performance.")
    st.plotly_chart(px.histogram(c.dropna(subset=["points"]), x="points", title="Distribution of points",
                                 labels={"points": "Aggregate points"}))
with tabs[6]:
    anon = c[["sex", "division", "points"]].sample(frac=1)  # shuffled, no IDs
    sheets = {"Summary": pd.DataFrame([over]), "Divisions": divs, "Subjects": subjects,
              "Gender divisions": g_pct, "Candidates": anon}
    if not g_sub.empty:
        sheets["Gender subjects"] = g_sub
    st.download_button("Download Excel", excel_report(sheets), f"{centre}_{year}.xlsx")
    st.download_button("Download PDF",
                       pdf_report(d["school"], year, d["gpa"], over, divs, subjects, g_sub),
                       f"{centre}_{year}.pdf", "application/pdf")
