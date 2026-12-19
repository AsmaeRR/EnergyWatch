# Energy Watch

Plateforme de suivi de la consommation d'énergie des bâtiments : collecte des mesures de compteurs,
tableau de bord, détection d'anomalies, prévisions, recommandations et rapports PDF / CSV.

- **Interface** : Streamlit (Python)
- **Serveur (API)** : FastAPI
- **Base de données NoSQL** : Apache Cassandra
- **Rôles** : administrateur, analyste, responsable de bâtiment

```
Navigateur  ──►  Streamlit :8501  ──►  API FastAPI :8000  ──►  Cassandra :9042
```

---

## 1. Prérequis

| Élément | Version | Vérification |
|---|---|---|
| Ubuntu (ou Debian) | 22.04 ou plus | `lsb_release -a` |
| Python | **3.12 ou plus** | `python3 --version` |
| Apache Cassandra | 4.x ou 5.x, démarré | `nodetool status` (ligne `UN`) |
| Mémoire de la machine | 4 Go recommandés (Cassandra est gourmande) | `free -h` |

Paquets système (une seule fois) :

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip unzip
```

## 2. Structure du projet

```
energy_platform/
├── README.md              Ce fichier
├── GUIDE_DU_CODE.md       Rôle de chaque fichier
├── requirements.txt       Dépendances Python
├── schema.cql             Définition de la base (keyspace « energy » et tables)
├── api.py                 Serveur FastAPI (routes, sécurité, planificateur)
├── auth.py, db.py         Authentification et connexion à Cassandra
├── analysis.py            Calculs, détection d'anomalies, prévisions
├── detection_compare.py   Comparaison des méthodes de détection
├── reco_engine.py         Recommandations (règles locales ou Claude)
├── monthly_report.py      Rapports mensuels PDF
├── notifications.py       Notifications
├── simulator.py           Données de démonstration
├── reset_db.py            Création / réinitialisation de la base
├── check_db.py            Vérification de la base
├── reset_admin.py         Réinitialiser un mot de passe
└── dashboard/             Interface Streamlit
    ├── app.py             Point d'entrée (menu, barre du haut)
    ├── ui.py              Apparence (CSS, composants)
    ├── common.py          Appels à l'API
    └── views/             Une page par fichier
```

## 3. Installation (une seule fois)

### 3.1 Copier le projet

Placez `energy_watch_v*.zip` dans la machine virtuelle, puis :

```bash
cd ~/Downloads
unzip -o energy_watch_v5.zip -d ~/
```

### 3.2 Environnement Python

```bash
python3 -m venv ~/energy_venv
source ~/energy_venv/bin/activate
unset PYTHONPATH
cd ~/energy_platform
pip install -r requirements.txt
```

Dans chaque nouveau terminal, réactivez l'environnement :
`source ~/energy_venv/bin/activate && unset PYTHONPATH`

### 3.3 Démarrer Cassandra

```bash
sudo systemctl start cassandra
nodetool status          # attendre la ligne qui commence par UN (1 à 2 minutes)
```

### 3.4 Créer la base

```bash
cd ~/energy_platform
python reset_db.py --create-only      # crée « energy » sans rien supprimer
```

> `python reset_db.py` **sans** `--create-only` supprime puis recrée la base : toutes les données sont perdues.

## 4. Exécution

Chaque composant tourne dans son propre terminal.

**Terminal 1 : l'API**

```bash
source ~/energy_venv/bin/activate && unset PYTHONPATH
cd ~/energy_platform
uvicorn api:app --host 0.0.0.0 --port 8000
```

Test : `curl http://127.0.0.1:8000/health`. Documentation interactive : `http://localhost:8000/docs`.
Au premier démarrage, l'API crée les tables manquantes et les 3 comptes de démonstration.

**Terminal 2 : les données de démonstration (première fois seulement)**

```bash
source ~/energy_venv/bin/activate && unset PYTHONPATH
cd ~/energy_platform
python simulator.py        # 30 compteurs, 7 jours, 10 080 mesures, 5 anomalies injectées
python check_db.py         # vérifie le nombre de lignes
```

**Terminal 3 : l'interface**

```bash
source ~/energy_venv/bin/activate && unset PYTHONPATH
cd ~/energy_platform/dashboard
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Ouvrez ensuite **http://localhost:8501**.

### Lancement en une commande

```bash
cat > ~/lancer.sh <<'SCRIPT'
#!/bin/bash
source ~/energy_venv/bin/activate
unset PYTHONPATH
sudo systemctl start cassandra
echo "Attente de Cassandra..."
until nodetool status 2>/dev/null | grep -q '^UN'; do sleep 5; done
cd ~/energy_platform
uvicorn api:app --port 8000 > ~/api.log 2>&1 &
trap "kill $!" EXIT
sleep 8
cd dashboard
streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
SCRIPT
```

Ensuite, à chaque fois : `bash ~/lancer.sh` (arrêt : `Ctrl+C`). Les erreurs de l'API sont dans `~/api.log`.

### Ouvrir l'application depuis Windows (VirtualBox)

Le projet tourne dans la VM, le navigateur peut rester sous Windows :
**Configuration de la VM → Réseau → Avancé → Redirection de ports**, règle TCP, port hôte `8501`, port invité `8501`.
Puis ouvrez `http://localhost:8501` sous Windows. En mode réseau « Pont », utilisez `http://IP_DE_LA_VM:8501` (`hostname -I`).

## 5. Première utilisation

1. Ouvrez `http://localhost:8501` et connectez-vous avec le compte administrateur.
2. **Paramètres → Lancer l'analyse** (sinon les graphiques et les anomalies sont vides).
3. Parcourez le tableau de bord, les anomalies, les prédictions et les rapports.
4. Déconnectez-vous et testez `manager` : seuls les bâtiments B1 et B2 apparaissent.

### Comptes de démonstration

La connexion accepte l'**e-mail** ou le **nom d'utilisateur**.

| Rôle | Utilisateur | E-mail | Mot de passe |
|---|---|---|---|
| Administrateur | `admin` | admin@energywatch.local | `admin123` |
| Analyste | `analyst` | analyst@energywatch.local | `analyst123` |
| Responsable (B1, B2) | `manager` | manager@energywatch.local | `manager123` |

À changer avant toute utilisation réelle (page **Utilisateurs** ou **Mon profil**).
Mot de passe perdu : `python reset_admin.py admin admin123`.

**Sécurité** : après 5 mots de passe faux, le compte est bloqué 5 minutes (compteur gardé en mémoire : redémarrer l'API le remet à zéro).

## 6. Vérifier les données dans Cassandra

```bash
cqlsh
```
```sql
USE energy;
DESCRIBE TABLES;
SELECT * FROM buildings;
SELECT * FROM daily_by_meter WHERE meter_id='M-01' LIMIT 7;
-- remplacer la date par une date affichée ci-dessus
SELECT ts, kwh, voltage FROM readings_by_meter_day WHERE meter_id='M-01' AND day='2026-12-11' LIMIT 10;
SELECT * FROM anomalies_by_building WHERE building_id='B1';
```

Principales tables : `buildings`, `meters`, `readings_by_meter_day` (partition = compteur + jour), `daily_by_meter`,
`daily_by_building`, `anomalies_by_building`, `users`, `notifications_by_user`, `monthly_reports`, `settings`.

> Évitez `SELECT *` sans condition sur `readings_by_meter_day` : la requête parcourrait toutes les partitions.

## 7. Fonctionnalités par rôle

| Page | Administrateur | Analyste | Responsable |
|---|---|---|---|
| Tableau de bord | tous les bâtiments | tous | ses bâtiments |
| Bâtiments / Compteurs | gestion complète | consultation | les siens |
| Suivi énergétique | tous | tous | ses bâtiments |
| Analyse | oui | oui | non |
| Anomalies | statut + commentaires | commentaires | consultation, signalement |
| Prédiction | tous | tous | ses bâtiments |
| Recommandations | gestion | création / consultation | consultation |
| Rapports PDF / CSV | tous | tous | ses bâtiments |
| Utilisateurs | gestion complète | non | non |
| Notifications | toutes | personnelles | personnelles |
| Paramètres | gestion complète | profil | profil |

Les droits sont appliqués par l'API, pas seulement par l'interface. L'interface est disponible en **français et en anglais**.

## 8. Options (variables d'environnement)

À définir avant de lancer l'API, par exemple `export APP_SECRET="une-longue-chaine"`.

| Variable | Rôle | Défaut |
|---|---|---|
| `CASSANDRA_HOSTS` | adresse(s) de Cassandra | 127.0.0.1 |
| `CASSANDRA_PORT` | port de Cassandra | 9042 |
| `API_URL` | adresse de l'API (interface, simulateur) | http://127.0.0.1:8000 |
| `APP_SECRET` | clé de signature des sessions | change-me-in-production |
| `INGEST_KEY` | clé d'ingestion du simulateur | dev-ingest-key |
| `ANTHROPIC_API_KEY` | active les recommandations par Claude (facultatif) | absente : moteur local |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | envoi des rapports mensuels par e-mail (facultatif) | absentes |

Sans clé Anthropic, les recommandations viennent du moteur d'analyse local, hors ligne et sans coût.
Les rapports mensuels PDF sont générés automatiquement par l'API (rapport du mois précédent s'il manque).

## 9. Mise à jour

```bash
cd ~/Downloads && unzip -o energy_watch_v5.zip -d ~/
source ~/energy_venv/bin/activate && unset PYTHONPATH
cd ~/energy_platform && pip install -r requirements.txt
```

Relancez ensuite l'API et Streamlit. Vos données Cassandra sont conservées : ne relancez pas `reset_db.py`.
Pour régénérer les données de démonstration : `python simulator.py --reset` (comptes conservés).

## 10. Dépannage

| Symptôme | Cause probable / solution |
|---|---|
| `Server is not initialized yet` (nodetool) | Cassandra démarre encore : attendre 1 à 2 minutes |
| `NoHostAvailable` | Cassandra arrêtée ou base absente : `sudo systemctl start cassandra`, puis `python reset_db.py --create-only` |
| `cqlsh` : `No module named 'cqlshlib'` | `PYTHONPATH=$(dirname $(find /usr /opt -type d -name cqlshlib \| head -1)) cqlsh` |
| « API injoignable » dans l'interface | API non lancée (terminal 1) ou `API_URL` incorrect |
| Graphiques et anomalies vides | Simulateur non lancé, ou analyse non lancée (Paramètres) |
| `ModuleNotFoundError` | Environnement non activé, ou `pip install -r requirements.txt` oublié |
| Erreur de syntaxe au lancement de Streamlit | Python inférieur à 3.12 : `python3 --version` |
| « Trop de tentatives » | Compte bloqué 5 min : attendre, ou redémarrer l'API |
| Connexion par e-mail refusée | Utiliser le nom d'utilisateur, ou vérifier : `SELECT username, email FROM energy.users;` |
| Page inaccessible depuis Windows | Redirection de port VirtualBox (section 4) ; en dernier recours `sudo ufw allow 8501` |
| Interface lente | Donner 4 Go de mémoire et 2 processeurs à la VM |

## 11. Description du code

Voir **GUIDE_DU_CODE.md** : rôle de chaque fichier, trajet d'une donnée et « où modifier quoi ».
