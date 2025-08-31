# Gestion RH — Application Web (Flask)

Une application **Flask + SQLAlchemy (SQLite)** offrant un mini‑SIRH : gestion des **agents**, **congés**, **événements RH** et un **tableau de bord** avec graphiques (générés côté serveur via **Matplotlib**). Interface sombre, barre latérale verticale, recherche instantanée, filtres, tri et pagination côté serveur.

> ✅ Cette application est autonome (SQLite) et prête à l’emploi pour un usage local ou un petit déploiement Docker.

---

## 🚀 Fonctionnalités principales

- **Tableau de bord** : totaux agents, âge/ancienneté moyens, salaires, répartition par service/contrat/statut, utilisation des congés par type (graphiques PNG).
- **Agents** : création/édition/suppression, fiche détaillée, recherche live, filtres (service, statut), pagination & tri.
- **Congés** : CRUD, recherche par agent/matricule, filtres (type, état), pagination & tri, calcul automatique des jours.
- **Évolution RH (événements)** : suivi des événements (promotion, formation, sanction, etc.).
- **Design** : thème sombre, navigation latérale, composants réutilisables (partials).

---

## 🧱 Architecture & techno

- **Backend** : Python **Flask**, **Flask‑SQLAlchemy**
- **Base** : **SQLite** (`hr.db` dans le dossier de l’app)
- **Templates** : **Jinja2**
- **UI** : HTML/CSS vanilla (thème sombre) + JS pour recherche/pagination
- **Graphiques** : **Matplotlib** → PNG servis depuis `static/img/`

Arborescence du dossier applicatif :

```
hr_web_app/
├── static/
│   ├── css/
│   │   └── styles.css
│   └── img/
│       ├── contract_chart.png
│       ├── gender_chart.png
│       ├── leave_type_chart.png
│       └── service_chart.png
├── templates/
│   ├── partials/
│   │   ├── agents_table.html
│   │   ├── conges_table.html
│   │   └── evolution_table.html
│   ├── agent_detail.html
│   ├── agents.html
│   ├── base.html
│   ├── conges.html
│   ├── dashboard.html
│   ├── edit_agent.html
│   ├── edit_conge.html
│   ├── edit_event.html
│   └── evolution.html
└── app.py

```

---

## 📦 Prérequis

- Python **3.9+** (recommandé 3.10/3.11)
- `pip` et (optionnel) `virtualenv`
- (Optionnel) **Docker** 24+

---

## 🔧 Installation & lancement (local)

```bash
# 1) Cloner votre dépôt
git clone <votre-url-github>.git
cd <votre-dossier>/hr_web_app

# 2) Créer et activer un environnement virtuel
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
# source .venv/bin/activate

# 3) Installer les dépendances
pip install -r requirements.txt

# 4) Lancer l'app (dev)
cd hr_web_app
python app.py
# L'application démarre sur http://127.0.0.1:5000/
```

> 💡 Au premier lancement, la base **SQLite** `hr.db` est créée automatiquement (via `db.create_all()` dans `app.py`).

---

## ⚙️ Configuration

Le fichier `hr_web_app/app.py` configure par défaut :
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hr.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
```

Pour utiliser **PostgreSQL** ou **MySQL**, remplacez l’URI ci‑dessus, par ex. :
```python
# PostgreSQL (exemple)
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql+psycopg2://user:password@host:5432/hrdb'
```

> ℹ️ Le projet n’utilise **pas** encore de système de migrations. En cas d’évolution du schéma, supprimez `hr.db` (ou migrez manuellement).

---

## 🗃️ Modèles de données (extrait)

### `Agent`
- Identité : `matricule` (unique), `nom`, `prenom`, `date_naissance`, `sexe`, `nationalite`
- Contacts : `adresse`, `telephone`, `email`
- Poste : `service`, `poste_actuel`, `fonction`, `statut` (CDI, CDD, Stagiaire…)
- Contrat : `type_contrat`, `date_embauche`, `date_fin_contrat`
- Rémunération : `salaire_base`, `primes`, `indemnites`
- RH : `situation_matrimoniale`, `nombre_enfants`, `solde_conges`

### `Conge`
- Liaison : `agent_id`
- Métier : `type_conge` (Annuel, Maladie, Sans solde…)
- Période : `date_debut` → `date_fin`
- Suivi : `etat` (Demandé, Approuvé, Refusé)

### `EvenementRH`
- Liaison : `agent_id`
- Événement : `type_evenement` (Promotion, Formation, Sanction…)
- Date + `description`

---

## 🌐 Routes principales

- `GET /` — **Tableau de bord**
- `GET|POST /agents` — liste + création d’un agent
- `GET /agent/<id>` — fiche détaillée
- `GET|POST /edit_agent/<id>` — édition
- `POST /delete_agent/<id>` — suppression
- `GET|POST /conges` — liste + création d’un congé
- `GET|POST /edit_conge/<id>` — édition
- `POST /delete_conge/<id>` — suppression
- `GET|POST /evolution` — liste + création d’un événement RH
- `GET|POST /edit_event/<id>` — édition
- `POST /delete_event/<id>` — suppression
- Partials pour recherche/pagination côté serveur :  
  `GET /agents/partial`, `GET /conges/partial`, `GET /evolution/partial`

---

## 🧪 Données d’exemple (optionnel)

Vous pouvez insérer rapidement quelques agents via un petit script :

```python
# seed.py — à placer à la racine de hr_web_app (à côté de app.py)
from hr_web_app.app import app, db, Agent
from datetime import date

with app.app_context():
    db.create_all()
    if not Agent.query.first():
        a = Agent(
            matricule="AG001", nom="DIA", prenom="Awa",
            date_naissance=date(1992, 5, 20), sexe="F",
            date_embauche=date(2020, 3, 1), service="RH",
            poste_actuel="Assistante RH", statut="CDI",
            salaire_base=450000
        )
        db.session.add(a)
        db.session.commit()
        print("✓ Données d'exemple créées")
```

Exécuter :
```bash
cd hr_web_app
python seed.py
```

---

## 🐳 Exécution via Docker (optionnel)

**Dockerfile minimal** (à créer à la racine du dépôt) :

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY hr_web_app ./hr_web_app
EXPOSE 5000
CMD ["python", "hr_web_app/app.py"]
```

**Build & run** :
```bash
docker build -t gestion-rh .
docker run --name gestion-rh -p 5000:5000 -v $(pwd)/hr_web_app/hr.db:/app/hr_web_app/hr.db gestion-rh
# http://localhost:5000
```

---

## 🧹 Scripts utiles

```bash
# Réinstaller les dépendances
pip install -r requirements.txt

# Reset de la base locale (⚠️ supprime les données)
cd hr_web_app && rm -f hr.db && python app.py

# Lint rapide (si vous utilisez flake8)
pip install flake8 && flake8 hr_web_app/app.py
```

---

## 🛠️ Dépannage (FAQ)

- **Windows / PowerShell : “l’exécution de scripts est désactivée…”**  
  Ouvrez PowerShell **en administrateur** puis :  
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`  
  (fermez/réouvrez le terminal ensuite).

- **Port déjà utilisé (5000)**  
  Lancez sur un autre port : `python -m flask run -p 5050` (ou stoppez le processus qui occupe 5000).

- **Graphiques vides**  
  Assurez‑vous d’avoir des données (agents, congés…) ; les PNG sont régénérés côté serveur lors du rendu du tableau de bord.

---

## 🤝 Contributions

1. Fork du dépôt
2. Créez une branche : `git checkout -b feature/ma-fonctionnalite`
3. Commit : `git commit -m "feat: ajoute X"`
4. Push : `git push origin feature/ma-fonctionnalite`
5. Ouvrez une Pull Request

---

## 📜 Licence

À renseigner (MIT, Apache‑2.0, propriétaire…).

---

## 📷 Captures d’écran (suggestion)

Ajoutez dans votre README des captures de `Tableau de bord`, `Agents`, `Congés`, `Évolution` (par ex. depuis `static/img/*.png`).

---

## 📌 À faire / Roadmap (suggestion)

- Authentification (rôles : Admin, RH, Manager)
- Migrations (Flask‑Migrate/Alembic)
- Export CSV/PDF
- Notifications email
- Import Excel (agents/congés)
- Passage à Postgres + déploiement (Railway/Render/Docker)
