"""
Build excel/CFR_Credit_Calculator.xlsx - a formula-driven credit estimation
workbook. Every calculated cell is a live Excel formula; inputs are blue,
key assumptions yellow. Python results are included only as a test column.

Run after the pipeline:  python src/build_excel.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

sys.path.insert(0, str(Path(__file__).parent))
import cfr_params as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data/cleaned"
OUT = ROOT / "excel/CFR_Credit_Calculator.xlsx"

F = "Arial"
BLUE, BLACK, GREEN = Font(name=F, color="0000FF"), Font(name=F), Font(name=F, color="008000")
BOLD = Font(name=F, bold=True)
HDR = Font(name=F, bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F4E5A")
YELLOW = PatternFill("solid", fgColor="FFFF00")
TITLE = Font(name=F, bold=True, size=14, color="1F4E5A")
NOTE = Font(name=F, italic=True, size=9, color="595959")
THIN = Border(bottom=Side(style="thin", color="BFBFBF"))
REDF, GRNF = PatternFill("solid", fgColor="F8CBAD"), PatternFill("solid", fgColor="C6EFCE")
NUM, NUM1, NUM3, PCT = "#,##0;(#,##0);-", "#,##0.0;(#,##0.0);-", "#,##0.000;(#,##0.000);-", "0.0%;(0.0%);-"
CAD = "$#,##0;($#,##0);-"
SIM = "SIMULATED DATA - ESTIMATED CREDITS ONLY. Regulatory parameters: SOR/2022-140 (real). Operations and clients: fictional."

wb = Workbook()


def name(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


def header(ws, row, labels, col=1, width=None):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=lab)
        c.font, c.fill = HDR, HFILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[row].height = 32


def title(ws, text, sub=SIM):
    ws["A1"] = text; ws["A1"].font = TITLE
    ws["A2"] = sub; ws["A2"].font = NOTE


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def fonts_default(ws):
    for row in ws.iter_rows():
        for c in row:
            if c.font is None or c.font.name != F:
                c.font = Font(name=F, bold=c.font.bold if c.font else False,
                              color=c.font.color if c.font else None)


# =====================================================================
# Data
# =====================================================================
proj = pd.read_csv(C / "projects.csv")
clients = pd.read_csv(C / "clients.csv")
cc = pd.read_csv(C / "credit_calculations.csv")
cc = cc[cc.credit_eligible]
bio = pd.read_csv(C / "biogas_production.csv", parse_dates=["record_date"])
bio = bio[bio.credit_eligible]
bio["month"] = bio.record_date.dt.strftime("%Y-%m")
ev = pd.read_csv(C / "ev_charging_sessions.csv", parse_dates=["session_start"])
ev = ev[ev.credit_eligible]
ev["month"] = ev.session_start.dt.strftime("%Y-%m")
reg = pd.read_csv(C / "regulatory_reports.csv")
py = cc.groupby(["project_id", "credit_pathway", "month"]).agg(
    quantity=("quantity", "sum"), credits=("credits_base_t", "sum")).reset_index()

# =====================================================================
# README
# =====================================================================
ws = wb.active; ws.title = "README"
title(ws, "CFR Credit Calculator - Canadian Clean Fuel Regulations (SOR/2022-140)")
lines = [
    ("Purpose", "Estimate compliance credits for biogas, RNG and EV charging pathways, forecast 2026, and prepare quarterly/annual report templates."),
    ("Status", SIM),
    ("Colour code", "Blue text = hard-coded input  |  Black = formula  |  Green = link to another sheet  |  Yellow fill = key assumption / lever you may change"),
    ("Where to edit", "Parameters!B43 (EER election), Parameters!B57 (price scenario), Forecast_2026 growth table, Quick_Calc yellow cells, Project_Lookup!B4."),
    ("Credit formula", "credits (t CO2e) = CIdiff (gCO2e/MJ) x Energy (MJ) x 1e-6.  CIdiff and energy definitions differ by section - see each calc sheet header."),
    ("Biogas_Calc", "s.95(4) biogas in the gaseous class; s.96 biogas used to produce electricity (provincial CI capped at 96 g/MJ, s.96(4)); s.95(3) efficiency test shown."),
    ("RNG_Calc", "s.95(4) pipeline RNG vs gaseous reference 67.8; s.99(3) RNG to vehicles vs liquid reference. Vehicle volume is removed from pipeline volume (no double counting)."),
    ("EV_Calc", "s.101 site host / s.102 network operator: ((EER x CIref_liquid) - CI_grid) x kWh x 3.6 x 1e-6. Statutory EER 2.5 by default."),
    ("Validation", "Each calc row compares the Excel result with the independent Python engine (column 'Python result'). PASS if within 0.5%."),
    ("XLOOKUP", "Project_Lookup uses XLOOKUP (Excel 365/2021+) with an INDEX/MATCH twin beside it for older Excel. Other sheets use INDEX/MATCH for compatibility."),
    ("PivotTables", "Data_Monthly is an Excel Table (tblMonthly) ready for Insert > PivotTable. Pivot_Summary reproduces the pivot with SUMIFS so it works without refresh."),
    ("Power Query", "excel/power_query/*.m - paste into Data > Get Data > Blank Query > Advanced Editor to load the cleaned CSVs (see docs/excel_guide.md)."),
    ("Sources", "Schedules 1, 2, 6 and ss.95-102, 120-121 of SOR/2022-140; ECCC credit market reports (prices). Full list in Parameters column D and docs/regulatory_references.md."),
]
for i, (k, v) in enumerate(lines, 4):
    ws.cell(row=i, column=1, value=k).font = BOLD
    c = ws.cell(row=i, column=2, value=v); c.font = BLACK; c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[i].height = 30
widths(ws, [16, 130])

# =====================================================================
# Parameters
# =====================================================================
ws = wb.create_sheet("Parameters")
title(ws, "Regulatory parameters (real values) and model levers")
header(ws, 4, ["Compliance year", "Reference CI - liquid class (gCO2e/MJ)", "Reference CI - gaseous (gCO2e/MJ)",
               "Default CI Sch.6 s.1", "Source"])
for i, y in enumerate(range(2022, 2031)):
    r = 5 + i
    ws.cell(row=r, column=1, value=y).font = BLUE
    ws.cell(row=r, column=2, value=P.REFERENCE_CI_LIQUID[y]).font = BLUE
    ws.cell(row=r, column=3, value=P.REFERENCE_CI_GASEOUS).font = BLUE
    ws.cell(row=r, column=4, value=P.DEFAULT_CI_SCHEDULE6[y]).font = BLUE
    ws.cell(row=r, column=5, value="SOR/2022-140 Schedule 1 items 1-2; Schedule 6 s.1").font = NOTE
name("Years", "Parameters!$A$5:$A$13"); name("CIref_Liquid", "Parameters!$B$5:$B$13"); name("CIref_Gas", "Parameters!$C$5:$C$13")

header(ws, 16, ["Energy density", "Value", "Unit", "", "Source"])
eds = [("Biogas", 18.57, "MJ/m3", "ED_Biogas"), ("Renewable natural gas", 38, "MJ/m3", "ED_RNG"),
       ("Compressed natural gas", 38, "MJ/m3", None), ("Electricity", 3.6, "MJ/kWh", "ED_Elec"),
       ("Cubic feet per cubic metre", 35.3147, "ft3/m3", "FT3_per_M3")]
for i, (k, v, u, n) in enumerate(eds):
    r = 17 + i
    ws.cell(row=r, column=1, value=k); ws.cell(row=r, column=2, value=v).font = BLUE; ws.cell(row=r, column=3, value=u)
    ws.cell(row=r, column=5, value="SOR/2022-140 Schedule 2" if "feet" not in k else "Unit conversion").font = NOTE
    if n:
        name(n, f"Parameters!$B${r}")

header(ws, 24, ["Province", "Grid electricity CI (gCO2e/MJ)", "CI used for s.96 = MIN(grid, cap)", "", "Source"])
for i, (k, v) in enumerate(P.PROVINCIAL_ELECTRICITY_CI.items()):
    r = 25 + i
    ws.cell(row=r, column=1, value=k).font = BLUE
    ws.cell(row=r, column=2, value=v).font = BLUE
    ws.cell(row=r, column=3, value=f"=MIN(B{r},S96_Cap)")
    ws.cell(row=r, column=5, value="SOR/2022-140 Schedule 6 s.9; s.96(4)").font = NOTE
name("Prov", "Parameters!$A$25:$A$37"); name("GridCI", "Parameters!$B$25:$B$37"); name("GridCI_S96", "Parameters!$C$25:$C$37")

header(ws, 39, ["Model parameter", "Value", "Unit", "", "Source / note"])
pars = [
    ("EER - statutory electricity (s.101(2))", 2.5, "ratio", "EER_Statutory", "SOR/2022-140 s.101(2)(a), s.102(2)"),
    ("EER - Specifications, light-duty (scenario)", 3.4, "ratio", "EER_Spec_LDV", "ASSUMPTION - verify current Specifications for Fuel LCA Model CI Calculations"),
    ("EER - Specifications, heavy-duty (scenario)", 5.0, "ratio", "EER_Spec_HDV", "ASSUMPTION - verify current Specifications"),
    ("EER USED in EV_Calc (lever)", "=EER_Statutory", "ratio", "EER_Used", "Change to =EER_Spec_LDV to test the election"),
    ("s.96(4) provincial CI cap", 96, "gCO2e/MJ", "S96_Cap", "SOR/2022-140 s.96(4)(c)"),
    ("Fossil natural gas CI (for s.99(3) CIdiff2)", 67.8, "gCO2e/MJ", "NG_CI", "ASSUMPTION - set equal to gaseous reference (CIdiff2 = 0); replace with s.75(6) value"),
    ("s.95(3) minimum efficiency", 0.7, "ratio", "S95_MinEff", "SOR/2022-140 s.95(3)"),
    ("Test tolerance (Excel vs Python)", 0.005, "fraction", "Tol", "Project QA rule"),
    ("Reconciliation materiality", 0.01, "fraction", "Materiality", "Project QA rule: 1% or 0.5 t"),
    ("Reconciliation absolute floor", 0.5, "t CO2e", "AbsFloor", "Project QA rule"),
]
for i, (k, v, u, n, s) in enumerate(pars):
    r = 40 + i
    ws.cell(row=r, column=1, value=k)
    c = ws.cell(row=r, column=2, value=v); c.font = BLACK if str(v).startswith("=") else BLUE
    ws.cell(row=r, column=3, value=u); ws.cell(row=r, column=5, value=s).font = NOTE
    name(n, f"Parameters!$B${r}")
    if n in ("EER_Used", "EER_Spec_LDV", "EER_Spec_HDV", "NG_CI"):
        c.fill = YELLOW
for r in (47, 48):
    ws.cell(row=r, column=2).number_format = "0.0%"

header(ws, 51, ["Credit price scenario", "CAD per credit", "", "", "Source"])
prices = [("Low", 133.00, "ECCC Credit Market Data Report (June 2024): 2022-23 average"),
          ("Base", 142.19, "ECCC Q2 2025 Quarterly Credit Market Report: quarter average"),
          ("High", 157.07, "ECCC 2024 Quarterly Credit Market Report: 2024 compliance-year average"),
          ("Ceiling", 350.00, "Compliance fund / ceiling price cited in IETA CFR brief, Sept 2025")]
for i, (k, v, s) in enumerate(prices):
    r = 52 + i
    ws.cell(row=r, column=1, value=k).font = BLUE
    c = ws.cell(row=r, column=2, value=v); c.font = BLUE; c.number_format = "$#,##0.00"
    ws.cell(row=r, column=5, value=s).font = NOTE
    name(f"Price_{k}", f"Parameters!$B${r}")
name("ScenarioNames", "Parameters!$A$52:$A$55"); name("ScenarioPrices", "Parameters!$B$52:$B$55")
ws["A57"] = "Selected scenario"; ws["B57"] = "Base"; ws["B57"].font = BLUE; ws["B57"].fill = YELLOW
ws["A58"] = "Selected price"; ws["B58"] = "=INDEX(ScenarioPrices,MATCH(B57,ScenarioNames,0))"; ws["B58"].number_format = "$#,##0.00"
name("Price_Selected", "Parameters!$B$58")
dv = DataValidation(type="list", formula1="=ScenarioNames", allow_blank=False); ws.add_data_validation(dv); dv.add("B57")

header(ws, 60, ["Reporting deadline (2025 period)", "Due date", "Covers", "", "Source"])
dl = [("Q1 quarterly credit-creation report", "2025-06-30", "Jan 1 - Mar 31"),
      ("Q2 quarterly credit-creation report", "2025-09-30", "Apr 1 - Jun 30"),
      ("Q3 quarterly credit-creation report", "2025-12-31", "Jul 1 - Sep 30"),
      ("Q4 quarterly credit-creation report", "2026-03-31", "Oct 1 - Dec 31"),
      ("Annual credit-creation report", "2026-04-30", "Full compliance period")]
for i, (k, d, cov) in enumerate(dl):
    r = 61 + i
    ws.cell(row=r, column=1, value=k)
    c = ws.cell(row=r, column=2, value=pd.Timestamp(d).to_pydatetime()); c.font = BLUE; c.number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=3, value=cov)
    ws.cell(row=r, column=5, value="SOR/2022-140 s.121(1)" if i < 4 else "SOR/2022-140 s.120(1)").font = NOTE
widths(ws, [44, 22, 22, 14, 80])
ws.freeze_panes = "A4"

# =====================================================================
# Projects
# =====================================================================
ws = wb.create_sheet("Projects")
title(ws, "Project register")
cols = ["project_id", "client_id", "client_name", "project_type", "province", "pathway", "description",
        "assumed_ci_gco2e_mj", "ev_vehicle_class", "registration_status", "eligibility", "verification_status", "cfr_section"]
header(ws, 4, cols)
pj = proj.merge(clients[["client_id", "client_name"]], on="client_id")
pj["ev_vehicle_class"] = pj.project_id.map(lambda p: "HDV" if p == "P16" else ("LDV" if p in
                                           ("P13", "P14", "P15", "P17", "P18", "P19", "P20") else ""))
for i, r in enumerate(pj[cols].itertuples(index=False), 5):
    for j, v in enumerate(r, 1):
        c = ws.cell(row=i, column=j, value=None if pd.isna(v) else v); c.font = BLUE
ws.cell(row=4, column=8).comment = Comment("Biogas/RNG CIs are ASSUMPTIONS pending s.85(1) approval. EV uses grid CI.", "Analyst")
last = 4 + len(pj)
tab = Table(displayName="tblProjects", ref=f"A4:{get_column_letter(len(cols))}{last}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True); ws.add_table(tab)
name("PrjID", f"Projects!$A$5:$A${last}"); name("PrjClient", f"Projects!$C$5:$C${last}")
name("PrjType", f"Projects!$D$5:$D${last}"); name("PrjProv", f"Projects!$E$5:$E${last}")
name("PrjPath", f"Projects!$F$5:$F${last}"); name("PrjCI", f"Projects!$H$5:$H${last}")
name("PrjClass", f"Projects!$I$5:$I${last}"); name("PrjReg", f"Projects!$J$5:$J${last}")
widths(ws, [10, 9, 44, 11, 9, 13, 44, 12, 10, 20, 13, 13, 30])
ws.freeze_panes = "B5"


def q_formula(cell):  # month text "2025-03" -> "Q1"
    return f'="Q"&ROUNDUP(VALUE(RIGHT({cell},2))/3,0)'


def status_cf(ws, col, first, last_):
    rng_ = f"{col}{first}:{col}{last_}"
    ws.conditional_formatting.add(rng_, CellIsRule(operator="equal", formula=['"PASS"'], fill=GRNF))
    ws.conditional_formatting.add(rng_, CellIsRule(operator="notEqual", formula=['"PASS"'], fill=REDF))


# =====================================================================
# Biogas_Calc
# =====================================================================
ws = wb.create_sheet("Biogas_Calc")
title(ws, "Biogas pathways - s.95(4) gaseous class and s.96 electricity",
      "s.95: credits = (CIref_gas - CI_biogas) x Qcreditable x 18.57 x 1e-6   |   s.96: CI_elec = CI_biogas x Q x D / E ;  credits = (MIN(grid,96) - CI_elec) x E x 1e-6")
hb = ["Project", "Pathway", "Month", "Quarter", "Year", "Province", "Biogas total (m3)", "Creditable m3 (excl. to upgrader)",
      "Electricity generated (MJ)", "Useful heat (MJ)", "CI biogas (gCO2e/MJ)", "CIref gaseous", "Energy density (MJ/m3)",
      "Energy credited (MJ)", "CI of electricity (s.96(2))", "Provincial CI s.96(4)", "s.95(3) efficiency",
      "CIdiff (gCO2e/MJ)", "Excel credits (t)", "Python result (t)", "Variance", "Test"]
header(ws, 4, hb)
bm = bio.groupby(["project_id", "month"]).agg(total=("biogas_m3", "sum"), cred=("biogas_creditable_m3", "sum"),
                                               elec=("electricity_generated_kwh", "sum"), heat=("heat_used_mj", "sum")).reset_index()
pyb = py[py.credit_pathway.str.startswith("BIOGAS")].set_index(["project_id", "month"]).credits
r = 5
for x in bm.itertuples():
    path = proj.set_index("project_id").pathway[x.project_id]
    vals = {1: x.project_id, 2: path, 3: x.month, 5: 2025, 7: round(x.total, 1), 8: round(x.cred, 1),
            9: round(x.elec * 3.6, 0), 10: round(x.heat, 0), 20: round(float(pyb.get((x.project_id, x.month), 0)), 4)}
    for k, v in vals.items():
        ws.cell(row=r, column=k, value=v).font = BLUE
    ws.cell(row=r, column=4, value=q_formula(f"C{r}"))
    ws.cell(row=r, column=6, value=f"=INDEX(PrjProv,MATCH(A{r},PrjID,0))").font = GREEN
    ws.cell(row=r, column=11, value=f"=INDEX(PrjCI,MATCH(A{r},PrjID,0))").font = GREEN
    ws.cell(row=r, column=12, value=f"=INDEX(CIref_Gas,MATCH(E{r},Years,0))").font = GREEN
    ws.cell(row=r, column=13, value="=ED_Biogas").font = GREEN
    ws.cell(row=r, column=14, value=f'=IF(B{r}="BIOGAS_S95",H{r}*M{r},I{r})')
    ws.cell(row=r, column=15, value=f'=IF(B{r}="BIOGAS_S96",IFERROR(K{r}*G{r}*M{r}/I{r},0),"n/a")')
    ws.cell(row=r, column=16, value=f'=IF(B{r}="BIOGAS_S96",INDEX(GridCI_S96,MATCH(F{r},Prov,0)),"n/a")')
    ws.cell(row=r, column=17, value=f'=IF(B{r}="BIOGAS_S96",IFERROR((I{r}+J{r})/(G{r}*M{r}),0),"n/a")')
    ws.cell(row=r, column=18, value=f'=IF(B{r}="BIOGAS_S95",L{r}-K{r},P{r}-O{r})')
    ws.cell(row=r, column=19, value=f"=MAX(0,R{r})*N{r}/1000000")
    ws.cell(row=r, column=21, value=f"=IFERROR((S{r}-T{r})/T{r},IF(S{r}=T{r},0,1))")
    ws.cell(row=r, column=22, value=f'=IF(ABS(U{r})<=Tol,"PASS","CHECK")')
    for col, fmt in {7: NUM, 8: NUM, 9: NUM, 10: NUM, 11: "0.0", 12: "0.0", 13: "0.00", 14: NUM,
                     15: "0.0", 16: "0.0", 17: "0.00", 18: "0.0", 19: NUM1, 20: NUM1, 21: "0.00%"}.items():
        ws.cell(row=r, column=col).number_format = fmt
    r += 1
BIO_LAST = r - 1
status_cf(ws, "V", 5, BIO_LAST)
ws.conditional_formatting.add(f"Q5:Q{BIO_LAST}", CellIsRule(operator="lessThan", formula=["S95_MinEff"], fill=REDF))
widths(ws, [8, 12, 9, 8, 6, 8] + [13] * 16)
ws.freeze_panes = "D5"

# =====================================================================
# RNG_Calc
# =====================================================================
ws = wb.create_sheet("RNG_Calc")
title(ws, "RNG pathways - s.95(4) pipeline and s.99(3) vehicles",
      "s.95: (67.8 - CI_rng) x m3 x 38 x 1e-6   |   s.99(3): ((CIref_liquid - CI_rng) + (CI_NG - 67.8)) x m3 x 38 x 1e-6. Vehicle m3 excluded from pipeline m3.")
hr = ["Project", "Pathway", "Month", "Quarter", "Year", "Volume credited (m3)", "CI RNG (gCO2e/MJ)", "CI reference",
      "CIdiff2 (s.99 only)", "Energy density (MJ/m3)", "Energy (MJ)", "CIdiff total", "Excel credits (t)",
      "Python result (t)", "Variance", "Test"]
header(ws, 4, hr)
pr = py[py.credit_pathway.str.startswith("RNG")].sort_values(["project_id", "credit_pathway", "month"])
r = 5
for x in pr.itertuples():
    for k, v in {1: x.project_id, 2: x.credit_pathway, 3: x.month, 5: 2025, 6: round(x.quantity, 1),
                 14: round(x.credits, 4)}.items():
        ws.cell(row=r, column=k, value=v).font = BLUE
    ws.cell(row=r, column=4, value=q_formula(f"C{r}"))
    ws.cell(row=r, column=7, value=f"=INDEX(PrjCI,MATCH(A{r},PrjID,0))").font = GREEN
    ws.cell(row=r, column=8, value=f'=IF(B{r}="RNG_S99",INDEX(CIref_Liquid,MATCH(E{r},Years,0)),INDEX(CIref_Gas,MATCH(E{r},Years,0)))').font = GREEN
    ws.cell(row=r, column=9, value=f'=IF(B{r}="RNG_S99",NG_CI-INDEX(CIref_Gas,MATCH(E{r},Years,0)),0)')
    ws.cell(row=r, column=10, value="=ED_RNG").font = GREEN
    ws.cell(row=r, column=11, value=f"=F{r}*J{r}")
    ws.cell(row=r, column=12, value=f"=H{r}-G{r}+I{r}")
    ws.cell(row=r, column=13, value=f"=MAX(0,L{r})*K{r}/1000000")
    ws.cell(row=r, column=15, value=f"=IFERROR((M{r}-N{r})/N{r},IF(M{r}=N{r},0,1))")
    ws.cell(row=r, column=16, value=f'=IF(ABS(O{r})<=Tol,"PASS","CHECK")')
    for col, fmt in {6: NUM, 7: "0.0", 8: "0.0", 9: "0.0", 10: "0.00", 11: NUM, 12: "0.0", 13: NUM1, 14: NUM1, 15: "0.00%"}.items():
        ws.cell(row=r, column=col).number_format = fmt
    r += 1
RNG_LAST = r - 1
status_cf(ws, "P", 5, RNG_LAST)
widths(ws, [8, 11, 9, 8, 6, 14, 11, 11, 11, 11, 14, 11, 13, 13, 10, 8])
ws.freeze_panes = "D5"

# =====================================================================
# EV_Calc
# =====================================================================
ws = wb.create_sheet("EV_Calc")
title(ws, "EV charging - s.101 site host / s.102 network operator",
      "credits = MAX(0, EER x CIref_liquid(year) - CI_grid(province)) x kWh x 3.6 x 1e-6. EER lever: Parameters!B43.")
he = ["Project", "Pathway", "Month", "Quarter", "Year", "Province", "Sessions", "Electricity (kWh)", "EER used",
      "CIref liquid", "Grid CI", "Energy (MJ)", "CIdiff", "Excel credits (t)", "Credits @ Specs EER scenario (t)",
      "Python result (t)", "Variance", "Test"]
header(ws, 4, he)
pe_ = py[py.credit_pathway.str.startswith("EV")].sort_values(["project_id", "month"])
sess = ev.groupby(["project_id", "month"]).size()
r = 5
for x in pe_.itertuples():
    for k, v in {1: x.project_id, 2: x.credit_pathway, 3: x.month, 5: 2025, 7: int(sess.get((x.project_id, x.month), 0)),
                 8: round(x.quantity, 3), 16: round(x.credits, 4)}.items():
        ws.cell(row=r, column=k, value=v).font = BLUE
    ws.cell(row=r, column=4, value=q_formula(f"C{r}"))
    ws.cell(row=r, column=6, value=f"=INDEX(PrjProv,MATCH(A{r},PrjID,0))").font = GREEN
    ws.cell(row=r, column=9, value="=EER_Used").font = GREEN
    ws.cell(row=r, column=10, value=f"=INDEX(CIref_Liquid,MATCH(E{r},Years,0))").font = GREEN
    ws.cell(row=r, column=11, value=f"=INDEX(GridCI,MATCH(F{r},Prov,0))").font = GREEN
    ws.cell(row=r, column=12, value=f"=H{r}*ED_Elec")
    ws.cell(row=r, column=13, value=f"=I{r}*J{r}-K{r}")
    ws.cell(row=r, column=14, value=f"=MAX(0,M{r})*L{r}/1000000")
    ws.cell(row=r, column=15, value=f'=MAX(0,IF(INDEX(PrjClass,MATCH(A{r},PrjID,0))="HDV",EER_Spec_HDV,EER_Spec_LDV)*J{r}-K{r})*L{r}/1000000')
    ws.cell(row=r, column=17, value=f"=IFERROR((N{r}-P{r})/P{r},IF(ABS(N{r}-P{r})<0.0001,0,1))")
    ws.cell(row=r, column=18, value=f'=IF(ABS(Q{r})<=Tol,"PASS","CHECK")')
    for col, fmt in {7: NUM, 8: NUM, 9: "0.0", 10: "0.0", 11: "0", 12: NUM, 13: "0.0", 14: NUM3, 15: NUM3, 16: NUM3, 17: "0.00%"}.items():
        ws.cell(row=r, column=col).number_format = fmt
    r += 1
EV_LAST = r - 1
status_cf(ws, "R", 5, EV_LAST)
ws.conditional_formatting.add(f"M5:M{EV_LAST}", CellIsRule(operator="lessThanOrEqual", formula=["0"], fill=REDF))
ws.cell(row=EV_LAST + 2, column=1, value="Note: Test column assumes EER_Used = 2.5 (the Python base case). If you change the EER lever, tests will show CHECK by design.").font = NOTE
widths(ws, [8, 10, 9, 8, 6, 8, 9, 12, 8, 9, 8, 12, 8, 12, 13, 12, 10, 8])
ws.freeze_panes = "D5"

# =====================================================================
# Energy_Conversions
# =====================================================================
ws = wb.create_sheet("Energy_Conversions")
title(ws, "Energy and unit conversions (edit yellow cells)")
header(ws, 4, ["Conversion", "Input value", "Input unit", "Result", "Result unit", "Formula basis"])
conv = [
    ("Biogas volume to energy", 10000, "m3 biogas", "=B5*ED_Biogas", "MJ", "Schedule 2: 18.57 MJ/m3"),
    ("Biogas measured energy (CH4 basis)", 10000, "m3 @ 60% CH4", "=B6*0.6*35.8", "MJ", "CH4 LHV ~35.8 MJ/m3 (engineering value, not regulatory)"),
    ("RNG volume to energy", 10000, "m3 RNG", "=B7*ED_RNG", "MJ", "Schedule 2: 38 MJ/m3"),
    ("RNG energy to GJ", "=D7", "MJ", "=B8/1000", "GJ", "1 GJ = 1,000 MJ"),
    ("Electricity to energy", 1000, "kWh", "=B9*ED_Elec", "MJ", "s.101(2): 3.6 MJ/kWh"),
    ("Wh to kWh (unit error fix)", 45000, "Wh", "=B10/1000", "kWh", "1 kWh = 1,000 Wh"),
    ("ft3 to m3 (unit error fix)", 353147, "ft3", "=B11/FT3_per_M3", "m3", "35.3147 ft3 per m3"),
    ("Diesel litres displaced (energy-equivalent)", "=D7", "MJ RNG", "=B12/38650*1000", "L diesel", "Schedule 2: diesel 38,650 MJ/m3"),
    ("EV credit factor, Ontario 2025", 1, "MWh", "=MAX(0,EER_Used*INDEX(CIref_Liquid,MATCH(2025,Years,0))-INDEX(GridCI,MATCH(\"ON\",Prov,0)))*B13*1000*ED_Elec/1000000", "t CO2e", "s.101(2)"),
]
for i, row in enumerate(conv):
    rr = 5 + i
    for j, v in enumerate(row, 1):
        c = ws.cell(row=rr, column=j, value=v)
        if j == 2 and not str(v).startswith("="):
            c.font, c.fill = BLUE, YELLOW
        c.number_format = NUM if j in (2, 4) else "General"
ws["D13"].number_format = "0.0000"
widths(ws, [42, 14, 14, 16, 10, 60])

# =====================================================================
# CI_Comparison
# =====================================================================
ws = wb.create_sheet("CI_Comparison")
title(ws, "Carbon intensity comparison - fuel/energy CI vs the reference it is credited against (2025)")
header(ws, 4, ["Project", "Type", "Pathway", "Province", "Fuel / grid CI (gCO2e/MJ)", "Effective reference (gCO2e/MJ)",
               "CIdiff (gCO2e/MJ)", "Reduction vs reference", "Credit-positive?"])
for i, p in enumerate(proj.project_id, 5):
    ws.cell(row=i, column=1, value=p).font = BLUE
    ws.cell(row=i, column=2, value=f"=INDEX(PrjType,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=3, value=f"=INDEX(PrjPath,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=4, value=f"=INDEX(PrjProv,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=5, value=f'=IF(B{i}="EV",INDEX(GridCI,MATCH(D{i},Prov,0)),INDEX(PrjCI,MATCH(A{i},PrjID,0)))')
    ws.cell(row=i, column=6, value=f'=IF(B{i}="EV",EER_Used*INDEX(CIref_Liquid,MATCH(2025,Years,0)),IF(C{i}="RNG_S99",INDEX(CIref_Liquid,MATCH(2025,Years,0)),INDEX(CIref_Gas,MATCH(2025,Years,0))))')
    ws.cell(row=i, column=7, value=f"=F{i}-E{i}")
    ws.cell(row=i, column=8, value=f"=IFERROR(G{i}/F{i},0)").number_format = PCT
    ws.cell(row=i, column=9, value=f'=IF(G{i}>0,"Yes","No - CI exceeds reference")')
    for col in (5, 6, 7):
        ws.cell(row=i, column=col).number_format = "0.0"
ws.conditional_formatting.add("H5:H24", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="2E8B57"))
ws.conditional_formatting.add("I5:I24", FormulaRule(formula=['LEFT(I5,2)="No"'], fill=REDF))
ws["A26"] = "S96 biogas rows show fuel CI vs gaseous reference; their actual credit test uses electricity CI vs MIN(grid,96) - see Biogas_Calc."
ws["A26"].font = NOTE
widths(ws, [9, 8, 12, 9, 16, 16, 14, 14, 26])

# =====================================================================
# Data_Monthly (pivot-ready table) and Pivot_Summary (SUMIFS)
# =====================================================================
ws = wb.create_sheet("Data_Monthly")
title(ws, "Monthly credit data - Excel Table tblMonthly (Insert > PivotTable)")
dm = py.merge(proj[["project_id", "client_id", "project_type", "province", "registration_status"]], on="project_id")
dcols = ["project_id", "client_id", "project_type", "province", "credit_pathway", "month", "quantity", "credits",
         "registration_status"]
header(ws, 4, dcols)
for i, row in enumerate(dm[dcols].itertuples(index=False), 5):
    for j, v in enumerate(row, 1):
        c = ws.cell(row=i, column=j, value=round(v, 4) if isinstance(v, float) else v); c.font = BLUE
DM_LAST = 4 + len(dm)
t = Table(displayName="tblMonthly", ref=f"A4:I{DM_LAST}")
t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True); ws.add_table(t)
widths(ws, [10, 9, 10, 9, 13, 9, 14, 12, 20])

ws = wb.create_sheet("Pivot_Summary")
title(ws, "Pivot-style summary (SUMIFS over tblMonthly) - credits by type x quarter (t CO2e)")
header(ws, 4, ["Project type", "Q1", "Q2", "Q3", "Q4", "Total", "Share"])
qmap = {"Q1": ("2025-01", "2025-03"), "Q2": ("2025-04", "2025-06"), "Q3": ("2025-07", "2025-09"), "Q4": ("2025-10", "2025-12")}
for i, typ in enumerate(["Biogas", "RNG", "EV"], 5):
    ws.cell(row=i, column=1, value=typ).font = BLUE
    for j, (q, (a_, b_)) in enumerate(qmap.items(), 2):
        ws.cell(row=i, column=j, value=f'=SUMIFS(Data_Monthly!$H$5:$H${DM_LAST},Data_Monthly!$C$5:$C${DM_LAST},$A{i},'
                                       f'Data_Monthly!$F$5:$F${DM_LAST},">={a_}",Data_Monthly!$F$5:$F${DM_LAST},"<={b_}")').number_format = NUM
    ws.cell(row=i, column=6, value=f"=SUM(B{i}:E{i})").number_format = NUM
    ws.cell(row=i, column=7, value=f"=IFERROR(F{i}/$F$8,0)").number_format = PCT
ws["A8"] = "Total"; ws["A8"].font = BOLD
for j in range(2, 7):
    col = get_column_letter(j)
    ws.cell(row=8, column=j, value=f"=SUM({col}5:{col}7)").number_format = NUM
    ws.cell(row=8, column=j).font = BOLD
ws["A10"] = "Note: SUMIFS on text months works because ISO 'YYYY-MM' text sorts chronologically. A true PivotTable can be inserted from tblMonthly in Excel."
ws["A10"].font = NOTE
header(ws, 12, ["Province", "Credits (t)", "Grid CI", "Projects"])
for i, pv in enumerate(sorted(proj.province.unique()), 13):
    ws.cell(row=i, column=1, value=pv).font = BLUE
    ws.cell(row=i, column=2, value=f"=SUMIFS(Data_Monthly!$H$5:$H${DM_LAST},Data_Monthly!$D$5:$D${DM_LAST},A{i})").number_format = NUM
    ws.cell(row=i, column=3, value=f"=INDEX(GridCI,MATCH(A{i},Prov,0))").font = GREEN
    ws.cell(row=i, column=4, value=f"=COUNTIF(PrjProv,A{i})")
widths(ws, [14, 12, 12, 12, 12, 12, 10])

# =====================================================================
# Quarterly_Report
# =====================================================================
ws = wb.create_sheet("Quarterly_Report")
title(ws, "Quarterly credit-creation report template - 2025 (s.121)")
header(ws, 4, ["Project", "Client", "Type", "Registration", "Q1 credits (t)", "Q2 credits (t)", "Q3 credits (t)",
               "Q4 credits (t)", "Annual (t)", "Credit status"])
ws["A5"] = "Deadline"; ws["A5"].font = BOLD
for j, rr in zip(range(5, 9), range(61, 65)):
    c = ws.cell(row=5, column=j, value=f"=Parameters!B{rr}"); c.font = GREEN; c.number_format = "yyyy-mm-dd"
for i, p in enumerate(proj.project_id, 6):
    ws.cell(row=i, column=1, value=p).font = BLUE
    ws.cell(row=i, column=2, value=f"=INDEX(PrjClient,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=3, value=f"=INDEX(PrjType,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=4, value=f"=INDEX(PrjReg,MATCH(A{i},PrjID,0))").font = GREEN
    for j, q in zip(range(5, 9), ["Q1", "Q2", "Q3", "Q4"]):
        f_ = (f'=SUMIFS(Biogas_Calc!$S$5:$S${BIO_LAST},Biogas_Calc!$A$5:$A${BIO_LAST},$A{i},Biogas_Calc!$D$5:$D${BIO_LAST},"{q}")'
              f'+SUMIFS(RNG_Calc!$M$5:$M${RNG_LAST},RNG_Calc!$A$5:$A${RNG_LAST},$A{i},RNG_Calc!$D$5:$D${RNG_LAST},"{q}")'
              f'+SUMIFS(EV_Calc!$N$5:$N${EV_LAST},EV_Calc!$A$5:$A${EV_LAST},$A{i},EV_Calc!$D$5:$D${EV_LAST},"{q}")')
        ws.cell(row=i, column=j, value=f_).number_format = NUM1
    ws.cell(row=i, column=9, value=f"=SUM(E{i}:H{i})").number_format = NUM1
    ws.cell(row=i, column=10, value=f'=IF(D{i}="Registered",IF(I{i}>0,"Creatable","Zero - check pathway"),"Potential - not registered")')
QR_LAST = 5 + len(proj)
ws.cell(row=QR_LAST + 1, column=1, value="Total registered").font = BOLD
for j in range(5, 10):
    col = get_column_letter(j)
    c = ws.cell(row=QR_LAST + 1, column=j, value=f'=SUMIFS({col}6:{col}{QR_LAST},$D$6:$D${QR_LAST},"Registered")')
    c.number_format = NUM; c.font = BOLD
ws.conditional_formatting.add(f"J6:J{QR_LAST}", FormulaRule(formula=['LEFT(J6,9)<>"Creatable"'], fill=REDF))
name("QR_Proj", f"Quarterly_Report!$A$6:$A${QR_LAST}"); name("QR_Q", "Quarterly_Report!$E$4:$H$4")
name("QR_Vals", f"Quarterly_Report!$E$6:$H${QR_LAST}")
widths(ws, [9, 42, 8, 20, 13, 13, 13, 13, 13, 26])
ws.freeze_panes = "B6"

# =====================================================================
# Annual_Report
# =====================================================================
ws = wb.create_sheet("Annual_Report")
title(ws, "Annual credit-creation summary - 2025 (s.120; due April 30, 2026)")
header(ws, 4, ["Project", "Client", "Annual credits (t)", "Low ($)", "Base ($)", "High ($)", "Ceiling ($)", "Selected scenario ($)"])
for i, p in enumerate(proj.project_id, 5):
    src = 6 + (i - 5)
    ws.cell(row=i, column=1, value=f"=Quarterly_Report!A{src}").font = GREEN
    ws.cell(row=i, column=2, value=f"=Quarterly_Report!B{src}").font = GREEN
    ws.cell(row=i, column=3, value=f"=Quarterly_Report!I{src}").font = GREEN
    for j, s in zip(range(4, 8), ["Low", "Base", "High", "Ceiling"]):
        ws.cell(row=i, column=j, value=f"=C{i}*Price_{s}").number_format = CAD
    ws.cell(row=i, column=8, value=f"=C{i}*Price_Selected").number_format = CAD
    ws.cell(row=i, column=3).number_format = NUM1
AR_LAST = 4 + len(proj)
ws.cell(row=AR_LAST + 1, column=1, value="Total (all projects)").font = BOLD
for j in range(3, 9):
    col = get_column_letter(j)
    c = ws.cell(row=AR_LAST + 1, column=j, value=f"=SUM({col}5:{col}{AR_LAST})"); c.font = BOLD
    c.number_format = NUM if j == 3 else CAD
ws.cell(row=AR_LAST + 3, column=1, value="By project type").font = BOLD
for k, typ in enumerate(["Biogas", "RNG", "EV"]):
    rr = AR_LAST + 4 + k
    ws.cell(row=rr, column=1, value=typ).font = BLUE
    ws.cell(row=rr, column=3, value=f"=SUMIFS(Quarterly_Report!$I$6:$I${QR_LAST},Quarterly_Report!$C$6:$C${QR_LAST},A{rr})").number_format = NUM
    ws.cell(row=rr, column=5, value=f"=C{rr}*Price_Base").number_format = CAD
ws.conditional_formatting.add(f"C5:C{AR_LAST}", DataBarRule(start_type="min", end_type="max", color="5B9BD5"))
widths(ws, [10, 42, 16, 14, 14, 14, 14, 18])

# =====================================================================
# Forecast_2026
# =====================================================================
ws = wb.create_sheet("Forecast_2026")
title(ws, "2026 production and credit forecast (edit yellow growth rates)",
      "2026 volume = 2025 month x (1 + growth). EV and RNG-to-vehicle credits use the 2026 liquid reference (85.3); gaseous reference is flat at 67.8.")
header(ws, 4, ["Project type", "Growth assumption"])
for i, (typ, g) in enumerate([("Biogas", 0.0), ("RNG", 0.03), ("EV", 0.15)], 5):
    ws.cell(row=i, column=1, value=typ)
    c = ws.cell(row=i, column=2, value=g); c.font = BLUE; c.fill = YELLOW; c.number_format = "0.0%"
ws["C7"] = "ASSUMPTION - not based on client plans; replace with project-specific capacity data."; ws["C7"].font = NOTE
name("GrowthType", "Forecast_2026!$A$5:$A$7"); name("GrowthRate", "Forecast_2026!$B$5:$B$7")
months = [f"2025-{m:02d}" for m in range(1, 13)]
hdr = ["Project", "Pathway", "Type", "2025 credits (t)", "2025 volume"] + [f"2026-{m:02d} volume" for m in range(1, 13)] + \
      ["2026 volume", "Credits per unit 2026", "2026 credits (t)", "Base revenue ($)", "Change vs 2025"]
header(ws, 10, hdr)
combos = py.groupby(["project_id", "credit_pathway"]).size().reset_index()[["project_id", "credit_pathway"]]
for i, x in enumerate(combos.itertuples(), 11):
    ws.cell(row=i, column=1, value=x.project_id).font = BLUE
    ws.cell(row=i, column=2, value=x.credit_pathway).font = BLUE
    ws.cell(row=i, column=3, value=f"=INDEX(PrjType,MATCH(A{i},PrjID,0))").font = GREEN
    ws.cell(row=i, column=4, value=f"=SUMIFS(Data_Monthly!$H$5:$H${DM_LAST},Data_Monthly!$A$5:$A${DM_LAST},A{i},Data_Monthly!$E$5:$E${DM_LAST},B{i})").number_format = NUM1
    ws.cell(row=i, column=5, value=f"=SUMIFS(Data_Monthly!$G$5:$G${DM_LAST},Data_Monthly!$A$5:$A${DM_LAST},A{i},Data_Monthly!$E$5:$E${DM_LAST},B{i})").number_format = NUM
    for k, m in enumerate(months):
        ws.cell(row=i, column=6 + k, value=(
            f'=SUMIFS(Data_Monthly!$G$5:$G${DM_LAST},Data_Monthly!$A$5:$A${DM_LAST},$A{i},Data_Monthly!$E$5:$E${DM_LAST},$B{i},'
            f'Data_Monthly!$F$5:$F${DM_LAST},"{m}")*(1+INDEX(GrowthRate,MATCH($C{i},GrowthType,0)))')).number_format = NUM
    ws.cell(row=i, column=18, value=f"=SUM(F{i}:Q{i})").number_format = NUM
    ws.cell(row=i, column=19, value=(
        f'=IF(LEFT(B{i},2)="EV",MAX(0,EER_Used*INDEX(CIref_Liquid,MATCH(2026,Years,0))-INDEX(GridCI,MATCH(INDEX(PrjProv,MATCH(A{i},PrjID,0)),Prov,0)))*ED_Elec/1000000,'
        f'IF(B{i}="RNG_S99",MAX(0,INDEX(CIref_Liquid,MATCH(2026,Years,0))-INDEX(PrjCI,MATCH(A{i},PrjID,0))+NG_CI-INDEX(CIref_Gas,MATCH(2026,Years,0)))*ED_RNG/1000000,'
        f'IFERROR(D{i}/E{i},0)))')).number_format = "0.000000"
    ws.cell(row=i, column=20, value=f"=R{i}*S{i}").number_format = NUM1
    ws.cell(row=i, column=21, value=f"=T{i}*Price_Base").number_format = CAD
    ws.cell(row=i, column=22, value=f"=IFERROR(T{i}/D{i}-1,0)").number_format = PCT
FC_LAST = 10 + len(combos)
ws.cell(row=FC_LAST + 1, column=1, value="Total").font = BOLD
for col in ("D", "T", "U"):
    c = ws[f"{col}{FC_LAST + 1}"]; c.value = f"=SUM({col}11:{col}{FC_LAST})"; c.font = BOLD
    c.number_format = CAD if col == "U" else NUM
widths(ws, [9, 12, 8, 13, 13] + [11] * 12 + [13, 12, 13, 14, 11])
ws.freeze_panes = "C11"

# =====================================================================
# Reconciliation
# =====================================================================
ws = wb.create_sheet("Reconciliation")
title(ws, "Client estimate vs workbook calculation - quarterly (materiality: 1% or 0.5 t)")
header(ws, 4, ["Report ID", "Project", "Period", "Quarter", "Client estimate (t)", "Workbook calc (t)",
               "Variance (t)", "Variance %", "Eligible records", "Quarantined records", "Adjusted calc incl. quarantine est. (t)",
               "Adjusted variance %", "Status", "Documentation", "Days late"])
allcc = pd.read_csv(C / "credit_calculations.csv")
cnt = allcc.groupby(["project_id", "quarter"]).credit_eligible.agg(elig="sum", total="size")
for i, x in enumerate(reg.sort_values(["project_id", "reporting_period"]).itertuples(), 5):
    qk = (x.project_id, x.reporting_period[-2:])
    el = int(cnt.elig.get(qk, 0)); qu = int(cnt.total.get(qk, 0)) - el
    for k, v in {1: x.report_id, 2: x.project_id, 3: x.reporting_period, 5: x.client_estimated_credits,
                 9: el, 10: qu, 14: x.supporting_documentation,
                 15: None if pd.isna(x.days_late) else int(x.days_late)}.items():
        ws.cell(row=i, column=k, value=v).font = BLUE
    ws.cell(row=i, column=4, value=f"=RIGHT(C{i},2)")
    ws.cell(row=i, column=6, value=f"=IFERROR(INDEX(QR_Vals,MATCH(B{i},QR_Proj,0),MATCH(D{i}&\" credits (t)\",QR_Q,0)),0)").font = GREEN
    ws.cell(row=i, column=7, value=f"=E{i}-F{i}")
    ws.cell(row=i, column=8, value=f'=IFERROR(G{i}/F{i},"n/a")')
    ws.cell(row=i, column=11, value=f"=F{i}+IFERROR(F{i}/I{i}*J{i},0)")
    ws.cell(row=i, column=12, value=f'=IFERROR((E{i}-K{i})/K{i},"n/a")')
    ws.cell(row=i, column=13, value=(
        f'=IF(AND(E{i}=0,F{i}=0),"Zero credits",IF(OR(ABS(G{i})<=AbsFloor,ABS(IFERROR(G{i}/F{i},1))<=Materiality),"OK",'
        f'IF(OR(ABS(E{i}-K{i})<=AbsFloor,ABS(IFERROR((E{i}-K{i})/K{i},1))<=Materiality),"Explained by quarantine","Investigate")))'))
    for col, fmt in {5: NUM1, 6: NUM1, 7: NUM1, 8: "0.0%", 9: NUM, 10: NUM, 11: NUM1, 12: "0.0%"}.items():
        ws.cell(row=i, column=col).number_format = fmt
RC_LAST = 4 + len(reg)
ws.conditional_formatting.add(f"M5:M{RC_LAST}", CellIsRule(operator="equal", formula=['"Investigate"'], fill=REDF))
ws.conditional_formatting.add(f"M5:M{RC_LAST}", CellIsRule(operator="equal", formula=['"OK"'], fill=GRNF))
ws.conditional_formatting.add(f"N5:N{RC_LAST}", CellIsRule(operator="notEqual", formula=['"Complete"'], fill=PatternFill("solid", fgColor="FFE699")))
ws.conditional_formatting.add(f"O5:O{RC_LAST}", CellIsRule(operator="greaterThan", formula=["0"], fill=REDF))
ws.cell(row=RC_LAST + 2, column=1, value="Investigate count").font = BOLD
ws.cell(row=RC_LAST + 2, column=3, value=f'=COUNTIF(M5:M{RC_LAST},"Investigate")')
ws.cell(row=RC_LAST + 3, column=1, value="Missing report: P18 2025-Q3 has no client row (see data quality log).").font = NOTE
widths(ws, [9, 8, 9, 8, 13, 13, 11, 10, 10, 11, 16, 11, 22, 34, 9])
ws.freeze_panes = "C5"

# =====================================================================
# Quick_Calc
# =====================================================================
ws = wb.create_sheet("Quick_Calc")
title(ws, "Single-project quick calculator (edit yellow cells)")
inputs = [("Pathway", "EV_S102"), ("Province", "ON"), ("Compliance year", 2025),
          ("Quantity (m3 for biogas/RNG, kWh for EV)", 100000),
          ("Fuel CI (gCO2e/MJ) - biogas/RNG only", 20), ("Electricity generated (MJ) - s.96 only", 0)]
for i, (k, v) in enumerate(inputs, 4):
    ws.cell(row=i, column=1, value=k)
    c = ws.cell(row=i, column=2, value=v); c.font, c.fill = BLUE, YELLOW
dv1 = DataValidation(type="list", formula1='"BIOGAS_S95,BIOGAS_S96,RNG_S95,RNG_S99,EV_S101,EV_S102"'); ws.add_data_validation(dv1); dv1.add("B4")
dv2 = DataValidation(type="list", formula1="=Prov"); ws.add_data_validation(dv2); dv2.add("B5")
dv3 = DataValidation(type="list", formula1="=Years"); ws.add_data_validation(dv3); dv3.add("B6")
outs = [
    ("Reference CI used", '=IF(OR(LEFT(B4,2)="EV",B4="RNG_S99"),INDEX(CIref_Liquid,MATCH(B6,Years,0)),IF(B4="BIOGAS_S96",INDEX(GridCI_S96,MATCH(B5,Prov,0)),INDEX(CIref_Gas,MATCH(B6,Years,0))))'),
    ("EER", '=IF(LEFT(B4,2)="EV",EER_Used,1)'),
    ("CI of fuel / energy", '=IF(LEFT(B4,2)="EV",INDEX(GridCI,MATCH(B5,Prov,0)),IF(B4="BIOGAS_S96",IFERROR(B8*B7*ED_Biogas/B9,0),B8))'),
    ("CIdiff2 (s.99 only)", '=IF(B4="RNG_S99",NG_CI-INDEX(CIref_Gas,MATCH(B6,Years,0)),0)'),
    ("CIdiff (gCO2e/MJ)", "=B12*B11-B13+B14"),
    ("Energy credited (MJ)", '=IF(LEFT(B4,2)="EV",B7*ED_Elec,IF(B4="BIOGAS_S96",B9,IF(LEFT(B4,3)="RNG",B7*ED_RNG,B7*ED_Biogas)))'),
    ("Estimated credits (t CO2e)", "=MAX(0,B15)*B16/1000000"),
    ("Value - Low", "=B17*Price_Low"), ("Value - Base", "=B17*Price_Base"),
    ("Value - High", "=B17*Price_High"), ("Value - Ceiling", "=B17*Price_Ceiling"),
    ("Check", '=IF(B15<=0,"No credits: CI of fuel/energy is at or above the reference","OK")'),
]
for i, (k, f_) in enumerate(outs, 11):
    ws.cell(row=i, column=1, value=k).font = BOLD if "credits" in k else BLACK
    c = ws.cell(row=i, column=2, value=f_)
    c.number_format = CAD if k.startswith("Value") else ("#,##0.00" if i != 16 else NUM)
ws["B17"].font = BOLD
ws["A24"] = "Example: 100,000 kWh in Ontario, 2025, EER 2.5 -> (2.5 x 86.6 - 14) x 360,000 MJ x 1e-6 = 72.9 t"; ws["A24"].font = NOTE
widths(ws, [46, 22])

# =====================================================================
# Project_Lookup (XLOOKUP demo)
# =====================================================================
ws = wb.create_sheet("Project_Lookup")
title(ws, "Project lookup - XLOOKUP (Excel 365/2021) with INDEX/MATCH twin")
ws["A4"] = "Project ID"; ws["B4"] = "P07"; ws["B4"].font = BLUE; ws["B4"].fill = YELLOW
dv4 = DataValidation(type="list", formula1="=PrjID"); ws.add_data_validation(dv4); dv4.add("B4")
header(ws, 6, ["Field", "XLOOKUP result", "INDEX/MATCH result", "Match?"])
look = [("Client", "PrjClient"), ("Type", "PrjType"), ("Province", "PrjProv"), ("Pathway", "PrjPath"),
        ("Registration", "PrjReg"), ("Annual credits (t)", "QR_Annual")]
name("QR_Annual", f"Quarterly_Report!$I$6:$I${QR_LAST}")
for i, (k, rng_) in enumerate(look, 7):
    ws.cell(row=i, column=1, value=k)
    lk = "QR_Proj" if rng_ == "QR_Annual" else "PrjID"
    ws.cell(row=i, column=2, value=f'=IFERROR(_xlfn.XLOOKUP($B$4,{lk},{rng_}),"Not found")')
    ws.cell(row=i, column=3, value=f'=IFERROR(INDEX({rng_},MATCH($B$4,{lk},0)),"Not found")')
    ws.cell(row=i, column=4, value=f'=IF(B{i}=C{i},"Yes","No")')
ws["B12"].number_format = ws["C12"].number_format = NUM1
ws["A14"] = "XLOOKUP needs Excel 365/2021+. Workbook is set to recalculate fully on open."; ws["A14"].font = NOTE
widths(ws, [20, 44, 44, 9])

for s in wb.worksheets:
    s.sheet_view.showGridLines = False
    fonts_default(s)
wb.calculation.fullCalcOnLoad = True
OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print("saved", OUT)
