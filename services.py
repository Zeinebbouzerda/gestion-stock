from datetime import date
import pandas as pd
from db import get_conn


# ---------- Écritures ----------
def ajouter_produit(nom, categorie, prix_achat, prix_vente, seuil=10, delai=7, quantite=0):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO produits (nom, categorie, prix_achat, prix_vente, seuil_alerte, delai_livraison) "
            "VALUES (?,?,?,?,?,?)", (nom, categorie, prix_achat, prix_vente, seuil, delai))
        conn.execute("INSERT INTO stock (produit_id, quantite) VALUES (?,?)", (cur.lastrowid, quantite))
        return cur.lastrowid


def enregistrer_vente(produit_id, quantite, date_vente=None):
    date_vente = str(date_vente or date.today())
    with get_conn() as conn:
        dispo = conn.execute("SELECT quantite FROM stock WHERE produit_id=?", (produit_id,)).fetchone()
        if dispo is None or dispo[0] < quantite:
            raise ValueError(f"Stock insuffisant (disponible : {dispo[0] if dispo else 0})")
        conn.execute("INSERT INTO ventes (produit_id, quantite, date_vente) VALUES (?,?,?)",
                     (produit_id, quantite, date_vente))
        conn.execute("UPDATE stock SET quantite = quantite - ? WHERE produit_id=?", (quantite, produit_id))


def enregistrer_appro(produit_id, quantite, date_appro=None):
    date_appro = str(date_appro or date.today())
    with get_conn() as conn:
        conn.execute("INSERT INTO approvisionnements (produit_id, quantite, date_appro) VALUES (?,?,?)",
                     (produit_id, quantite, date_appro))
        conn.execute("UPDATE stock SET quantite = quantite + ? WHERE produit_id=?", (quantite, produit_id))


# ---------- Lectures ----------
def _df(sql, params=()):
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def liste_produits():
    return _df("SELECT * FROM produits ORDER BY nom")


def etat_stock():
    df = _df("""SELECT p.id, p.nom, p.categorie, s.quantite, p.seuil_alerte,
                       p.prix_achat, p.prix_vente
                FROM produits p JOIN stock s ON s.produit_id = p.id ORDER BY p.nom""")
    df["valeur_stock"] = df["quantite"] * df["prix_achat"]
    df["alerte"] = df["quantite"] <= df["seuil_alerte"]
    return df


def ventes_detail():
    df = _df("""SELECT v.id, v.date_vente, v.quantite, p.id AS produit_id, p.nom, p.categorie,
                       p.prix_vente, p.prix_achat,
                       v.quantite * p.prix_vente AS chiffre_affaires,
                       v.quantite * (p.prix_vente - p.prix_achat) AS marge
                FROM ventes v JOIN produits p ON p.id = v.produit_id""")
    df["date_vente"] = pd.to_datetime(df["date_vente"])
    return df


def ventes_par_periode(freq="D", produit_id=None):
    df = ventes_detail()
    if produit_id is not None:
        df = df[df["produit_id"] == produit_id]
    if df.empty:
        return pd.DataFrame(columns=["quantite", "chiffre_affaires", "marge"])
    return df.set_index("date_vente")[["quantite", "chiffre_affaires", "marge"]].resample(freq).sum()


def top_produits(n=10):
    df = ventes_detail()
    if df.empty:
        return df
    return (df.groupby("nom")[["quantite", "chiffre_affaires", "marge"]].sum()
              .sort_values("quantite", ascending=False).head(n))


def taux_rotation(jours=90):
    """Rotation = quantités vendues sur la période / stock actuel (approximation du stock moyen)."""
    df = ventes_detail()
    limite = pd.Timestamp.today().normalize() - pd.Timedelta(days=jours)
    ventes = df[df["date_vente"] >= limite].groupby("produit_id")["quantite"].sum()
    st = etat_stock().set_index("id")
    st["vendu_periode"] = ventes.reindex(st.index).fillna(0)
    st["rotation"] = st["vendu_periode"] / st["quantite"].replace(0, pd.NA)
    return st[["nom", "quantite", "vendu_periode", "rotation"]]


def kpis(jours=30):
    df = ventes_detail()
    limite = pd.Timestamp.today().normalize() - pd.Timedelta(days=jours)
    recent = df[df["date_vente"] >= limite]
    prec = df[(df["date_vente"] < limite) & (df["date_vente"] >= limite - pd.Timedelta(days=jours))]
    st = etat_stock()
    ca, ca_prec = recent["chiffre_affaires"].sum(), prec["chiffre_affaires"].sum()
    return {
        "ca": ca,
        "marge": recent["marge"].sum(),
        "unites": int(recent["quantite"].sum()),
        "croissance": (ca - ca_prec) / ca_prec * 100 if ca_prec else None,
        "valeur_stock": st["valeur_stock"].sum(),
        "nb_alertes": int(st["alerte"].sum()),
    }


def kpis_periode(df_all, debut, fin):
    """KPI sur [debut, fin] et comparaison avec la période précédente de même durée."""
    debut, fin = pd.Timestamp(debut), pd.Timestamp(fin)
    duree = (fin - debut) + pd.Timedelta(days=1)
    cur = df_all[(df_all["date_vente"] >= debut) & (df_all["date_vente"] <= fin)]
    prec = df_all[(df_all["date_vente"] >= debut - duree) & (df_all["date_vente"] < debut)]

    def delta(a, b):
        return (a - b) / b * 100 if b else None

    return {
        "ca": cur["chiffre_affaires"].sum(), "ca_delta": delta(cur["chiffre_affaires"].sum(), prec["chiffre_affaires"].sum()),
        "marge": cur["marge"].sum(), "marge_delta": delta(cur["marge"].sum(), prec["marge"].sum()),
        "unites": int(cur["quantite"].sum()), "unites_delta": delta(cur["quantite"].sum(), prec["quantite"].sum()),
        "taux_marge": (cur["marge"].sum() / cur["chiffre_affaires"].sum() * 100) if cur["chiffre_affaires"].sum() else 0,
    }
