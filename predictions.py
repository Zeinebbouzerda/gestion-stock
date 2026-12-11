import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from services import ventes_detail, etat_stock, liste_produits


def serie_journaliere(produit_id):
    df = ventes_detail()
    df = df[df["produit_id"] == produit_id]
    if df.empty:
        return pd.Series(dtype=float)
    s = df.groupby("date_vente")["quantite"].sum()
    idx = pd.date_range(s.index.min(), pd.Timestamp.today().normalize(), freq="D")
    return s.reindex(idx, fill_value=0).astype(float)


def _features(dates, t0):
    t = np.array([(d - t0).days for d in dates]).reshape(-1, 1)
    dow = pd.get_dummies(pd.Series(dates.dayofweek), dtype=float).reindex(columns=range(7), fill_value=0.0).values
    return np.hstack([t, dow])


def prevoir(produit_id, horizon=30):
    """Tendance linéaire + saisonnalité hebdomadaire. Retourne (historique, prévision)."""
    s = serie_journaliere(produit_id)
    if len(s) < 14:
        return s, pd.Series(dtype=float)
    t0 = s.index[0]
    model = LinearRegression().fit(_features(s.index, t0), s.values)
    futur = pd.date_range(s.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D")
    pred = np.clip(model.predict(_features(futur, t0)), 0, None)
    return s, pd.Series(pred, index=futur)


def recommandations(horizon=30):
    """Pour chaque produit : demande prévue, jours avant rupture, quantité à commander."""
    st = etat_stock().merge(liste_produits()[["id", "delai_livraison"]], on="id")
    lignes = []
    for _, p in st.iterrows():
        _, pred = prevoir(int(p["id"]), horizon)
        if pred.empty:
            lignes.append({"produit": p["nom"], "stock": p["quantite"], "demande_prevue": None,
                           "ventes_jour": None, "jours_avant_rupture": None, "a_commander": None})
            continue
        par_jour = pred.mean()
        jours = p["quantite"] / par_jour if par_jour > 0 else np.inf
        # stock de sécurité = demande pendant le délai de livraison + seuil d'alerte
        cible = pred.sum() + p["seuil_alerte"]
        lignes.append({
            "produit": p["nom"], "stock": int(p["quantite"]),
            "demande_prevue": round(pred.sum()), "ventes_jour": round(par_jour, 1),
            "jours_avant_rupture": round(jours, 1) if np.isfinite(jours) else None,
            "a_commander": max(0, int(np.ceil(cible - p["quantite"]))),
        })
    out = pd.DataFrame(lignes)
    return out.sort_values("jours_avant_rupture", na_position="last")


def prevoir_ic(produit_id, horizon=30, niveau=1.28):
    """Comme prevoir(), avec une bande d'incertitude (≈ 80 %). Retourne hist, pred, bas, haut."""
    s = serie_journaliere(produit_id)
    if len(s) < 14:
        vide = pd.Series(dtype=float)
        return s, vide, vide, vide
    t0 = s.index[0]
    X = _features(s.index, t0)
    model = LinearRegression().fit(X, s.values)
    sigma = float(np.std(s.values - model.predict(X)))
    futur = pd.date_range(s.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D")
    pred = np.clip(model.predict(_features(futur, t0)), 0, None)
    bas = np.clip(pred - niveau * sigma, 0, None)
    haut = pred + niveau * sigma
    return s, pd.Series(pred, index=futur), pd.Series(bas, index=futur), pd.Series(haut, index=futur)
