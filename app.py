from datetime import date, timedelta
import pandas as pd
import streamlit as st

import charts as ch
import predictions as pr
import services as sv
from db import init_db
from style import build_css, kpi, kpi_simple

st.set_page_config(page_title="StockPilot", page_icon="📦", layout="wide")
init_db()

# Données de démonstration automatiques (utile sur Streamlit Cloud)
if sv.liste_produits().empty:
    import seed_data
    seed_data.main()
    st.rerun()


def plot(fig):
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)


def fmt(x):
    return f"{x:,.0f}".replace(",", " ")


# ---------------- Barre latérale ----------------
with st.sidebar:
    st.markdown("## 📦 StockPilot")
    page = st.radio("Navigation", ["Vue d'ensemble", "Stock", "Ventes", "Analyses", "Prévisions", "Saisie", "Paramètres"],
                    label_visibility="collapsed")
    st.divider()
    st.markdown("**Filtres**")
    tout = sv.ventes_detail()
    fin_dispo = tout["date_vente"].max().date() if not tout.empty else date.today()
    preset = st.selectbox("Période", ["30 derniers jours", "90 derniers jours", "6 derniers mois", "12 derniers mois", "Personnalisée"], index=1)
    jours = {"30 derniers jours": 30, "90 derniers jours": 90, "6 derniers mois": 182, "12 derniers mois": 365}
    if preset == "Personnalisée":
        deb, fin = (st.date_input("Du / au", (fin_dispo - timedelta(days=60), fin_dispo)) + (fin_dispo,))[:2]
    else:
        fin, deb = fin_dispo, fin_dispo - timedelta(days=jours[preset] - 1)
    cats = sorted(sv.liste_produits()["categorie"].dropna().unique())
    sel_cats = st.multiselect("Catégories", cats, default=cats)
    st.caption(f"Période : {deb:%d/%m/%Y} → {fin:%d/%m/%Y}")
    if page == "Paramètres":
        st.divider()
        st.markdown("**Apparence**")
        st.selectbox("Thème", ["Clair", "Sombre"], key="stockpilot_theme")
        st.slider("Luminosité", min_value=70, max_value=120, value=100,
                  step=5, format="%d %%", key="stockpilot_brightness")

st.markdown(build_css(st.session_state.get("stockpilot_theme", "Clair"),
                      st.session_state.get("stockpilot_brightness", 100)),
            unsafe_allow_html=True)

if page == "Paramètres":
    st.markdown('<div class="hero"><h1>Paramètres</h1><p>Personnalisez l’apparence de StockPilot</p></div>', unsafe_allow_html=True)
    st.markdown("### Apparence de l’application")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="settings-card">**Thème**<br>Choisissez entre une interface claire et une interface sombre. Modifiez le thème dans le panneau latéral.</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="settings-card">**Luminosité**<br>Ajustez le niveau de luminosité de l’interface de 70 % à 120 %.</div>', unsafe_allow_html=True)
    st.caption("Les changements sont appliqués automatiquement.")
else:
    df = tout[(tout["date_vente"] >= pd.Timestamp(deb)) & (tout["date_vente"] <= pd.Timestamp(fin)) & (tout["categorie"].isin(sel_cats))]
    stock = sv.etat_stock()
    stock = stock[stock["categorie"].isin(sel_cats)]
    nb_jours = (pd.Timestamp(fin) - pd.Timestamp(deb)).days + 1
    freq = "D" if nb_jours <= 31 else ("W" if nb_jours <= 200 else "MS")

    st.markdown(f'<div class="hero"><h1>{page}</h1><p>Gestion de stock, suivi des ventes et prévisions de la demande</p></div>',
                unsafe_allow_html=True)

    # ================= VUE D'ENSEMBLE =================
    if page == "Vue d'ensemble":
        k = sv.kpis_periode(tout[tout["categorie"].isin(sel_cats)], deb, fin)
        nb_alertes = int(stock["alerte"].sum())
        c = st.columns(5)
        c[0].markdown(kpi("Chiffre d'affaires", fmt(k["ca"]), k["ca_delta"]), unsafe_allow_html=True)
        c[1].markdown(kpi("Marge", fmt(k["marge"]), k["marge_delta"]), unsafe_allow_html=True)
        c[2].markdown(kpi("Unités vendues", fmt(k["unites"]), k["unites_delta"]), unsafe_allow_html=True)
        c[3].markdown(kpi_simple("Taux de marge", f"{k['taux_marge']:.1f} %"), unsafe_allow_html=True)
        c[4].markdown(kpi_simple("Alertes stock", nb_alertes, "à réapprovisionner" if nb_alertes else "tout va bien",
                                 "down" if nb_alertes else "up"), unsafe_allow_html=True)
        st.write("")
        plot(ch.fig_ca_marge(df, freq))
        a, b = st.columns([3, 2])
        with a:
            plot(ch.fig_top_produits(df))
        with b:
            plot(ch.fig_categories(df))

    # ================= STOCK =================
    elif page == "Stock":
        c = st.columns(4)
        c[0].markdown(kpi_simple("Références", len(stock)), unsafe_allow_html=True)
        c[1].markdown(kpi_simple("Unités en stock", fmt(stock["quantite"].sum())), unsafe_allow_html=True)
        c[2].markdown(kpi_simple("Valeur du stock", fmt(stock["valeur_stock"].sum())), unsafe_allow_html=True)
        n = int(stock["alerte"].sum())
        c[3].markdown(kpi_simple("Sous le seuil", n, "⚠ à commander" if n else "OK", "down" if n else "up"), unsafe_allow_html=True)
        st.write("")
        a, b = st.columns(2)
        with a:
            plot(ch.fig_stock(stock))
        with b:
            plot(ch.fig_stock_valeur(stock))
        rot = sv.taux_rotation(90)
        rot = rot[rot["nom"].isin(stock["nom"])]
        plot(ch.fig_rotation(rot))
        st.subheader("Détail du stock")
        detail = stock.drop(columns=["id", "alerte"]).assign(statut=stock["alerte"].map({True: "🔴 Faible", False: "🟢 OK"}))
        st.dataframe(detail, width="stretch", hide_index=True)
        st.download_button("⬇ Exporter en CSV", detail.to_csv(index=False).encode("utf-8"), "stock.csv", "text/csv")

    # ================= VENTES =================
    elif page == "Ventes":
        prods = sorted(df["nom"].unique())
        choix = st.multiselect("Produits", prods, default=prods)
        d = df[df["nom"].isin(choix)]
        g = st.radio("Regroupement", ["Jour", "Semaine", "Mois"], horizontal=True, index=["D", "W", "MS"].index(freq))
        f = {"Jour": "D", "Semaine": "W", "Mois": "MS"}[g]
        plot(ch.fig_ca_marge(d, f))
        if not d.empty:
            ev = d.set_index("date_vente").groupby("nom")["quantite"].resample(f).sum().reset_index()
            import plotly.express as px
            fig = px.area(ev, x="date_vente", y="quantite", color="nom", color_discrete_sequence=ch.PALETTE)
            plot(ch._style(fig, "Unités vendues par produit"))
        st.subheader("Historique des ventes")
        hist = d.sort_values("date_vente", ascending=False)[["date_vente", "nom", "categorie", "quantite", "chiffre_affaires", "marge"]]
        st.dataframe(hist.assign(date_vente=hist["date_vente"].dt.date).round(2), width="stretch", hide_index=True)
        st.download_button("⬇ Exporter en CSV", hist.to_csv(index=False).encode("utf-8"), "ventes.csv", "text/csv")

    # ================= ANALYSES =================
    elif page == "Analyses":
        a, b = st.columns(2)
        with a:
            plot(ch.fig_pareto(df))
            st.caption("Produits bleu foncé = classe A (≈ 80 % du CA), turquoise = B, gris = C.")
        with b:
            plot(ch.fig_marge_volume(df))
        plot(ch.fig_heatmap(df))
        if not df.empty:
            meilleur = df.groupby(df["date_vente"].dt.dayofweek)["quantite"].sum().idxmax()
            st.info(f"📈 Jour le plus actif sur la période : **{['lundi','mardi','mercredi','jeudi','vendredi','samedi','dimanche'][meilleur]}**.")

    # ================= PRÉVISIONS =================
    elif page == "Prévisions":
        prods = sv.liste_produits()
        prods = prods[prods["categorie"].isin(sel_cats)]
        c1, c2 = st.columns([2, 1])
        nom = c1.selectbox("Produit", prods["nom"])
        horizon = c2.slider("Horizon (jours)", 7, 90, 30)
        pid = int(prods.loc[prods["nom"] == nom, "id"].iloc[0])
        hist, pred, bas, haut = pr.prevoir_ic(pid, horizon)
        if pred.empty:
            st.info("Pas assez d'historique (minimum 14 jours de ventes).")
        else:
            qte = int(stock.loc[stock["nom"] == nom, "quantite"].iloc[0])
            par_jour = pred.mean()
            jr = qte / par_jour if par_jour > 0 else None
            c = st.columns(4)
            c[0].markdown(kpi_simple(f"Demande prévue ({horizon} j)", fmt(pred.sum())), unsafe_allow_html=True)
            c[1].markdown(kpi_simple("Ventes / jour", f"{par_jour:.1f}"), unsafe_allow_html=True)
            c[2].markdown(kpi_simple("Stock actuel", qte), unsafe_allow_html=True)
            c[3].markdown(kpi_simple("Rupture dans", f"{jr:.0f} j" if jr else "—",
                                     "⚠ commander vite" if jr and jr < 10 else "", "down" if jr and jr < 10 else "neutral"),
                          unsafe_allow_html=True)
            st.write("")
            plot(ch.fig_prevision(hist, pred, bas, haut, nom))
            plot(ch.fig_cumul_prevu(pred, qte))
        st.subheader("Recommandations de réapprovisionnement")
        st.caption("À commander = demande prévue + seuil d'alerte − stock actuel.")
        reco = pr.recommandations(horizon)
        reco = reco[reco["produit"].isin(prods["nom"])]
        st.dataframe(reco, width="stretch", hide_index=True)
        st.download_button("⬇ Exporter les recommandations", reco.to_csv(index=False).encode("utf-8"), "recommandations.csv", "text/csv")

    # ================= SAISIE =================
    else:
        prods = sv.liste_produits()
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("🛒 Nouvelle vente")
            with st.form("vente"):
                n = st.selectbox("Produit", prods["nom"], key="v_p")
                q = st.number_input("Quantité", 1, 10000, 1, key="v_q")
                d = st.date_input("Date", key="v_d")
                if st.form_submit_button("Enregistrer", type="primary"):
                    try:
                        sv.enregistrer_vente(int(prods.loc[prods["nom"] == n, "id"].iloc[0]), int(q), d)
                        st.success("Vente enregistrée, stock mis à jour.")
                    except ValueError as e:
                        st.error(str(e))
        with col2:
            st.subheader("🚚 Approvisionnement")
            with st.form("appro"):
                n = st.selectbox("Produit", prods["nom"], key="a_p")
                q = st.number_input("Quantité reçue", 1, 100000, 10, key="a_q")
                d = st.date_input("Date", key="a_d")
                if st.form_submit_button("Enregistrer", type="primary"):
                    sv.enregistrer_appro(int(prods.loc[prods["nom"] == n, "id"].iloc[0]), int(q), d)
                    st.success("Stock mis à jour.")
        with col3:
            st.subheader("➕ Nouveau produit")
            with st.form("produit"):
                nom = st.text_input("Nom")
                cat = st.text_input("Catégorie")
                pa = st.number_input("Prix d'achat", 0.0, step=0.1)
                pv = st.number_input("Prix de vente", 0.0, step=0.1)
                seuil = st.number_input("Seuil d'alerte", 0, 100000, 10)
                q0 = st.number_input("Stock initial", 0, 100000, 0)
                if st.form_submit_button("Ajouter", type="primary") and nom:
                    try:
                        sv.ajouter_produit(nom, cat, pa, pv, int(seuil), 7, int(q0))
                        st.success("Produit ajouté.")
                    except Exception as e:
                        st.error(f"Impossible d'ajouter : {e}")
