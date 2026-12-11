
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import charts as ch
import predictions as pr
import services as sv

from db import init_db
from style import build_css, kpi, kpi_simple


# =========================================================
# CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="StockPilot",
    page_icon="📦",
    layout="wide"
)

init_db()


# =========================================================
# PARAMÈTRES UTILISATEUR
# =========================================================

DEFAULT_SETTINGS = {
    "theme": "Clair",
    "brightness": 100,
    "contrast": 100,
    "font_size": "Moyenne",
    "density": "Confortable",
    "accent": "#4F46E5",
    "notifications": True,
    "confirm_delete": True,
    "auto_refresh": False,
}

for key, value in DEFAULT_SETTINGS.items():
    st.session_state.setdefault(f"sp_{key}", value)


system_theme = st.get_option("theme.base") or "light"

effective_theme = st.session_state.sp_theme

if effective_theme == "Système":
    effective_theme = (
        "Sombre" if system_theme == "dark" else "Clair"
    )


# =========================================================
# APPLICATION DU DESIGN
# =========================================================

st.markdown(
    build_css(
        theme=effective_theme,
        brightness=st.session_state.sp_brightness,
        contrast=st.session_state.sp_contrast,
        font_size=st.session_state.sp_font_size,
        density=st.session_state.sp_density,
        accent=st.session_state.sp_accent,
    ),
    unsafe_allow_html=True
)


# =========================================================
# CACHE DES DONNÉES
# =========================================================

@st.cache_data(ttl=20, show_spinner=False)
def get_products():
    return sv.liste_produits()


@st.cache_data(ttl=20, show_spinner=False)
def get_sales():
    return sv.ventes_detail()


@st.cache_data(ttl=20, show_spinner=False)
def get_stock():
    return sv.etat_stock()


def clear_data_cache():
    get_products.clear()
    get_sales.clear()
    get_stock.clear()


# =========================================================
# INITIALISATION DES DONNÉES
# =========================================================

if get_products().empty:
    import seed_data

    seed_data.main()
    clear_data_cache()
    st.rerun()


# =========================================================
# FONCTIONS UTILITAIRES
# =========================================================

def plot(fig):
    st.markdown(
        '<div class="chart-card">',
        unsafe_allow_html=True
    )

    dark_mode = effective_theme == "Sombre"

    fg = "#E5EAF3" if dark_mode else "#334155"
    grid = "#26354B" if dark_mode else "#E8ECF4"

    fig.update_layout(
        font=dict(color=fg),
        title_font=dict(color=fg),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    fig.update_xaxes(
        tickfont=dict(color=fg),
        title_font=dict(color=fg),
        gridcolor=grid,
        linecolor=grid
    )

    fig.update_yaxes(
        tickfont=dict(color=fg),
        title_font=dict(color=fg),
        gridcolor=grid,
        linecolor=grid
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={
            "displayModeBar": False,
            "responsive": True
        }
    )

    st.markdown("</div>", unsafe_allow_html=True)


def fmt(x):
    return f"{x:,.0f}".replace(",", " ")


# =========================================================
# BARRE LATÉRALE ET NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown("## 📦 StockPilot")

    page = st.radio(
        "Navigation",
        [
            "Vue d'ensemble",
            "Stock",
            "Ventes",
            "Analyses",
            "Prévisions",
            "Saisie",
            "Paramètres"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    tout = get_sales()

    if page != "Paramètres":

        st.markdown("**Filtres**")

        fin_dispo = (
            tout["date_vente"].max().date()
            if not tout.empty
            else date.today()
        )

        preset = st.selectbox(
            "Période",
            [
                "30 derniers jours",
                "90 derniers jours",
                "6 derniers mois",
                "12 derniers mois",
                "Personnalisée"
            ],
            index=1
        )

        jours = {
            "30 derniers jours": 30,
            "90 derniers jours": 90,
            "6 derniers mois": 182,
            "12 derniers mois": 365
        }

        if preset == "Personnalisée":

            dates = st.date_input(
                "Du / au",
                (
                    fin_dispo - timedelta(days=60),
                    fin_dispo
                )
            )

            if len(dates) == 2:
                deb, fin = dates
            else:
                deb, fin = (
                    fin_dispo - timedelta(days=60),
                    fin_dispo
                )

        else:
            fin = fin_dispo
            deb = fin_dispo - timedelta(
                days=jours[preset] - 1
            )

        cats = sorted(
            get_products()["categorie"].dropna().unique()
        )

        sel_cats = st.multiselect(
            "Catégories",
            cats,
            default=cats
        )

        st.caption(
            f"Période : {deb:%d/%m/%Y} → {fin:%d/%m/%Y}"
        )

    else:

        fin_dispo = (
            tout["date_vente"].max().date()
            if not tout.empty
            else date.today()
        )

        fin = fin_dispo
        deb = fin_dispo - timedelta(days=89)

        cats = sorted(
            get_products()["categorie"].dropna().unique()
        )

        sel_cats = cats


# =========================================================
# PRÉPARATION DES DONNÉES
# =========================================================

df = tout[
    (tout["date_vente"] >= pd.Timestamp(deb))
    & (tout["date_vente"] < pd.Timestamp(fin) + pd.Timedelta(days=1))
    & (tout["categorie"].isin(sel_cats))
]

stock = get_stock()

stock = stock[
    stock["categorie"].isin(sel_cats)
]

nb_jours = (
    pd.Timestamp(fin) - pd.Timestamp(deb)
).days + 1

freq = (
    "D" if nb_jours <= 31
    else ("W" if nb_jours <= 200 else "MS")
)


# =========================================================
# EN-TÊTE
# =========================================================

st.markdown(
    f"""
    <div class="hero">
        <h1>{page}</h1>
        <p>
            Gestion de stock, suivi des ventes
            et prévisions de la demande
        </p>
    </div>
    """,
    unsafe_allow_html=True
)


# =========================================================
# VUE D'ENSEMBLE
# =========================================================

if page == "Vue d'ensemble":

    k = sv.kpis_periode(
        tout[tout["categorie"].isin(sel_cats)],
        deb,
        fin
    )

    nb_alertes = int(stock["alerte"].sum())

    c = st.columns(5)

    c[0].markdown(
        kpi(
            "Chiffre d'affaires",
            fmt(k["ca"]),
            k["ca_delta"]
        ),
        unsafe_allow_html=True
    )

    c[1].markdown(
        kpi(
            "Marge",
            fmt(k["marge"]),
            k["marge_delta"]
        ),
        unsafe_allow_html=True
    )

    c[2].markdown(
        kpi(
            "Unités vendues",
            fmt(k["unites"]),
            k["unites_delta"]
        ),
        unsafe_allow_html=True
    )

    c[3].markdown(
        kpi_simple(
            "Taux de marge",
            f"{k['taux_marge']:.1f} %"
        ),
        unsafe_allow_html=True
    )

    c[4].markdown(
        kpi_simple(
            "Alertes stock",
            nb_alertes,
            "à réapprovisionner" if nb_alertes else "tout va bien",
            "down" if nb_alertes else "up"
        ),
        unsafe_allow_html=True
    )

    st.write("")

    plot(ch.fig_ca_marge(df, freq))

    a, b = st.columns([3, 2])

    with a:
        plot(ch.fig_top_produits(df))

    with b:
        plot(ch.fig_categories(df))


# =========================================================
# STOCK
# =========================================================

elif page == "Stock":

    c = st.columns(4)

    c[0].markdown(
        kpi_simple("Références", len(stock)),
        unsafe_allow_html=True
    )

    c[1].markdown(
        kpi_simple(
            "Unités en stock",
            fmt(stock["quantite"].sum())
        ),
        unsafe_allow_html=True
    )

    c[2].markdown(
        kpi_simple(
            "Valeur du stock",
            fmt(stock["valeur_stock"].sum())
        ),
        unsafe_allow_html=True
    )

    n = int(stock["alerte"].sum())

    c[3].markdown(
        kpi_simple(
            "Sous le seuil",
            n,
            "⚠ à commander" if n else "OK",
            "down" if n else "up"
        ),
        unsafe_allow_html=True
    )

    st.write("")

    a, b = st.columns(2)

    with a:
        plot(ch.fig_stock(stock))

    with b:
        plot(ch.fig_stock_valeur(stock))

    rot = sv.taux_rotation(90)

    rot = rot[
        rot["nom"].isin(stock["nom"])
    ]

    plot(ch.fig_rotation(rot))

    st.subheader("Détail du stock")

    detail = stock.drop(
        columns=["id", "alerte"]
    ).assign(
        statut=stock["alerte"].map({
            True: "🔴 Faible",
            False: "🟢 OK"
        })
    )

    st.dataframe(
        detail,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "⬇ Exporter en CSV",
        detail.to_csv(index=False).encode("utf-8"),
        "stock.csv",
        "text/csv"
    )


# =========================================================
# VENTES
# =========================================================

elif page == "Ventes":

    prods = sorted(df["nom"].unique())

    choix = st.multiselect(
        "Produits",
        prods,
        default=prods
    )

    d = df[df["nom"].isin(choix)]

    g = st.radio(
        "Regroupement",
        ["Jour", "Semaine", "Mois"],
        horizontal=True,
        index=["D", "W", "MS"].index(freq)
    )

    f = {
        "Jour": "D",
        "Semaine": "W",
        "Mois": "MS"
    }[g]

    plot(ch.fig_ca_marge(d, f))

    if not d.empty:

        ev = (
            d.set_index("date_vente")
            .groupby("nom")["quantite"]
            .resample(f)
            .sum()
            .reset_index()
        )

        import plotly.express as px

        fig = px.area(
            ev,
            x="date_vente",
            y="quantite",
            color="nom",
            color_discrete_sequence=ch.PALETTE
        )

        plot(
            ch._style(
                fig,
                "Unités vendues par produit"
            )
        )

    st.subheader("Historique des ventes")

    hist = d.sort_values(
        "date_vente",
        ascending=False
    )[
        [
            "date_vente",
            "nom",
            "categorie",
            "quantite",
            "chiffre_affaires",
            "marge"
        ]
    ]

    st.dataframe(
        hist.assign(
            date_vente=hist["date_vente"].dt.date
        ).round(2),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "⬇ Exporter en CSV",
        hist.to_csv(index=False).encode("utf-8"),
        "ventes.csv",
        "text/csv"
    )


# =========================================================
# ANALYSES
# =========================================================

elif page == "Analyses":

    a, b = st.columns(2)

    with a:

        plot(ch.fig_pareto(df))

        st.caption(
            "Produits bleu foncé = classe A (≈ 80 % du CA), "
            "turquoise = B, gris = C."
        )

    with b:
        plot(ch.fig_marge_volume(df))

    plot(ch.fig_heatmap(df))

    if not df.empty:

        meilleur = (
            df.groupby(
                df["date_vente"].dt.dayofweek
            )["quantite"]
            .sum()
            .idxmax()
        )

        st.info(
            f"📈 Jour le plus actif sur la période : "
            f"**{['lundi','mardi','mercredi','jeudi','vendredi','samedi','dimanche'][meilleur]}**."
        )


# =========================================================
# PRÉVISIONS
# =========================================================

elif page == "Prévisions":

    prods = get_products()

    prods = prods[
        prods["categorie"].isin(sel_cats)
    ]

    if prods.empty:

        st.warning(
            "Aucun produit disponible pour cette catégorie."
        )

    else:

        c1, c2 = st.columns([2, 1])

        nom = c1.selectbox(
            "Produit",
            prods["nom"]
        )

        horizon = c2.slider(
            "Horizon (jours)",
            7,
            90,
            30
        )

        pid = int(
            prods.loc[
                prods["nom"] == nom,
                "id"
            ].iloc[0]
        )

        hist, pred, bas, haut = pr.prevoir_ic(
            pid,
            horizon
        )

        if pred.empty:

            st.info(
                "Pas assez d'historique "
                "(minimum 14 jours de ventes)."
            )

        else:

            qte = int(
                stock.loc[
                    stock["nom"] == nom,
                    "quantite"
                ].iloc[0]
            )

            par_jour = pred.mean()

            jr = (
                qte / par_jour
                if par_jour > 0
                else None
            )

            c = st.columns(4)

            c[0].markdown(
                kpi_simple(
                    f"Demande prévue ({horizon} j)",
                    fmt(pred.sum())
                ),
                unsafe_allow_html=True
            )

            c[1].markdown(
                kpi_simple(
                    "Ventes / jour",
                    f"{par_jour:.1f}"
                ),
                unsafe_allow_html=True
            )

            c[2].markdown(
                kpi_simple(
                    "Stock actuel",
                    qte
                ),
                unsafe_allow_html=True
            )

            c[3].markdown(
                kpi_simple(
                    "Rupture dans",
                    f"{jr:.0f} j" if jr else "—",
                    "⚠ commander vite"
                    if jr and jr < 10 else "",
                    "down"
                    if jr and jr < 10 else "neutral"
                ),
                unsafe_allow_html=True
            )

            st.write("")

            plot(
                ch.fig_prevision(
                    hist,
                    pred,
                    bas,
                    haut,
                    nom
                )
            )

            plot(
                ch.fig_cumul_prevu(
                    pred,
                    qte
                )
            )

        st.subheader(
            "Recommandations de réapprovisionnement"
        )

        st.caption(
            "À commander = demande prévue "
            "+ seuil d'alerte − stock actuel."
        )

        reco = pr.recommandations(horizon)

        reco = reco[
            reco["produit"].isin(prods["nom"])
        ]

        st.dataframe(
            reco,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "⬇ Exporter les recommandations",
            reco.to_csv(index=False).encode("utf-8"),
            "recommandations.csv",
            "text/csv"
        )


# =========================================================
# PARAMÈTRES
# =========================================================

elif page == "Paramètres":

    st.subheader(
        "Personnalisez votre espace de travail"
    )

    st.caption(
        "Ces préférences s'appliquent immédiatement "
        "à votre session StockPilot."
    )

    tab_appearance, tab_preferences, tab_performance = st.tabs(
        [
            "🎨 Apparence",
            "⚙️ Préférences",
            "🚀 Performance"
        ]
    )

    # -----------------------------------------------------
    # APPARENCE
    # -----------------------------------------------------

    with tab_appearance:

        left, right = st.columns(2)

        with left:

            st.markdown("#### Thème")

            st.radio(
                "Mode d'affichage",
                ["Clair", "Sombre", "Système"],
                horizontal=True,
                key="sp_theme"
            )

            st.markdown("#### Couleur principale")

            couleurs = {
                "Indigo": "#4F46E5",
                "Bleu": "#2563EB",
                "Turquoise": "#0891B2",
                "Violet": "#7C3AED",
                "Vert": "#059669"
            }

            choix_couleur = st.selectbox(
                "Palette",
                list(couleurs),
                index=(
                    list(couleurs.values()).index(
                        st.session_state.sp_accent
                    )
                    if st.session_state.sp_accent
                    in couleurs.values()
                    else 0
                )
            )

            st.session_state.sp_accent = (
                couleurs[choix_couleur]
            )

            st.selectbox(
                "Taille du texte",
                ["Petite", "Moyenne", "Grande"],
                key="sp_font_size"
            )

            st.selectbox(
                "Densité de l'interface",
                ["Compacte", "Confortable"],
                key="sp_density"
            )

        with right:

            st.markdown("#### Réglages visuels")

            st.slider(
                "Luminosité de l'interface",
                70,
                120,
                key="sp_brightness",
                step=5,
                format="%d %%"
            )

            st.slider(
                "Contraste",
                80,
                130,
                key="sp_contrast",
                step=5,
                format="%d %%"
            )

            st.info(
                "La luminosité et le contraste modifient "
                "uniquement l'affichage de StockPilot, "
                "pas la luminosité physique de votre écran."
            )

        if st.button(
            "Appliquer les changements",
            type="primary",
            key="apply_appearance"
        ):
            st.rerun()

    # -----------------------------------------------------
    # PRÉFÉRENCES
    # -----------------------------------------------------

    with tab_preferences:

        st.markdown(
            "#### Comportement de l'application"
        )

        st.toggle(
            "Afficher les notifications de confirmation",
            key="sp_notifications"
        )

        st.toggle(
            "Demander confirmation avant les suppressions",
            key="sp_confirm_delete"
        )

        st.selectbox(
            "Langue de l'interface",
            ["Français"],
            disabled=True,
            help="D'autres langues pourront être ajoutées."
        )

        st.selectbox(
            "Devise",
            ["MAD — Dirham marocain"],
            disabled=True,
            help="La devise sera appliquée aux montants "
                 "après harmonisation des affichages."
        )

        st.selectbox(
            "Format des dates",
            ["JJ/MM/AAAA"],
            disabled=True
        )

        st.caption(
            "La langue, la devise et le format des dates "
            "sont actuellement définis en français."
        )

    # -----------------------------------------------------
    # PERFORMANCE
    # -----------------------------------------------------

    with tab_performance:

        st.markdown(
            "#### Fluidité et actualisation"
        )

        st.toggle(
            "Actualisation automatique (expérimental)",
            key="sp_auto_refresh",
            help="Option préparée pour une prochaine version "
                 "avec actualisation planifiée."
        )

        st.metric(
            "Mise en cache des lectures",
            "20 secondes",
            help="Les lectures répétées de la base "
                 "sont mises en cache brièvement."
        )

        st.metric(
            "Affichage des graphiques",
            "Mode optimisé",
            help="Les barres d'outils secondaires Plotly "
                 "sont masquées."
        )

        if st.button(
            "Vider le cache et recharger les données",
            key="clear_cache"
        ):

            clear_data_cache()

            st.success(
                "Cache vidé. Les données seront "
                "relues depuis la base SQLite."
            )

            st.rerun()

    st.divider()

    if st.button(
        "Réinitialiser les paramètres",
        key="reset_settings"
    ):

        for key, value in DEFAULT_SETTINGS.items():
            st.session_state[f"sp_{key}"] = value

        st.rerun()


# =========================================================
# SAISIE
# =========================================================

elif page == "Saisie":

    prods = get_products()

    if prods.empty:

        st.warning(
            "Aucun produit disponible. "
            "Ajoutez d'abord un produit."
        )

    else:

        col1, col2, col3 = st.columns(3)

        # -------------------------------------------------
        # NOUVELLE VENTE
        # -------------------------------------------------

        with col1:

            st.subheader("🛒 Nouvelle vente")

            with st.form("vente"):

                n = st.selectbox(
                    "Produit",
                    prods["nom"],
                    key="v_p"
                )

                q = st.number_input(
                    "Quantité",
                    1,
                    10000,
                    1,
                    key="v_q"
                )

                d = st.date_input(
                    "Date",
                    key="v_d"
                )

                if st.form_submit_button(
                    "Enregistrer",
                    type="primary"
                ):

                    try:

                        produit_id = int(
                            prods.loc[
                                prods["nom"] == n,
                                "id"
                            ].iloc[0]
                        )

                        sv.enregistrer_vente(
                            produit_id,
                            int(q),
                            d
                        )

                        clear_data_cache()

                        if st.session_state.sp_notifications:
                            st.success(
                                "Vente enregistrée, "
                                "stock mis à jour."
                            )

                        st.rerun()

                    except ValueError as e:

                        st.error(str(e))

        # -------------------------------------------------
        # APPROVISIONNEMENT
        # -------------------------------------------------

        with col2:

            st.subheader("🚚 Approvisionnement")

            with st.form("appro"):

                n = st.selectbox(
                    "Produit",
                    prods["nom"],
                    key="a_p"
                )

                q = st.number_input(
                    "Quantité reçue",
                    1,
                    100000,
                    10,
                    key="a_q"
                )

                d = st.date_input(
                    "Date",
                    key="a_d"
                )

                if st.form_submit_button(
                    "Enregistrer",
                    type="primary"
                ):

                    produit_id = int(
                        prods.loc[
                            prods["nom"] == n,
                            "id"
                        ].iloc[0]
                    )

                    sv.enregistrer_appro(
                        produit_id,
                        int(q),
                        d
                    )

                    clear_data_cache()

                    if st.session_state.sp_notifications:
                        st.success("Stock mis à jour.")

                    st.rerun()

        # -------------------------------------------------
        # NOUVEAU PRODUIT
        # -------------------------------------------------

        with col3:

            st.subheader("➕ Nouveau produit")

            with st.form("produit"):

                nom = st.text_input("Nom")

                cat = st.text_input("Catégorie")

                pa = st.number_input(
                    "Prix d'achat",
                    0.0,
                    step=0.1
                )

                pv = st.number_input(
                    "Prix de vente",
                    0.0,
                    step=0.1
                )

                seuil = st.number_input(
                    "Seuil d'alerte",
                    0,
                    100000,
                    10
                )

                q0 = st.number_input(
                    "Stock initial",
                    0,
                    100000,
                    0
                )

                if st.form_submit_button(
                    "Ajouter",
                    type="primary"
                ) and nom:

                    try:

                        sv.ajouter_produit(
                            nom,
                            cat,
                            pa,
                            pv,
                            int(seuil),
                            7,
                            int(q0)
                        )

                        clear_data_cache()

                        if st.session_state.sp_notifications:
                            st.success("Produit ajouté.")

                        st.rerun()

                    except Exception as e:

                        st.error(
                            f"Impossible d'ajouter : {e}"
                        )
