"""
Taxonomer Dashboard.

Dash front-end that talks to the FastAPI service at API_BASE. The backend
must be running on port 8000 for the dashboard to return results.
"""
import os

import dash
import dash_bootstrap_components as dbc
import requests
from dash import Input, Output, callback, dash_table, dcc, html

API_BASE = os.getenv("TAXONOMER_API", "http://localhost:8000")

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="Taxonomer",
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)

# ---------- Layout ----------

search_controls = dbc.Card(
    dbc.CardBody(
        dbc.Row(
            [
                dbc.Col(
                    [
                        html.Label("Search term", className="small text-muted"),
                        dbc.Input(
                            id="search-input",
                            placeholder="e.g. sapiens, Sac, coli",
                            type="text",
                            value="",
                            debounce=True,
                        ),
                    ],
                    md=5,
                ),
                dbc.Col(
                    [
                        html.Label("Match mode", className="small text-muted"),
                        dcc.Dropdown(
                            id="mode-dropdown",
                            options=[
                                {"label": "Starts with", "value": "startswith"},
                                {"label": "Contains", "value": "contains"},
                                {"label": "Ends with", "value": "endswith"},
                            ],
                            value="contains",
                            clearable=False,
                        ),
                    ],
                    md=3,
                ),
                dbc.Col(
                    [
                        html.Label("Rank filter", className="small text-muted"),
                        dcc.Dropdown(
                            id="rank-dropdown",
                            options=[
                                {"label": "Any rank", "value": ""},
                                {"label": "Kingdom", "value": "kingdom"},
                                {"label": "Phylum", "value": "phylum"},
                                {"label": "Class", "value": "class"},
                                {"label": "Order", "value": "order"},
                                {"label": "Family", "value": "family"},
                                {"label": "Genus", "value": "genus"},
                                {"label": "Species", "value": "species"},
                            ],
                            value="",
                            clearable=False,
                        ),
                    ],
                    md=2,
                ),
                dbc.Col(
                    [
                        html.Label("Kingdom filter", className="small text-muted"),
                        dcc.Dropdown(
                            id="kingdom-dropdown",
                            options=[
                                {"label": "Any kingdom", "value": ""},
                                {"label": "Animalia", "value": "Animalia"},
                                {"label": "Plantae", "value": "Plantae"},
                                {"label": "Fungi", "value": "Fungi"},
                                {"label": "Bacteria", "value": "Bacteria"},
                                {"label": "Archaea", "value": "Archaea"},
                                {"label": "Protista", "value": "Protista"},
                            ],
                            value="",
                            clearable=False,
                        ),
                    ],
                    md=2,
                ),
            ]
        )
    ),
    className="mb-3 shadow-sm",
)

app.layout = dbc.Container(
    [
        html.Div(
            [
                html.H1("Taxonomer", className="mt-4 mb-0"),
                html.P(
                    "A search engine for taxonomic data. "
                    "Query scientific names by starts with, contains, or ends with.",
                    className="text-muted",
                ),
            ]
        ),
        search_controls,
        html.Div(id="status-bar", className="mb-2 small"),
        html.Div(id="results"),
        html.Hr(className="mt-5"),
        html.Footer(
            [
                html.Span("Taxonomer  ·  ", className="text-muted small"),
                html.Span("FastAPI + SQLModel + Dash  ·  ", className="text-muted small"),
                html.A("API docs", href=f"{API_BASE}/docs", target="_blank", className="small"),
            ],
            className="py-3 text-center",
        ),
    ],
    fluid=False,
    className="py-3",
)


# ---------- Callbacks ----------

def _call_api(path: str, params: dict | None = None):
    """Thin wrapper around requests.get that surfaces errors as tuples."""
    try:
        r = requests.get(f"{API_BASE}{path}", params=params or {}, timeout=5)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.ConnectionError:
        return None, "Cannot reach the API. Is the FastAPI server running on port 8000?"
    except requests.exceptions.HTTPError as e:
        return None, f"API error: {e.response.status_code} {e.response.reason}"
    except Exception as e:
        return None, f"Unexpected error: {e}"


@callback(
    [Output("results", "children"), Output("status-bar", "children")],
    [
        Input("search-input", "value"),
        Input("mode-dropdown", "value"),
        Input("rank-dropdown", "value"),
        Input("kingdom-dropdown", "value"),
    ],
)
def update_results(query, mode, rank, kingdom):
    # Idle state: show DB stats as a teaser
    if not query or len(query.strip()) < 1:
        stats, err = _call_api("/stats")
        if err:
            return html.Div(), dbc.Alert(err, color="danger", className="mb-0 py-2")
        ranks_breakdown = ", ".join(f"{k}: {v}" for k, v in stats["by_rank"].items())
        return (
            html.Div(),
            html.Span(
                f"Database contains {stats['total']} taxa ({ranks_breakdown}). "
                f"Enter a search term to begin.",
                className="text-muted",
            ),
        )

    params = {"q": query.strip(), "mode": mode, "limit": 200}
    if rank:
        params["rank"] = rank
    if kingdom:
        params["kingdom"] = kingdom

    results, err = _call_api("/search", params=params)
    if err:
        return html.Div(), dbc.Alert(err, color="danger", className="mb-0 py-2")

    if not results:
        return (
            dbc.Alert("No taxa matched that query. Try a different term or loosen the filters.", color="info"),
            html.Span("0 results", className="text-muted"),
        )

    table = dash_table.DataTable(
        columns=[
            {"name": "Scientific name", "id": "scientific_name"},
            {"name": "Common name", "id": "common_name"},
            {"name": "Rank", "id": "rank"},
            {"name": "Kingdom", "id": "kingdom"},
            {"name": "Parent", "id": "parent_name"},
            {"name": "NCBI TaxID", "id": "ncbi_taxid"},
        ],
        data=results,
        page_size=25,
        sort_action="native",
        filter_action="native",
        style_cell={"textAlign": "left", "padding": "10px", "fontFamily": "system-ui, sans-serif"},
        style_header={"backgroundColor": "#2c3e50", "color": "white", "fontWeight": "600"},
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#f8f9fa"},
            {"if": {"filter_query": "{rank} = 'species'"}, "fontStyle": "italic"},
        ],
        style_table={"overflowX": "auto"},
    )

    summary = (
        f"{len(results)} result{'s' if len(results) != 1 else ''} for "
        f"'{query.strip()}' ({mode}"
        + (f", rank={rank}" if rank else "")
        + (f", kingdom={kingdom}" if kingdom else "")
        + ")"
    )
    return table, html.Span(summary, className="text-muted")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)
