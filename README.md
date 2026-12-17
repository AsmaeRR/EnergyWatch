# Energy Watch – Guide d'installation complet (Cassandra + FastAPI + Streamlit)

## 1. Arborescence finale à respecter
Tous les fichiers vont dans UN seul dossier de projet, avec cette structure exacte :

    energy_platform/
    ├── requirements.txt
    ├── schema.cql
    ├── db.py
    ├── auth.py
    ├── notifications.py
    ├── analysis.py
    ├── api.py
    ├── simulator.py
    ├── README.md
    ├── RAPPORT_plan.md
    └── dashboard/
        ├── app.py                  <- point d'entrée Streamlit
        ├── common.py
        ├── pdf_report.py           <- NOUVEAU : ici, à côté de app.py (pas dans views/)
        └── views/
            ├── accueil.py          ├── connexion.py        ├── dashboard.py
            ├── batiments.py        ├── compteurs.py        ├── suivi.py
            ├── analyse.py          ├── anomalies.py        ├── predictions.py
            ├── recommandations.py  ├── utilisateurs.py     ├── notifications.py
            ├── parametres.py
            └── rapports.py         <- MODIFIÉ : remplace l'ancienne version

## 2. Faut-il modifier la base de données ?
- **Pour l'export PDF : non.** Le PDF est généré par Python (bibliothèque reportlab), rien à changer dans Cassandra.
- **Pour les rôles / login / notifications : oui, une seule fois** si vous n'avez pas encore appliqué le dernier `schema.cql`
  (celui qui contient les tables `users`, `manager_buildings`, `notifications_by_user`, ...). Vérification :

      cqlsh -e "DESCRIBE TABLES;" energy

  Si `users` n'apparaît pas dans la liste, recréez le keyspace :

      cqlsh -e "DROP KEYSPACE IF EXISTS energy;"
      cqlsh -f schema.cql

## 3. Où exécuter le code : dans la machine virtuelle ?
**Recommandé : tout dans la VM** (Cassandra, API, simulateur, dashboard). Rien à configurer côté réseau Cassandra
(tout communique en 127.0.0.1) ; seul le port du dashboard doit être joignable depuis votre navigateur.

    Navigateur (PC hôte)  ──►  VM : Streamlit :8501  ──►  API :8000  ──►  Cassandra :9042

| Composant | Où | Port |
|---|---|---|
| Cassandra | VM (déjà installé) | 9042 |
| API FastAPI | VM | 8000 (interne) |
| Simulateur | VM | — |
| Dashboard Streamlit | VM | 8501 (à ouvrir depuis l'hôte) |

### 3.1 Copier le projet dans la VM (choisir UNE méthode)
- **Dossier partagé** (VirtualBox : Périphériques > Dossiers partagés ; VMware : Shared Folders), puis `cp -r` vers `~/energy_platform`.
- **scp depuis l'hôte** : `scp -r energy_platform utilisateur@IP_VM:~/`
- **Copier-coller** de chaque fichier avec `nano chemin/fichier.py` dans la VM (long mais sans outil).
- Trouver l'IP de la VM : `hostname -I`

### 3.2 Réseau de la VM (pour ouvrir le dashboard depuis l'hôte)
- Mode **Pont (Bridged)** : utilisez directement `http://IP_VM:8501`.
- Mode **NAT** : ajoutez une redirection de port hôte 8501 -> invité 8501, puis ouvrez `http://localhost:8501`.
- Sinon, travaillez dans le navigateur de la VM : `http://localhost:8501`.

## 4. Installation pas à pas (dans la VM, terminal)

### Étape 1 – Vérifier Cassandra
    nodetool status        # la ligne doit commencer par UN (Up/Normal)
    cqlsh                  # doit ouvrir le prompt cqlsh>   (quitter : exit)

### Étape 2 – Paquets système (Ubuntu/Debian)
    sudo apt update && sudo apt install -y python3 python3-venv python3-pip

### Étape 3 – Créer la base
    cd ~/energy_platform
    cqlsh -f schema.cql

### Étape 4 – Environnement Python
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
(Re-activer l'environnement dans chaque nouveau terminal : `source venv/bin/activate`.)

### Étape 5 – Lancer l'API (terminal 1)
    cd ~/energy_platform && source venv/bin/activate
    uvicorn api:app --host 0.0.0.0 --port 8000
Au premier démarrage, 3 comptes de démonstration sont créés. Test : `curl http://127.0.0.1:8000/health`.
Documentation interactive : `http://IP_VM:8000/docs`.

### Étape 6 – Générer les données (terminal 2)
    cd ~/energy_platform && source venv/bin/activate
    python simulator.py
Résultat attendu : `10080 mesures insérées` (30 compteurs x 7 jours x 48 mesures, 5 anomalies injectées).

### Étape 7 – Lancer le dashboard (terminal 3)
    cd ~/energy_platform/dashboard && source ../venv/bin/activate
    streamlit run app.py --server.address 0.0.0.0 --server.port 8501
Ouvrir `http://IP_VM:8501` (ou `http://localhost:8501`).

### Étape 8 – Première utilisation
1. Page **Accueil** > « Se connecter ».
2. Connexion `admin` / `admin123`.
3. **Paramètres** > « Lancer l'analyse maintenant » (sinon les graphiques sont vides).
4. Vérifier : Dashboard, Détection des anomalies (5 anomalies attendues), Rapports (PDF et CSV).
5. Se déconnecter et tester `manager` / `manager123` : seuls les bâtiments B1 et B2 doivent apparaître.

Comptes de démonstration : admin/admin123 · analyst/analyst123 · manager/manager123.

## 5. Vérifier les données dans Cassandra
    cqlsh
    DESCRIBE KEYSPACE energy;
    SELECT * FROM energy.readings_by_meter_day WHERE meter_id='M-04' AND day='AAAA-MM-JJ' LIMIT 5;
    SELECT * FROM energy.anomalies_by_building WHERE building_id='B1';
    SELECT username, user_role FROM energy.users;
(`day` = une des 7 dernières dates ; évitez `SELECT count(*)` sur toute la table, trop lent.)

## 6. Variables d'environnement (optionnelles)
| Variable | Rôle | Défaut |
|---|---|---|
| CASSANDRA_HOSTS | adresse(s) Cassandra | 127.0.0.1 |
| CASSANDRA_PORT | port Cassandra | 9042 |
| API_URL | adresse de l'API (dashboard, simulateur) | http://127.0.0.1:8000 |
| APP_SECRET | clé de signature des sessions | change-me-in-production |
| INGEST_KEY | clé d'ingestion du simulateur | dev-ingest-key |
Exemple : `export APP_SECRET="une-longue-chaine-aleatoire"` avant de lancer l'API.

## 7. Variante : Python sur le PC hôte, Cassandra seule dans la VM
Dans la VM, modifier `/etc/cassandra/cassandra.yaml` (chemin selon l'installation) :

    rpc_address: 0.0.0.0
    broadcast_rpc_address: IP_VM
puis `sudo systemctl restart cassandra`, ouvrir le port 9042, et sur l'hôte :

    export CASSANDRA_HOSTS=IP_VM        # Windows PowerShell : $env:CASSANDRA_HOSTS="IP_VM"
Le reste des étapes 3 à 8 se fait sur l'hôte. Cette variante est plus longue à régler : préférez la section 3.

## 8. Dépannage
| Symptôme | Cause probable / solution |
|---|---|
| `NoHostAvailable` | Cassandra arrêté ou keyspace absent : `nodetool status`, puis `cqlsh -f schema.cql` |
| `ModuleNotFoundError: pdf_report` | `pdf_report.py` n'est pas dans `dashboard/` (à côté de `app.py`) |
| `ModuleNotFoundError: reportlab` | `pip install -r requirements.txt` dans l'environnement actif |
| `asyncore` / erreur du driver (Python 3.12) | `pip install -U cassandra-driver` (le dashboard exige Python 3.12 ou plus) |
| « API injoignable » dans le dashboard | l'API n'est pas lancée (étape 5) ou `API_URL` incorrect |
| Graphiques vides | analyse non lancée (étape 8.3) ou simulateur non exécuté |
| Connexion refusée (401) | mauvais identifiants ; comptes créés seulement si la table `users` est vide |
| Page du dashboard inaccessible depuis l'hôte | réseau de la VM (3.2) ou pare-feu : `sudo ufw allow 8501` |

## 9. Matrice des droits (appliquée par l'API, pas seulement par l'interface)
| Page | ADMIN | ANALYST | MANAGER |
|---|---|---|---|
| Dashboard | tous | tous | ses bâtiments |
| Bâtiments / Compteurs | gestion complète | consultation | les siens |
| Suivi énergétique | tous | tous | ses bâtiments |
| Analyse énergétique | tous | tous | — |
| Anomalies | statut + commentaires | commentaires | consultation, commentaire, signalement |
| Prédictions | tous | tous | ses bâtiments |
| Recommandations | gestion | création / consultation | consultation |
| Rapports (PDF / CSV) | tous | tous | ses bâtiments |
| Utilisateurs | gestion complète | — | — |
| Notifications | toutes | personnelles | personnelles |
| Paramètres | gestion complète | profil | profil |

## 10. Intelligence artificielle (recommandations et explications)
Deux moteurs, choisis automatiquement et toujours indiqués dans l'interface :
- **Claude (API Anthropic)** si la variable `ANTHROPIC_API_KEY` est définie avant de lancer l'API :

      export ANTHROPIC_API_KEY="votre-clé"
      uvicorn api:app --host 0.0.0.0 --port 8000

  Seuls des agrégats (kWh moyens, types d'anomalies, tendances) sont envoyés, jamais de données personnelles.
  Modèle modifiable avec `ANTHROPIC_MODEL`. L'utilisation de l'API est facturée par Anthropic.
- **Moteur d'analyse local** (règles et statistiques) sans clé : fonctionne hors ligne, sans coût.
Utilisation : page *Recommandations* > « Générer les recommandations » (ADMIN et ANALYST) ;
page *Détection des anomalies* > « Expliquer cette anomalie » (tous les rôles).

## 11. Mise à jour du code déjà installé dans la VM
Après avoir copié le nouveau zip dans la VM : `unzip -o energy_platform.zip -d ~/` puis relancer l'API
et Streamlit. Aucune modification de la base n'est nécessaire.

## 12. Nouveautés : langues, rapports mensuels, comparaison des méthodes
Après `unzip -o`, installez les nouvelles dépendances puis relancez l'API et Streamlit (aucun `cqlsh` nécessaire : l'API crée
elle-même la table `monthly_reports` au démarrage) :

    cd ~/energy_platform && source venv/bin/activate && unset PYTHONPATH
    pip install -r requirements.txt

- **Langues FR / EN** : sélecteur « Langue / Language » dans la barre latérale (avant et après connexion). Les messages d'erreur
  renvoyés par l'API et certaines valeurs stockées restent en français.
- **Rapports mensuels PDF** : générés automatiquement par l'API (vérification toutes les heures, rapport du mois précédent s'il
  manque), stockés dans Cassandra, téléchargeables dans *Rapports* > « Rapports mensuels (PDF) ». Les responsables du bâtiment sont
  notifiés dans l'application. Génération manuelle possible (ADMIN / ANALYST). L'API doit tourner pour que le planificateur agisse.
- **E-mail (facultatif)** : si ces variables sont définies avant `uvicorn`, le PDF est aussi envoyé par e-mail aux responsables
  (adresse renseignée dans leur compte) :

      export SMTP_HOST=smtp.gmail.com SMTP_PORT=587 SMTP_USER=vous@gmail.com SMTP_PASSWORD="mot-de-passe-application" SMTP_FROM=vous@gmail.com
- **Comparaison des méthodes de détection** : *Analyse énergétique* > « Méthodes de détection » : z-score robuste, z-score classique,
  seuil statique et Isolation Forest, évalués (précision, rappel, F1) sur les 5 anomalies injectées par le simulateur.
- Aucune alerte automatique (e-mail, SMS, WhatsApp) n'est envoyée en dehors du rapport mensuel.

## 13. Nouvelle interface (refonte visuelle)
Interface réécrite : page d'accueil et connexion illustrées, barre du haut (langue, notifications, profil, déconnexion), cartes
d'indicateurs, tableaux avec recherche et filtres, fenêtres de saisie pour ajouter ou modifier, graphiques Altair. Aucun emoji :
icônes SVG intégrées et icônes Material de Streamlit.
- Nouveaux fichiers : `dashboard/ui.py` (composants), `dashboard/assets/` (logo), `dashboard/.streamlit/config.toml` (thème).
- Les colonnes `btype`, `address`, `floors` (bâtiments) et `status` (compteurs) sont ajoutées automatiquement au démarrage de l'API.
- Mise à jour d'une installation existante :

      cd ~/Downloads && unzip -o energy_platform.zip -d ~/
      cd ~/energy_platform && source venv/bin/activate && unset PYTHONPATH
      pip install -r requirements.txt
      uvicorn api:app --host 0.0.0.0 --port 8000                 # terminal 1 (relancer)
      cd dashboard && streamlit run app.py --server.address 0.0.0.0 --server.port 8501   # terminal 3 (relancer)
- Les polices (Plus Jakarta Sans) viennent de Google Fonts : sans internet, la police système est utilisée.

## 14. Version 3 de l'interface (connexion, tableau de bord enrichi, prévisions horaires)
- **Connexion** : adresse e-mail (ou nom d'utilisateur) + mot de passe, « Mot de passe oublié ? ».
  Chaque utilisateur saisit toujours ses identifiants (pas de connexion automatique, pas de double authentification). Les comptes de démonstration ne sont plus affichés
  (les 3 comptes restent créés au premier démarrage : à changer ou supprimer dans *Utilisateurs*).
- **Tableau de bord** : carte thermique heure × jour, top 5 des compteurs, santé du système, anomalies par gravité et statut,
  anomalies prioritaires (statut modifiable), actions rapides, activité récente, dernières anomalies et mesures.
- **Analyse** : profil horaire (jours ouvrés / week-end), top 10, carte thermique, indicateurs statistiques par bâtiment.
- **Prédiction** : modèle horaire (profil médian par type de jour), réel contre prévu sur 48 h, erreur MAPE, prévision jour par jour.
- **Rapports** : types de rapport sous forme de cartes, aperçu, contenu du rapport, PDF ou CSV.
- **Profil** : bandeau de profil, informations du compte, mot de passe, sécurité, pour les 3 rôles.
- **Recherche** dans la barre du haut : pages, bâtiments et compteurs.
- Une table `activity_log` est créée automatiquement pour le journal d'activité.

## 15. Comptes de connexion et notifications
Comptes créés au premier démarrage de l'API (champ « Adresse e-mail » : l'e-mail ou le nom d'utilisateur fonctionne) :

| Rôle | Nom d'utilisateur | E-mail | Mot de passe |
|---|---|---|---|
| Administrateur | `admin` | admin@energywatch.local | `admin123` |
| Analyste | `analyst` | analyst@energywatch.local | `analyst123` |
| Responsable (bâtiments B1 et B2) | `manager` | manager@energywatch.local | `manager123` |

Si vous avez changé ces mots de passe, utilisez les vôtres. En cas d'oubli ou si la connexion échoue :

    cd ~/energy_platform && source venv/bin/activate && unset PYTHONPATH
    python reset_admin.py admin admin123

- **Cloche de notifications** (barre du haut) : pastille rouge avec le nombre de notifications non lues, liste déroulante, « Marquer comme lue »,
  « Tout marquer comme lu », lien vers la page Notifications, mise à jour automatique toutes les 20 secondes.
- Notifications générées : nouvelle anomalie, analyse terminée, compteur silencieux, nouvelle recommandation, signalement d'un responsable,
  rapport mensuel disponible. Pour vérifier la cloche : *Mon profil* > « Envoyer une notification de test ».


## Base de données : création et simulation (sans doublons)

```bash
python reset_db.py              # supprime puis recrée la base « energy » (sans cqlsh)
uvicorn api:app --port 8000     # l'API ne crée les comptes de démonstration que s'il n'y en a aucun
python simulator.py             # remplit la base UNIQUEMENT si elle est vide
python simulator.py --reset     # vide les données simulées et les régénère (comptes conservés)
python check_db.py              # vérifie la connexion et le nombre exact de lignes
```


## 15. Connexion sans double authentification
La double authentification (TOTP) et la connexion automatique (« Se souvenir de moi », « Continuer en tant que … ») ont été retirées :
la page d'accueil s'affiche d'abord, puis chaque utilisateur saisit son e-mail (ou identifiant) et son mot de passe.
Pour supprimer l'ancienne table de la base (facultatif, sans effet sur le reste) :

    python - <<'EOF'
    import db
    db.get_session().execute("DROP TABLE IF EXISTS user_2fa", timeout=120)
    print("Table user_2fa supprimée.")
    EOF
