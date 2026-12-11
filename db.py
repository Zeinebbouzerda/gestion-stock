import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "stock.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS produits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    categorie TEXT,
    prix_achat REAL NOT NULL,
    prix_vente REAL NOT NULL,
    seuil_alerte INTEGER DEFAULT 10,
    delai_livraison INTEGER DEFAULT 7
);
CREATE TABLE IF NOT EXISTS stock (
    produit_id INTEGER PRIMARY KEY REFERENCES produits(id),
    quantite INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ventes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL REFERENCES produits(id),
    quantite INTEGER NOT NULL CHECK (quantite > 0),
    date_vente DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS approvisionnements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produit_id INTEGER NOT NULL REFERENCES produits(id),
    quantite INTEGER NOT NULL CHECK (quantite > 0),
    date_appro DATE NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ventes_date ON ventes(date_vente);
CREATE INDEX IF NOT EXISTS idx_ventes_produit ON ventes(produit_id);
"""



@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)
