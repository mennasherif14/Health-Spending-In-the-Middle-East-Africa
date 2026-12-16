"""Interactive dashboard (Plotly Dash) for Project 21 - Health Spending in the Middle East & Africa.

    python main.py        # first: produces data/final/ and data/interim/
    python dashboard.py   # then open http://127.0.0.1:8050 in a browser

The dashboard only READS the files written by the pipeline (nothing is recomputed or
downloaded), so it works offline and always shows the numbers of the last run.
It is an extra for exploring the results; the graded figures are still the six
pandas figures in reports/figures/.
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

from src.config import load_config

# ------------------------------------------------------------------ data
cfg = load_config()
A = cfg["abs"]
BASE = cfg["years"]["constant_dollar_base_year"]
CONST = f"che_pc_const_usd_{BASE}"
FINAL_FILE = A["final_dir"] / "health_indicators_by_country_year.csv"
if not FINAL_FILE.exists():
    sys.exit("data/final/health_indicators_by_country_year.csv not found - run `python main.py` first.")

final = pd.read_csv(FINAL_FILE)
ten = pd.read_csv(A["final_dir"] / "ten_year_change_constant_usd.csv")
comp = pd.read_csv(A["interim_dir"] / "wb_vs_who_comparison.csv")
rec = pd.read_csv(A["interim_dir"] / "row_count_reconciliation.csv")
val_text = (A["reports_dir"] / "validation_report.md").read_text(encoding="utf-8")
n_pass, n_fail = len(re.findall(r"\| PASS \|", val_text)), len(re.findall(r"\| FAIL \|", val_text))

INDICATORS = {
    CONST: f"Health spending per person (constant {BASE} US$)",
    "che_pc_usd": "Health spending per person (current US$)",
    "che_pc_ppp": "Health spending per person (PPP, current international $)",
    "gghe_share_che": "Government share of health spending (%)",
    "che_gdp_pct": "Health spending (% of GDP)",
    "life_expectancy": "Life expectancy at birth (years)",
    "under5_mortality": "Under-5 mortality (per 1,000 live births)",
}
SOURCE_COL = {c: f"{c}_source" for c in INDICATORS if c != CONST}
SOURCE_COL[CONST] = "che_pc_usd_source"          # constant $ are derived from current US$
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#7a5af8", "#8a6d3b"]
REGIONS = sorted(final["wb_region"].unique())
REGION_COLOR = {r: SERIES[i] for i, r in enumerate(REGIONS)}
COUNTRY = final.drop_duplicates("iso3").set_index("iso3")["country_name"].to_dict()
Y0, Y1 = int(final["year"].min()), int(final["year"].max())
DEFAULT_COUNTRIES = [c for c in [cfg["scope"]["focus_country"]] + cfg["scope"]["neighbours"] if c in COUNTRY]

# ------------------------------------------------------------------ layout helpers
CARD = {"background": "#ffffff", "border": "1px solid #e6e6e6", "borderRadius": "10px", "padding": "14px 18px"}
PAGE = {"fontFamily": "Segoe UI, Arial, sans-serif", "background": "#f6f7f9", "padding": "18px 26px",
        "color": "#1f2328", "minHeight": "100vh"}


def kpi(label, value, note=""):
    return html.Div([html.Div(label, style={"fontSize": "12px", "color": "#6b6b6b"}),
                     html.Div(value, style={"fontSize": "24px", "fontWeight": 600}),
                     html.Div(note, style={"fontSize": "11px", "color": "#6b6b6b"})],
                    style={**CARD, "flex": "1", "minWidth": "150px"})


def control(label, component, width="24%"):
    return html.Div([html.Label(label, style={"fontSize": "12px", "fontWeight": 600}), component],
                    style={"width": width, "minWidth": "220px"})


def style_fig(fig, title):
    fig.update_layout(template="plotly_white", title=title, title_font_size=15, margin=dict(l=10, r=10, t=50, b=10),
                      legend_title_text="", font=dict(family="Segoe UI, Arial, sans-serif", size=12), height=480)
    return fig


def empty(msg):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color="#6b6b6b"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style_fig(fig, "")


app = Dash(__name__, title="Health Spending - Middle East & Africa")

app.layout = html.Div(style=PAGE, children=[
    html.H2("Health Spending in the Middle East & Africa", style={"margin": "0 0 2px"}),
    html.Div(f"Project 21 - {final['iso3'].nunique()} countries, {Y0}-{Y1}. Sources: World Bank WDI, WHO GHO API, "
             "Wikipedia (WHO table). Data from the last run of `python main.py`.",
             style={"color": "#6b6b6b", "marginBottom": "14px"}),

    html.Div(style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginBottom": "14px"}, children=[
        kpi("Countries", f"{final['iso3'].nunique()}", "World Bank MENA + Sub-Saharan Africa"),
        kpi("Final rows", f"{len(final):,}", f"{final.shape[1]} columns, one row per country-year"),
        kpi("Validation checks", f"{n_pass} / {n_pass + n_fail} PASS", "reports/validation_report.md"),
        kpi("WB vs WHO > 10 %", f"{int(comp['flag_gt_threshold'].sum())}", "country-year pairs flagged"),
        kpi(f"Median spending {Y1}", f"${final.loc[final.year == Y1, CONST].median():,.0f}",
            f"per person, constant {BASE} US$"),
    ]),

    html.Div(style={**CARD, "display": "flex", "gap": "18px", "flexWrap": "wrap", "marginBottom": "14px"}, children=[
        control("Indicator", dcc.Dropdown(id="indicator", options=[{"label": v, "value": k} for k, v in INDICATORS.items()],
                                          value=CONST, clearable=False), "30%"),
        control("Region", dcc.Checklist(id="regions", options=REGIONS, value=REGIONS, inline=True,
                                        inputStyle={"marginRight": "4px", "marginLeft": "8px"}), "24%"),
        control("Countries (trend chart)", dcc.Dropdown(id="countries", multi=True, value=DEFAULT_COUNTRIES,
                                                         options=[{"label": f"{v} ({k})", "value": k}
                                                                  for k, v in sorted(COUNTRY.items(), key=lambda x: x[1])]), "40%"),
        control("Year range (trend chart)", dcc.RangeSlider(id="years", min=Y0, max=Y1, step=1, value=[Y0, Y1],
                                                             marks={y: str(y) for y in range(Y0, Y1 + 1, 4)}), "48%"),
        control("Year (country comparison and scatter)", dcc.Slider(id="year", min=Y0, max=Y1, step=1, value=Y1,
                                                                    marks={y: str(y) for y in range(Y0, Y1 + 1, 4)}), "48%"),
    ]),

    dcc.Tabs(id="tabs", value="trends", children=[
        dcc.Tab(label="Trends", value="trends", children=[
            html.Div(style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginTop": "12px"}, children=[
                html.Div(dcc.Graph(id="trend"), style={**CARD, "flex": "1", "minWidth": "480px"}),
                html.Div(dcc.Graph(id="regional"), style={**CARD, "flex": "1", "minWidth": "480px"}),
            ])]),
        dcc.Tab(label="Compare countries", value="compare", children=[
            html.Div(dcc.Graph(id="ranking"), style={**CARD, "marginTop": "12px"})]),
        dcc.Tab(label="Spending vs outcomes", value="scatter", children=[
            html.Div(style={**CARD, "marginTop": "12px"}, children=[
                dcc.RadioItems(id="outcome", value="life_expectancy", inline=True,
                               options=[{"label": " Life expectancy", "value": "life_expectancy"},
                                        {"label": " Under-5 mortality", "value": "under5_mortality"}],
                               inputStyle={"marginLeft": "12px"}),
                dcc.Graph(id="scatter")])]),
        dcc.Tab(label="10-year change", value="ten", children=[
            html.Div(dcc.Graph(id="tenyear"), style={**CARD, "marginTop": "12px"})]),
        dcc.Tab(label="Data quality", value="quality", children=[
            html.Div(style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginTop": "12px"}, children=[
                html.Div(dcc.Graph(id="recon"), style={**CARD, "flex": "1", "minWidth": "480px"}),
                html.Div(dcc.Graph(id="disagree"), style={**CARD, "flex": "1", "minWidth": "480px"}),
                html.Div(dcc.Graph(id="sources"), style={**CARD, "flex": "1", "minWidth": "480px"}),
            ])]),
        dcc.Tab(label="Data table", value="table", children=[
            html.Div(style={**CARD, "marginTop": "12px"}, children=[dash_table.DataTable(
                id="table", page_size=15, sort_action="native", filter_action="native", export_format="csv",
                style_table={"overflowX": "auto"}, style_cell={"fontFamily": "Segoe UI, Arial", "fontSize": 12, "padding": "4px"},
                style_header={"fontWeight": 600, "background": "#f0f2f5"})])]),
    ]),
    html.Div("Missing values are shown as gaps or blanks, never as zero. Hover any chart for exact values.",
             style={"color": "#6b6b6b", "fontSize": "12px", "marginTop": "10px"}),
])


# ------------------------------------------------------------------ callbacks
def in_regions(df, regions):
    return df[df["wb_region"].isin(regions or [])]


@app.callback(Output("trend", "figure"), Output("regional", "figure"),
              Input("indicator", "value"), Input("countries", "value"), Input("years", "value"), Input("regions", "value"))
def trends(ind, countries, years, regions):
    d = final[final["year"].between(*years)]
    sel = d[d["iso3"].isin(countries or [])]
    if sel.empty:
        f1 = empty("Choose one or more countries")
    else:
        order = [COUNTRY[c] for c in (countries or []) if c in COUNTRY]
        f1 = px.line(sel, x="year", y=ind, color="country_name", markers=True, category_orders={"country_name": order},
                     color_discrete_sequence=SERIES, hover_data={SOURCE_COL[ind]: True})
        f1.update_traces(connectgaps=False)
        style_fig(f1, f"{INDICATORS[ind]} - selected countries")
        f1.update_layout(xaxis_title="Year", yaxis_title=INDICATORS[ind])
    r = in_regions(d, regions).groupby(["wb_region", "year"], as_index=False)[ind].median()
    if r.empty:
        f2 = empty("Choose at least one region")
    else:
        f2 = px.line(r, x="year", y=ind, color="wb_region", markers=True, color_discrete_map=REGION_COLOR)
        style_fig(f2, f"Regional median - {INDICATORS[ind]}")
        f2.update_layout(xaxis_title="Year", yaxis_title=f"Median {INDICATORS[ind]}")
    return f1, f2


@app.callback(Output("ranking", "figure"), Input("indicator", "value"), Input("year", "value"), Input("regions", "value"))
def ranking(ind, year, regions):
    d = in_regions(final[final["year"] == year], regions).dropna(subset=[ind]).sort_values(ind)
    if d.empty:
        return empty(f"No values for {year}")
    fig = px.bar(d, x=ind, y="country_name", orientation="h", color="wb_region", color_discrete_map=REGION_COLOR,
                 hover_data={"iso3": True, SOURCE_COL[ind]: True})
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    style_fig(fig, f"{INDICATORS[ind]}, {year} ({len(d)} countries, sorted)")
    fig.update_layout(height=max(480, 18 * len(d) + 120), xaxis_title=INDICATORS[ind], yaxis_title="")
    med = d[ind].median()
    fig.add_vline(x=med, line_dash="dash", line_color="#333333", annotation_text=f"median {med:,.1f}")
    return fig


@app.callback(Output("scatter", "figure"), Input("outcome", "value"), Input("year", "value"), Input("regions", "value"))
def scatter(outcome, year, regions):
    d = in_regions(final[final["year"] == year], regions).dropna(subset=[CONST, outcome])
    if d.empty:
        return empty(f"No values for {year}")
    fig = px.scatter(d, x=CONST, y=outcome, color="wb_region", color_discrete_map=REGION_COLOR, log_x=True,
                     hover_name="country_name", hover_data={"iso3": True}, text="iso3")
    fig.update_traces(textposition="top center", textfont_size=9, marker=dict(size=10, line=dict(width=1, color="white")))
    r = np.log10(d[CONST]).corr(d[outcome])
    style_fig(fig, f"{INDICATORS[outcome]} vs spending per person, {year} (log scale, n = {len(d)}, r = {r:.2f})")
    fig.update_layout(height=560, xaxis_title=f"{INDICATORS[CONST]} - log scale", yaxis_title=INDICATORS[outcome])
    return fig


@app.callback(Output("tenyear", "figure"), Input("regions", "value"))
def tenyear(regions):
    d = ten[ten["wb_region"].isin(regions or [])].dropna(subset=["pct_change"]).sort_values("pct_change")
    if d.empty:
        return empty("Choose at least one region")
    start, end = [c.split("_")[1] for c in ten.columns if c.startswith("value_")]
    fig = px.bar(d, x="pct_change", y="country", orientation="h", color="wb_region", color_discrete_map=REGION_COLOR,
                 hover_data={f"value_{start}": ":.0f", f"value_{end}": ":.0f", "cagr_pct": ":.1f"})
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    style_fig(fig, f"Change in health spending per person, {start}-{end} (constant {BASE} US$, %)")
    fig.update_layout(height=max(480, 18 * len(d) + 120), xaxis_title="% change", yaxis_title="")
    fig.add_vline(x=0, line_color="#333333")
    missing = ten.loc[ten["pct_change"].isna(), "iso3"].tolist()
    if missing:
        fig.add_annotation(text=f"Unavailable (end point missing): {', '.join(missing)}", xref="paper", yref="paper",
                           x=1, y=0, showarrow=False, font=dict(size=11, color="#6b6b6b"), xanchor="right")
    return fig


@app.callback(Output("recon", "figure"), Output("disagree", "figure"), Output("sources", "figure"),
              Input("indicator", "value"))
def quality(ind):
    r = rec.assign(label=rec["source"] + " - " + rec["indicator"])
    long = r.melt(id_vars="label", value_vars=["kept_records", "rejected_records"], var_name="status", value_name="records")
    long["status"] = long["status"].map({"kept_records": "kept (in final)", "rejected_records": "rejected (with reason)"})
    f1 = px.bar(long, x="records", y="label", color="status", orientation="h",
                color_discrete_map={"kept (in final)": SERIES[0], "rejected (with reason)": "#bdbdbd"})
    style_fig(f1, "Row-count reconciliation: raw records = kept + rejected")
    f1.update_layout(xaxis_title="Records", yaxis_title="", legend=dict(orientation="h", y=-0.15))

    g = comp.groupby("indicator").agg(pairs=("flag_gt_threshold", "size"), flagged=("flag_gt_threshold", "sum")).reset_index()
    g = g.sort_values("flagged")
    f2 = px.bar(g, x="flagged", y="indicator", orientation="h", text="flagged", hover_data={"pairs": True},
                color_discrete_sequence=[SERIES[1]])
    style_fig(f2, f"World Bank vs WHO: pairs differing by more than {cfg['integration']['disagreement_threshold_pct']} %")
    f2.update_layout(xaxis_title="Country-year pairs flagged", yaxis_title="")

    s = final[SOURCE_COL[ind]].fillna("missing").value_counts().rename_axis("source").reset_index(name="rows")
    f3 = px.bar(s, x="source", y="rows", text="rows", color="source",
                color_discrete_map={"WHO": SERIES[0], "WB": SERIES[1], "interpolated": SERIES[3], "missing": "#bdbdbd"})
    style_fig(f3, f"Where the values of '{ind}' come from")
    f3.update_layout(xaxis_title="Source", yaxis_title="Country-year rows", showlegend=False)
    return f1, f2, f3


@app.callback(Output("table", "data"), Output("table", "columns"),
              Input("indicator", "value"), Input("regions", "value"), Input("years", "value"))
def table(ind, regions, years):
    cols = ["iso3", "country_name", "wb_region", "year", ind, SOURCE_COL[ind]]
    if ind != CONST and f"wb_{ind}" in final:
        cols += [f"wb_{ind}"] + ([f"who_{ind}"] if f"who_{ind}" in final else [])
    d = in_regions(final[final["year"].between(*years)], regions)[cols].round(2)
    return d.to_dict("records"), [{"name": c, "id": c} for c in cols]


if __name__ == "__main__":
    print("Dashboard running at http://127.0.0.1:8050  (press Ctrl+C to stop)")
    app.run(debug=False, host="127.0.0.1", port=8050)
