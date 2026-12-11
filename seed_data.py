
"""Génère des données de démonstration (1 an d'historique)."""

import random
from datetime import date, timedelta

import numpy as np

from db import DB_PATH, init_db, get_conn
from services import ajouter_produit


PRODUITS = [
    ("Café 250g", "Épicerie", 3.5, 6.0, 8, 0.3),
    ("Thé vert 100g", "Épicerie", 2.0, 4.5, 5, 0.1),
    ("Sucre 1kg", "Épicerie", 0.8, 1.5, 12, 0.0),
    ("Huile d'olive 1L", "Épicerie", 5.0, 9.0, 4, 0.5),
    ("Savon", "Hygiène", 0.6, 1.8, 10, -0.2),
    ("Shampoing", "Hygiène", 2.5, 5.5, 3, 0.2),
    ("Cahier A4", "Papeterie", 0.9, 2.2, 6, 0.0),
    ("Stylo bleu", "Papeterie", 0.2, 0.7, 15, -0.3),
]


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()

    init_db()

    random.seed(1)
    np.random.seed(1)

    debut = date.today() - timedelta(days=365)

    ids = [
        ajouter_produit(
            nom, cat, pa, pv,
            seuil=int(moy * 3),
            delai=7,
            quantite=0
        )
        for nom, cat, pa, pv, moy, tend in PRODUITS
    ]

    with get_conn() as conn:
        for pid, (nom, cat, pa, pv, moy, tend) in zip(ids, PRODUITS):
            stock = int(moy * 40)

            conn.execute(
                "UPDATE stock SET quantite=? WHERE produit_id=?",
                (stock, pid)
            )

            conn.execute(
                "INSERT INTO approvisionnements "
                "(produit_id, quantite, date_appro) VALUES (?,?,?)",
                (pid, stock, str(debut))
            )

            for i in range(366):
                d = debut + timedelta(days=i)

                saison = 1 + 0.3 * (d.weekday() >= 5)
                niveau = moy * saison * (1 + tend * i / 365)

                q = int(max(0, np.random.poisson(max(niveau, 0.1))))

                if q and stock >= q:
                    conn.execute(
                        "INSERT INTO ventes "
                        "(produit_id, quantite, date_vente) VALUES (?,?,?)",
                        (pid, q, str(d))
                    )
                    stock -= q

                if stock < moy * 8 and d < date.today() - timedelta(days=5):
                    r = int(moy * 30)

                    conn.execute(
                        "INSERT INTO approvisionnements "
                        "(produit_id, quantite, date_appro) VALUES (?,?,?)",
                        (pid, r, str(d))
                    )
                    stock += r

            conn.execute(
                "UPDATE stock SET quantite=? WHERE produit_id=?",
                (stock, pid)
            )

    print("Base de démonstration créée :", DB_PATH)


if __name__ == "__main__":
    main()
