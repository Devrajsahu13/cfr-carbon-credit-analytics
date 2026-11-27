"""
Render static PNG previews of the four Power BI pages from data/powerbi/.
These are design mockups for the README; the interactive dashboards are built
in Power BI Desktop following powerbi/BUILD_GUIDE.md.
"""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data/powerbi", ROOT / "powerbi/mockups"
OUT.mkdir(parents=True, exist_ok=True)

C = {"Biogas": "#257de0", "RNG": "#f47230", "EV": "#00b894"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})

proj = pd.read_csv(D / "dim_project.csv")
cr = pd.read_csv(D / "fact_credits.csv", parse_dates=["date"]).merge(
    proj[["project_id", "project_type", "province", "client_name", "registration_status"]], on="project_id")
bio = pd.read_csv(D / "fact_biogas_daily.csv", parse_dates=["date"])
rng = pd.read_csv(D / "fact_rng_daily.csv", parse_dates=["date"])
ev = pd.read_csv(D / "fact_ev_sessions.csv", parse_dates=["date"])
rec = pd.read_csv(D / "fact_regulatory_reports.csv")
dq = pd.read_csv(D / "fact_dq_issues.csv")
fc = pd.read_csv(D / "fact_forecast_2026.csv", parse_dates=["date"]).merge(proj[["project_id", "project_type"]], on="project_id")
BASE = 142.19


def frame(title):
    fig = plt.figure(figsize=(16, 9), dpi=110)
    fig.patch.set_facecolor("white")
    fig.text(0.02, 0.96, title, fontsize=18, weight="bold", color=INK)
    fig.text(0.02, 0.925, "SIMULATED DATA - ESTIMATED CREDITS  |  Preview mockup of Power BI page  |  Compliance period 2025",
             fontsize=9, color=INK2)
    return fig


def tiles(fig, items, y=0.80):
    w = 0.95 / len(items)
    for i, (lab, val) in enumerate(items):
        x = 0.02 + i * w
        fig.patches.append(plt.Rectangle((x, y), w - 0.01, 0.1, transform=fig.transFigure,
                                         facecolor="#f5f7f8", edgecolor=GRID, zorder=-1))
        fig.text(x + 0.01, y + 0.065, lab, fontsize=9, color=INK2)
        fig.text(x + 0.01, y + 0.02, val, fontsize=17, weight="bold", color=INK)


def legend(ax, n, loc="center right"):
    if n > 1:
        ax.legend(frameon=False, loc=loc, fontsize=8)


def ttl(ax, t):
    ax.set_title(t, loc="left", fontsize=11, color=INK, weight="bold")


# ---------------------------------------------------------------- Page 1
reg_ok = cr[cr.registration_status == "Registered"]
fig = frame("1  Executive Overview")
tiles(fig, [("Clients", f"{proj.client_id.nunique()}"), ("Projects", f"{len(proj)}"),
            ("Est. credits (registered)", f"{reg_ok.credits_base_t.sum():,.0f} t"),
            ("Potential (pending reg.)", f"{cr[cr.registration_status != 'Registered'].credits_base_t.sum():,.0f} t"),
            ("Value @ $142.19 base", f"${reg_ok.credits_base_t.sum() * BASE / 1e6:,.2f}M"),
            ("Range Low-High", f"${reg_ok.credits_base_t.sum() * 133 / 1e6:,.1f}-{reg_ok.credits_base_t.sum() * 157.07 / 1e6:,.1f}M")])
ax = fig.add_axes([0.05, 0.42, 0.42, 0.32])
m = cr.groupby([cr.date.dt.month, "project_type"]).credits_base_t.sum().unstack().fillna(0)
for t in ["Biogas", "RNG", "EV"]:
    ax.plot(m.index, m[t], color=C[t], lw=2, marker="o", ms=4, label=t)
ax.set_xticks(range(1, 13)); ax.set_xticklabels(pd.date_range("2025-01", periods=12, freq="MS").strftime("%b"))
ax.set_ylabel("t CO2e"); ttl(ax, "Monthly estimated credits by project type"); legend(ax, 3)
ax.set_ylim(0, None)
ax = fig.add_axes([0.55, 0.42, 0.42, 0.32])
p = cr.groupby("province").credits_base_t.sum().sort_values()
ax.barh(p.index, p.values, color=C["Biogas"], height=0.6)
for i, v in enumerate(p.values):
    ax.text(v, i, f" {v:,.0f}", va="center", fontsize=8, color=INK2)
ax.set_xlabel("t CO2e"); ttl(ax, "Credits by province"); ax.grid(axis="y", visible=False)
ax = fig.add_axes([0.2, 0.05, 0.77, 0.3])
c = cr.groupby(["client_name", "project_type"]).credits_base_t.sum().unstack().fillna(0)
c = c.loc[c.sum(axis=1).sort_values().index]
lbl = [n.replace(" (SIMULATED)", "") for n in c.index]
left = 0
for t in ["Biogas", "RNG", "EV"]:
    if t in c:
        ax.barh(lbl, c[t], left=left, color=C[t], height=0.65, label=t, edgecolor="white", linewidth=1)
        left = left + c[t]
ax.tick_params(axis="y", labelsize=8); ax.set_xlabel("t CO2e"); ttl(ax, "Credits by client"); legend(ax, 3, "lower right")
ax.grid(axis="y", visible=False)
fig.savefig(OUT / "page1_executive_overview.png"); plt.close(fig)

# ---------------------------------------------------------------- Page 2
fig = frame("2  Clean Energy Analytics")
b_ok, r_ok, e_ok = bio[bio.credit_eligible], rng[rng.credit_eligible], ev[ev.credit_eligible]
tiles(fig, [("Biogas produced", f"{b_ok.biogas_m3.sum() / 1e6:,.1f}M m3"),
            ("RNG produced", f"{r_ok.rng_produced_m3.sum() / 1e6:,.1f}M m3"),
            ("Avg RNG purity", f"{r_ok.methane_purity_pct.mean():.1f}%"),
            ("EV sessions", f"{len(e_ok):,}"), ("EV energy", f"{e_ok.energy_delivered.sum() / 1000:,.0f} MWh"),
            ("CH4 leakage (biogas)", f"{100 * b_ok.methane_leakage_m3.sum() / (b_ok.biogas_m3 * b_ok.methane_pct / 100).sum():.2f}%")])
ax = fig.add_axes([0.05, 0.42, 0.42, 0.32])
w = b_ok.set_index("date").biogas_m3.resample("W-SUN").sum().iloc[1:-1] / 1000
ax.plot(w.index, w.values, color=C["Biogas"], lw=2); ttl(ax, "Biogas production, weekly (000 m3)"); ax.set_ylim(0, None)
ax = fig.add_axes([0.55, 0.42, 0.42, 0.32])
rp = r_ok.groupby("project_id").agg(rng=("rng_produced_m3", "sum"), purity=("methane_purity_pct", "mean"))
ax.bar(rp.index, rp.rng / 1e6, color=C["RNG"], width=0.6)
for i, (v, pu) in enumerate(zip(rp.rng / 1e6, rp.purity)):
    ax.text(i, v, f"{pu:.1f}% CH4", ha="center", va="bottom", fontsize=8, color=INK2)
ttl(ax, "RNG production by project (M m3) - label = avg purity")
ax = fig.add_axes([0.05, 0.06, 0.42, 0.27])
em = e_ok.groupby([e_ok.date.dt.month]).energy_delivered.sum() / 1000
ax.bar(em.index, em.values, color=C["EV"], width=0.6)
ax.set_xticks(range(1, 13)); ax.set_xticklabels(pd.date_range("2025-01", periods=12, freq="MS").strftime("%b"))
ttl(ax, "EV energy delivered by month (MWh)")
ax = fig.add_axes([0.55, 0.06, 0.42, 0.27])
vt = e_ok.groupby("vehicle_type").energy_delivered.mean().sort_values()
ax.barh(vt.index, vt.values, color=C["EV"], height=0.6); ttl(ax, "Average kWh per session by vehicle type")
ax.grid(axis="y", visible=False)
fig.savefig(OUT / "page2_clean_energy_analytics.png"); plt.close(fig)

# ---------------------------------------------------------------- Page 3
fig = frame("3  Carbon Credit Analytics")
tot25 = reg_ok.credits_base_t.sum()
tiles(fig, [("2025 credits (registered)", f"{tot25:,.0f} t"), ("2026 forecast", f"{fc.forecast_credits_t.sum():,.0f} t"),
            ("2026 value - base", f"${fc.revenue_base_cad.sum() / 1e6:,.2f}M"),
            ("EV uplift if Specs EER", f"+{(cr.credits_eer_scenario_t - cr.credits_base_t).sum():,.0f} t"),
            ("CIref liquid 2025 -> 2026", "86.6 -> 85.3")])
ax = fig.add_axes([0.05, 0.42, 0.42, 0.32])
ci = proj.copy()
ci["ci"] = ci.apply(lambda r: r.assumed_ci_gco2e_mj if r.project_type != "EV" else
                    {"ON": 14, "QC": 5, "BC": 11, "AB": 218, "NS": 224, "MB": 7, "SK": 237}[r.province], axis=1)
ci = ci.sort_values("ci")
ax.barh(ci.project_id, ci.ci, color=[C[t] for t in ci.project_type], height=0.6)
ax.axvline(67.8, color=INK2, lw=1, ls="--"); ax.text(68.5, 0, "67.8 gaseous ref", fontsize=8, color=INK2)
ax.axvline(216.5, color=INK2, lw=1, ls=":"); ax.text(214, 4, "EV threshold\n2.5 x 86.6 = 216.5", fontsize=8, color=INK2, ha="right")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=C[t], label=t) for t in C], frameon=False, loc="center right", fontsize=8)
ttl(ax, "Carbon intensity by project (gCO2e/MJ)"); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=7)
ax = fig.add_axes([0.55, 0.42, 0.42, 0.32])
scen = {"Low $133": 133, "Base $142.19": 142.19, "High $157.07": 157.07, "Ceiling $350": 350}
ax.bar(list(scen), [tot25 * v / 1e6 for v in scen.values()], color=C["Biogas"], width=0.55)
for i, v in enumerate(scen.values()):
    ax.text(i, tot25 * v / 1e6, f"${tot25 * v / 1e6:,.1f}M", ha="center", va="bottom", fontsize=9, color=INK)
ttl(ax, "2025 credit value by price scenario (CAD)")
ax = fig.add_axes([0.05, 0.06, 0.92, 0.27])
a = cr.groupby(cr.date.dt.month).credits_base_t.sum()
f = fc.groupby(fc.date.dt.month).forecast_credits_t.sum()
ax.plot(range(1, 13), a.values, color=C["Biogas"], lw=2, marker="o", ms=4, label="2025 estimated")
ax.plot(range(13, 25), f.values, color=C["RNG"], lw=2, ls="--", marker="o", ms=4, label="2026 forecast")
ax.set_xticks(range(1, 25)); ax.set_xticklabels(list(pd.date_range("2025-01", periods=24, freq="MS").strftime("%b %y")), fontsize=7)
ttl(ax, "Monthly credits - actual estimate and forecast (t CO2e)"); legend(ax, 2, "lower right"); ax.set_ylim(0, None)
fig.savefig(OUT / "page3_carbon_credit_analytics.png"); plt.close(fig)

# ---------------------------------------------------------------- Page 4
fig = frame("4  Data Quality & Compliance")
quarantined = (~cr.credit_eligible).sum()
tiles(fig, [("Issues logged", f"{len(dq):,}"), ("High severity", f"{(dq.severity == 'High').sum():,}"),
            ("Records quarantined", f"{quarantined:,}"), ("Reconciliation exceptions", f"{(rec.reconciliation_status == 'Investigate').sum()}"),
            ("Missing reports", f"{(rec.reconciliation_status == 'Missing client report').sum()}"),
            ("Late submissions", f"{(rec.days_late.fillna(0) > 0).sum()}")])
ax = fig.add_axes([0.17, 0.42, 0.33, 0.32])
it = dq[dq.severity != "Info"].issue_type.value_counts().head(10).sort_values()
ax.barh(it.index, it.values, color=C["Biogas"], height=0.6); ttl(ax, "Top issue types (excl. info)")
ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=8)
ax = fig.add_axes([0.58, 0.42, 0.39, 0.32])
vs = proj.verification_status.value_counts()
ax.bar(vs.index, vs.values, color=C["RNG"], width=0.5); ttl(ax, "Projects by verification status")
ax = fig.add_axes([0.05, 0.04, 0.92, 0.3]); ax.axis("off")
ex = rec[rec.reconciliation_status.isin(["Investigate", "Missing client report"])][
    ["project_id", "reporting_period", "client_estimated_credits", "calculated_credits", "variance_pct", "suspected_root_cause"]].copy()
ex["variance_pct"] = ex.variance_pct.map(lambda v: "" if pd.isna(v) else f"{v:,.1f}%")
ex["client_estimated_credits"] = ex.client_estimated_credits.map(lambda v: "-" if pd.isna(v) else f"{v:,.1f}")
ex["calculated_credits"] = ex.calculated_credits.map(lambda v: f"{v:,.1f}")
ex["suspected_root_cause"] = ex.suspected_root_cause.fillna("Report not received").str.split(" \\(").str[0]
tb = ax.table(cellText=ex.values, colLabels=["Project", "Period", "Client est. (t)", "Calculated (t)", "Variance", "Suspected root cause"],
              loc="upper center", cellLoc="left", colWidths=[0.06, 0.07, 0.09, 0.09, 0.07, 0.62])
tb.auto_set_font_size(False); tb.set_fontsize(8); tb.scale(1, 1.5)
for (r_, c_), cell in tb.get_celld().items():
    cell.set_edgecolor(GRID)
    if r_ == 0:
        cell.set_facecolor("#1F4E5A"); cell.get_text().set_color("white")
ax.set_title("Reconciliation exceptions - client estimates vs calculated", loc="left", fontsize=11, weight="bold")
fig.savefig(OUT / "page4_data_quality_compliance.png"); plt.close(fig)
print("previews written to", OUT)
