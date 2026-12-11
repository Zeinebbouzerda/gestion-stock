"""Graphiques Plotly : fonctions pures qui prennent des DataFrames et renvoient une figure."""
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

PRIMARY, CYAN, GREEN, AMBER, RED, SLATE = "#4F46E5", "#06B6D4", "#10B981", "#F59E0B", "#EF4444", "#64748B"
PALETTE = [PRIMARY, CYAN, GREEN, AMBER, "#8B5CF6", "#EC4899", RED, SLATE]
JOURS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]


def _style(fig, titre=None, hauteur=380):
    fig.update_layout(
        title=dict(text=titre, font=dict(size=16, color="#0F172A"), x=0.01) if titre else None,
        height=hauteur, margin=dict(l=10, r=10, t=50 if titre else 20, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#334155"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hoverlabel=dict(bgcolor="white", font_size=13),
        colorway=PALETTE,
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#E8ECF4", zeroline=False)
    return fig


def _vide(msg="Aucune donnée pour cette sélection"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=SLATE))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return _style(fig)


def fig_ca_marge(df, freq="W"):
    if df.empty:
        return _vide()
    g = df.set_index("date_vente")[["chiffre_affaires", "marge"]].resample(freq).sum()
    fig = go.Figure()
    fig.add_bar(x=g.index, y=g["chiffre_affaires"], name="Chiffre d'affaires", marker_color=PRIMARY, opacity=0.85)
    fig.add_scatter(x=g.index, y=g["marge"], name="Marge", mode="lines+markers",
                    line=dict(color=GREEN, width=3), marker=dict(size=6))
    return _style(fig, "Chiffre d'affaires et marge")


def fig_top_produits(df, n=8):
    if df.empty:
        return _vide()
    g = df.groupby("nom")["chiffre_affaires"].sum().sort_values().tail(n)
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker=dict(color=g.values, colorscale=[[0, "#C7D2FE"], [1, PRIMARY]]),
                           text=[f"{v:,.0f}" for v in g.values], textposition="outside"))
    fig.update_layout(showlegend=False)
    return _style(fig, f"Top {len(g)} produits (CA)")


def fig_categories(df):
    if df.empty:
        return _vide()
    g = df.groupby("categorie")["chiffre_affaires"].sum().reset_index()
    fig = px.pie(g, names="categorie", values="chiffre_affaires", hole=0.6, color_discrete_sequence=PALETTE)
    fig.update_traces(textinfo="percent", hovertemplate="%{label}<br>%{value:,.0f} (%{percent})")
    fig.add_annotation(text=f"<b>{g['chiffre_affaires'].sum():,.0f}</b><br>CA total", showarrow=False, font=dict(size=14))
    return _style(fig, "Répartition par catégorie")


def fig_heatmap(df):
    if df.empty:
        return _vide()
    d = df.copy()
    d["jour"] = d["date_vente"].dt.dayofweek
    d["mois"] = d["date_vente"].dt.to_period("M").astype(str)
    p = d.pivot_table(index="jour", columns="mois", values="quantite", aggfunc="sum", fill_value=0).reindex(range(7), fill_value=0)
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=JOURS, colorscale=[[0, "#EEF2FF"], [1, PRIMARY]],
                               hovertemplate="%{y} %{x}<br>%{z} unités<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _style(fig, "Intensité des ventes : jour de semaine × mois")


def fig_pareto(df):
    """Analyse ABC : A = 80 % du CA, B = 80-95 %, C = reste."""
    if df.empty:
        return _vide()
    g = df.groupby("nom")["chiffre_affaires"].sum().sort_values(ascending=False)
    cum = g.cumsum() / g.sum() * 100
    couleurs = [PRIMARY if c - v / g.sum() * 100 < 80 else (CYAN if c - v / g.sum() * 100 < 95 else "#CBD5E1")
                for v, c in zip(g.values, cum.values)]
    fig = go.Figure()
    fig.add_bar(x=g.index, y=g.values, marker_color=couleurs, name="CA")
    fig.add_scatter(x=g.index, y=cum.values, yaxis="y2", name="% cumulé", mode="lines+markers", line=dict(color=AMBER, width=3))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], ticksuffix=" %", showgrid=False))
    return _style(fig, "Analyse ABC (Pareto)")


def fig_marge_volume(df):
    if df.empty:
        return _vide()
    g = df.groupby(["nom", "categorie"]).agg(quantite=("quantite", "sum"), marge=("marge", "sum"),
                                              ca=("chiffre_affaires", "sum")).reset_index()
    fig = px.scatter(g, x="quantite", y="marge", size="ca", color="categorie", text="nom",
                     color_discrete_sequence=PALETTE, size_max=48)
    fig.update_traces(textposition="top center")
    fig.update_xaxes(title="Unités vendues"); fig.update_yaxes(title="Marge")
    return _style(fig, "Volume vs marge (taille = CA)")


def fig_stock(stock):
    if stock.empty:
        return _vide()
    s = stock.sort_values("quantite")
    couleurs = [RED if a else GREEN for a in s["alerte"]]
    fig = go.Figure()
    fig.add_bar(y=s["nom"], x=s["quantite"], orientation="h", marker_color=couleurs, name="Stock actuel")
    fig.add_scatter(y=s["nom"], x=s["seuil_alerte"], mode="markers", name="Seuil d'alerte",
                    marker=dict(symbol="line-ns-open", size=20, line=dict(width=3, color="#0F172A")))
    return _style(fig, "Stock actuel vs seuil d'alerte")


def fig_rotation(rot):
    r = rot.dropna(subset=["rotation"])
    if r.empty:
        return _vide()
    r = r.sort_values("rotation")
    fig = go.Figure(go.Bar(x=r["rotation"], y=r["nom"], orientation="h",
                           marker=dict(color=r["rotation"], colorscale=[[0, "#A7F3D0"], [1, GREEN]]),
                           text=[f"{v:.1f}×" for v in r["rotation"]], textposition="outside"))
    return _style(fig, "Rotation du stock (ventes / stock actuel)")


def fig_stock_valeur(stock):
    if stock.empty:
        return _vide()
    g = stock.groupby("categorie")["valeur_stock"].sum().reset_index()
    fig = px.treemap(g, path=["categorie"], values="valeur_stock", color="valeur_stock",
                     color_continuous_scale=["#E0E7FF", PRIMARY])
    fig.update_layout(coloraxis_showscale=False)
    return _style(fig, "Valeur du stock par catégorie")


def fig_prevision(hist, pred, bas, haut, nom, jours_hist=60):
    fig = go.Figure()
    h = hist.tail(jours_hist)
    fig.add_scatter(x=h.index, y=h.values, name="Historique", mode="lines", line=dict(color=SLATE, width=2))
    fig.add_scatter(x=list(haut.index) + list(bas.index[::-1]), y=list(haut.values) + list(bas.values[::-1]),
                    fill="toself", fillcolor="rgba(79,70,229,0.15)", line=dict(width=0), name="Fourchette ≈ 80 %", hoverinfo="skip")
    fig.add_scatter(x=pred.index, y=pred.values, name="Prévision", mode="lines", line=dict(color=PRIMARY, width=3, dash="dash"))
    fig.add_vline(x=hist.index[-1], line_dash="dot", line_color="#94A3B8")
    return _style(fig, f"Prévision des ventes quotidiennes : {nom}", 420)


def fig_cumul_prevu(pred, stock_actuel):
    """Courbe du stock restant si aucune livraison n'arrive."""
    reste = (stock_actuel - pred.cumsum())
    fig = go.Figure()
    fig.add_scatter(x=reste.index, y=reste.clip(lower=0), fill="tozeroy", line=dict(color=AMBER, width=3),
                    fillcolor="rgba(245,158,11,0.15)", name="Stock restant")
    fig.add_hline(y=0, line_color=RED)
    return _style(fig, "Stock projeté sans réapprovisionnement", 300)
