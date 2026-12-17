# Energy Watch – Guide du code

Ce document explique **à quoi sert chaque fichier**, **où se trouve Streamlit** et **comment les données circulent**.

---

## 1. Vue d'ensemble : 4 couches

```
 simulator.py ──(HTTP)──►  api.py (FastAPI)  ──►  Cassandra (base « energy »)
                               ▲   │                    ▲
                               │   └─ analysis.py ──────┘   calculs : consommation, anomalies, prévisions
                               │
                  (HTTP, requests)
                               │
              dashboard/app.py (STREAMLIT)  ◄── navigateur : http://localhost:8501
```

| Couche | Technologie | Dossier / fichier | Rôle |
|---|---|---|---|
| Interface | **Streamlit** | `dashboard/` | Pages web, graphiques, formulaires |
| Service | **FastAPI** (uvicorn) | `api.py` (+ `auth.py`, `analysis.py`…) | Règles métier, sécurité, accès à la base |
| Calcul | Pandas, NumPy, scikit-learn | `analysis.py`, `detection_compare.py`, `reco_engine.py` | Détection d'anomalies, prévisions, comparaisons |
| Données | **Apache Cassandra** | `schema.cql`, `db.py` | Stockage des mesures, comptes, anomalies |

**Règle importante :** Streamlit ne parle **jamais** directement à Cassandra. Il appelle l'API (`requests`), qui interroge la base. L'interface et les données sont donc séparées.

---

## 2. Où se trouve Streamlit ?

**Uniquement dans le dossier `dashboard/`.** Tout le reste du projet (API, base, simulateur) est du Python « classique ».

| Élément Streamlit | Où | Ce qu'il fait |
|---|---|---|
| `st.set_page_config` | `dashboard/app.py` | Titre de l'onglet (« Energy Watch »), largeur de page |
| `st.navigation` + `st.Page` | `dashboard/app.py` | Déclare les pages et le menu de gauche, **différent selon le rôle** (ADMIN, ANALYST, MANAGER) |
| `pg.run()` | fin de `app.py` | Exécute la page sélectionnée (un fichier de `dashboard/views/`) |
| `st.session_state` | partout | Mémoire de la session : jeton de connexion, utilisateur, langue, menu réduit |
| `st.dialog` | `views/batiments.py`, `compteurs.py`, `utilisateurs.py` | Fenêtres modales (ajouter / modifier / voir / supprimer) |
| `st.columns`, `st.container(key=…)` | partout | Mise en page ; la clé sert de « crochet » pour le CSS (ex. `.st-key-topbar`) |
| `st.altair_chart` | `dashboard/ui.py` | Graphiques (barres, courbes, beignet, carte thermique) |
| `st.markdown(..., unsafe_allow_html=True)` | `dashboard/ui.py` | Injecte le CSS et les cartes HTML personnalisées |
| Thème | `dashboard/.streamlit/config.toml` | Couleurs de base (vert), arrondis, mode clair |

Lancer l'interface : `cd dashboard && streamlit run app.py --server.address 0.0.0.0 --server.port 8501`

Fonctionnement d'une page Streamlit : **à chaque clic, le script de la page est ré-exécuté de haut en bas**. C'est pourquoi on garde l'état dans `st.session_state`.

---

## 3. Fichiers à la racine (back-end)

| Fichier | Contenu et rôle |
|---|---|
| `api.py` | **Cœur du serveur FastAPI.** Toutes les routes : connexion (`/auth/login`), utilisateurs, bâtiments, compteurs, mesures (`/readings`), anomalies, prévisions, recommandations, notifications, rapports, paramètres. Crée les tables manquantes et les 3 comptes de démonstration au démarrage. Contient `SafeJSONResponse` (remplace `NaN` par `null` pour éviter les erreurs 500). |
| `auth.py` | Sécurité : hachage des mots de passe (`hash_password`, `verify_password`), jetons signés (`make_token`, `parse_token`), contrôle d'accès par rôle (`current_user`, `require`), clé d'ingestion des mesures. |
| `analysis.py` | **Cœur analytique (Pandas).** `run_analysis` calcule les consommations journalières et détecte les anomalies (z-score robuste par créneau de 30 min) ; `silence_anomalies` traite les compteurs muets comme des anomalies ; `meters_overview` (états en ligne / silencieux / en attente) ; `forecast` et `forecast_hourly` (prévisions) ; `compare_buildings`, `dashboard_summary`, `analysis_summary`. |
| `detection_compare.py` | Compare 4 méthodes de détection (z-score robuste, z-score classique, seuil statique, Isolation Forest) avec la « vérité terrain » connue du simulateur : précision, rappel, F1. |
| `reco_engine.py` | Recommandations et explications d'anomalies : moteur local (règles + statistiques) ou Claude si `ANTHROPIC_API_KEY` est défini. |
| `monthly_report.py` | Rapport mensuel PDF par bâtiment : génération, stockage, notification, envoi e-mail, planificateur automatique le 1er du mois. |
| `notifications.py` | `push` : écrit une notification pour les destinataires concernés. |
| `demo_data.py` | Génère 7 jours de mesures de démonstration pour **un** compteur (bouton « Générer des mesures de démonstration »). Sans doublon. |
| `db.py` | Connexion unique à Cassandra (`get_session`) et cache des requêtes préparées (`prepare`). |
| `schema.cql` | Définition des tables Cassandra (voir §6). |
| `simulator.py` | Simule 30 compteurs × 7 jours × 48 mesures = 10 080 mesures avec 5 anomalies injectées. N'ajoute rien si la base contient déjà des données ; `--reset` repart de zéro. |
| `reset_db.py` | Supprime et recrée la base « energy » sans `cqlsh`. |
| `check_db.py` | Vérifie la connexion et les nombres de lignes attendus. |
| `reset_admin.py` | Crée / réinitialise le compte administrateur directement en base. |
| `requirements.txt` | Dépendances Python. |
| `README.md` | Guide d'installation et d'utilisation. |

---

## 4. Dossier `dashboard/` (Streamlit)

### Fichiers d'infrastructure

| Fichier | Rôle |
|---|---|
| `app.py` | **Point d'entrée Streamlit.** Si personne n'est connecté : pages Accueil et Connexion. Sinon : menu selon le rôle (`NAV`), barre supérieure (recherche, langue FR/EN, cloche de notifications, utilisateur, déconnexion), puis `pg.run()`. |
| `common.py` | Fonctions partagées : `call` / `get` / `act` (appels à l'API avec le jeton), `token`, `user`, `role`, `role_label`. |
| `ui.py` | **Toute l'apparence** : CSS global, icônes SVG, cartes KPI (`kpi`, `kpis`), titre de page (`page_head`), badges, tableaux (`table`), graphiques Altair. Pour changer les couleurs ou les espacements, c'est ici. |
| `sidebar.py` | Menu latéral repliable : bouton « Réduire le menu » (icônes seules / icônes + libellés). |
| `i18n.py` + `i18n_en.py` | Traduction FR/EN : le français sert de clé, `t("texte")` renvoie l'anglais si la langue est EN. |
| `security.py` | Générateur de mots de passe forts et mesure de robustesse (formulaire utilisateur). |
| `pdf_report.py` | PDF des rapports exportés depuis la page Rapports (ReportLab). |
| `style.py` | Ancienne version du thème (non utilisée, conservée pour référence). |
| `assets/logo.svg`, `icon.svg` | Logo Energy Watch et icône. |
| `.streamlit/config.toml` | Thème Streamlit (couleurs, arrondis). |

### Pages (`dashboard/views/`) et API utilisée

| Page (fichier) | Ce qu'elle affiche | Routes de l'API utilisées |
|---|---|---|
| `accueil.py` | Page d'accueil publique (présentation). **Aperçu de démonstration en dur**, non connecté aux données. | – |
| `connexion.py` | Formulaire e-mail / mot de passe. | `/auth/login` |
| `dashboard.py` | Tableau de bord : KPI, consommation par bâtiment, répartition (beignet), carte thermique, santé du système, actions rapides (ADMIN), dernières anomalies et mesures, activité récente. | `/dashboard/summary`, `/buildings/daily`, `/anomalies`, `/meters/overview`, `/health`, `/activity` |
| `batiments.py` | Liste des bâtiments (type, statut, compteurs, surface, consommation, kWh/m², anomalies), ajout / modification / suppression. | `/buildings`, `/meters/overview`, `/anomalies` |
| `compteurs.py` | Liste des compteurs, états (en ligne, silencieux, en attente, inactif), détail, génération de mesures de démonstration. | `/meters`, `/meters/overview`, `/meters/{id}/demo-readings`, `/analysis/run` |
| `suivi.py` | Suivi de la consommation par bâtiment, compteur et période (journalier, horaire). | `/consumption/daily`, `/consumption/hourly` |
| `analyse.py` | Analyse comparative des bâtiments, intensité énergétique, comparaison des méthodes de détection. | `/analysis/summary`, `/buildings/compare`, `/analysis/compare-methods` |
| `anomalies.py` | Liste et détail des anomalies, gravité, statut (nouvelle / en cours / résolue), explication, relance de l'analyse. | `/anomalies`, `/anomalies/status`, `/anomalies/explain`, `/analysis/run` |
| `predictions.py` | Prévisions de consommation à 7 jours par bâtiment. | `/predictions` |
| `recommandations.py` | Conseils d'économie d'énergie, génération par l'IA ou le moteur local. | `/recommendations`, `/recommendations/generate`, `/ai/status` |
| `rapports.py` | Rapports mensuels PDF et exports. | `/reports/monthly`, `/reports/monthly/generate` |
| `utilisateurs.py` | Gestion des comptes (création, rôles, bâtiments affectés, activation). *ADMIN uniquement.* | `/users` |
| `notifications.py` | Centre de notifications (lues / non lues). | `/notifications`, `/notifications/read` |
| `parametres.py` | Seuils de surveillance, tarifs, profil, changement de mot de passe. | `/settings`, `/auth/change-password`, `/analysis/run` |

**Rôles :** ADMIN voit toutes les pages ; ANALYST voit les analyses sans la gestion des utilisateurs ; MANAGER ne voit que les bâtiments qui lui sont affectés.

---

## 5. D'où viennent les données ?

| Donnée | Origine |
|---|---|
| Mesures des compteurs | **Générées** par `simulator.py` (profil journalier + bruit, graine fixe 42, dates relatives à aujourd'hui) |
| Consommations journalières, anomalies, prévisions | **Calculées** par `analysis.py` quand on clique sur « Lancer l'analyse » |
| Aperçu de la page d'accueil | **En dur** (démonstration) dans `views/accueil.py` |
| Tarif, CO₂, seuils | Valeurs par défaut dans `analysis.py`, **modifiables** dans Paramètres (table `settings`) |

**Exemple de parcours :** clic sur « Lancer l'analyse » → `views/parametres.py` appelle `POST /analysis/run` → `api.py` exécute `analysis.run_analysis()` → lecture des mesures dans Cassandra, calcul Pandas, écriture des consommations et anomalies, notifications → la page se recharge et affiche les nouveaux chiffres.

---

## 6. Base Cassandra (keyspace `energy`)

| Table | Contenu |
|---|---|
| `buildings`, `meters` | Bâtiments et compteurs |
| `readings_by_meter_day` | Mesures brutes (une partition par compteur et par jour) |
| `daily_by_meter`, `daily_by_building` | Consommations journalières calculées |
| `anomalies_by_building`, `anomaly_events` | Anomalies détectées et commentaires de suivi |
| `users`, `manager_buildings` | Comptes, rôles et affectations des responsables |
| `notifications_by_user` | Notifications |
| `recommendations_by_building` | Recommandations |
| `settings` | Paramètres modifiables |
| `activity_log`, `monthly_reports` | Journal d'activité et rapports mensuels (créées par l'API au démarrage) |

---

## 7. Où modifier quoi ?

| Je veux… | Fichier |
|---|---|
| Changer les couleurs, les espacements, l'aspect des cartes | `dashboard/ui.py` (CSS) et `.streamlit/config.toml` |
| Changer l’ordre des cartes du tableau de bord | `dashboard/views/dashboard.py` |
| Aligner la barre du haut (langue, cloche, utilisateur) | contenu dans `dashboard/app.py`, style `.st-key-topbar` dans `dashboard/ui.py` |
| Ajouter une page | Créer `dashboard/views/ma_page.py`, puis l'ajouter dans `NAV` de `dashboard/app.py` |
| Ajouter une route d'API | `api.py` |
| Changer la méthode de détection ou les seuils | `analysis.py` (`detect_anomalies`) |
| Changer le nom du produit | `dashboard/app.py`, `views/connexion.py`, `assets/logo.svg`, `api.py` |
| Ajouter une traduction | `dashboard/i18n_en.py` |

---

## 8. Commandes de lancement

```bash
source ~/energy_venv/bin/activate && unset PYTHONPATH

# 1. Base (une fois)       cd ~/energy_platform && python reset_db.py
# 2. API                   uvicorn api:app --host 0.0.0.0 --port 8000
# 3. Données (une fois)    python simulator.py
# 4. Vérification          python check_db.py
# 5. Interface             cd dashboard && streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Comptes de démonstration : `admin` / `admin123`, `analyst` / `analyst123`, `manager` / `manager123`.
