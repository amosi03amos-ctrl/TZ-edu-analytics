"""Run with: pytest  (uses a made-up page, not real results)."""
from src.parsers.csee import parse_csee
from src.analysis import csee_analysis as an

def t(rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>"

PAGE = ("<p>S9999 MOCK SCHOOL</p>"
    + t([["SEX","I","II","III","IV","0"],["F",1,0,0,0,0],["M",0,0,0,0,1],["T",1,0,0,0,1]])
    + t([["CNO","SEX","AGGT","DIV","DETAILED SUBJECTS"],
         ["x/1","F","7","I","CIV - 'A'   B/MATH - 'B'"],
         ["x/2","M","35","0","CIV - 'F'   B/MATH - 'F'"],
         ["x/3","M","-","ABS","CIV - 'X'"]])
    + t([["EXAMINATION CENTRE GPA","3.0 GRADE C"]])
    + t([[276,1,275,0,0,275,109,73,58,35,0]])
    + t([["011","CIVICS",3,2,0,0,2,1,"3.0","C"],["041","BASIC MATHEMATICS",2,2,0,0,2,1,"3.5","C"]]))

def test_matches_summary():
    d = parse_csee(PAGE)
    assert an.validate(d) == []
    assert an.overview(d["candidates"])["Pass rate %"] == 50.0
    assert len(an.gender_subjects(d["subjects"])) == 2
