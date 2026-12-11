# Gestion de stock, ventes et prévisions

## Installation
```bash
pip install -r requirements.txt
python seed_data.py        # données de démonstration (optionnel)
streamlit run app.py
```

## Fichiers
- `db.py` : connexion SQLite et schéma
- `services.py` : stock, ventes, KPI, rotation
- `predictions.py` : prévisions (tendance + saisonnalité hebdomadaire) et recommandations de commande
- `seed_data.py` : 1 an de données fictives
- `app.py` : interface Streamlit (6 pages)
- `charts.py` : graphiques Plotly
- `style.py` : design (CSS, cartes KPI)

Pour passer à MySQL/PostgreSQL, il suffit de remplacer `db.py` (par ex. avec SQLAlchemy).
