# Rapport – plan et éléments clés

1. Contexte et objectifs
2. Architecture : simulateur → API FastAPI → Cassandra → service d'analyse (Pandas) → Streamlit
3. Modélisation Cassandra (démarche « query-first »)
   | Requête métier | Table | Clé |
   |---|---|---|
   | Mesures d'un compteur sur un jour / une plage horaire | readings_by_meter_day | PK ((meter_id, day), ts) |
   | Consommation journalière d'un compteur | daily_by_meter | PK ((meter_id), day) |
   | Comparaison entre bâtiments | daily_by_building | PK ((building_id), day, meter_id) |
   | Anomalies d'un bâtiment | anomalies_by_building | PK ((building_id), day, meter_id) |
   - Partitionnement temporel : sans le jour dans la clé, la partition d'un compteur grossirait sans limite.
     Avec (meter_id, day) : 48 lignes par partition (30 min).
   - Clustering `ts DESC` : accès aux mesures les plus récentes, plages `ts >= ? AND ts <= ?`.
   - TWCS (fenêtre 1 jour) adaptée aux données horodatées en append-only.
   - Dénormalisation : une table par requête, pas de jointure.
4. Ingestion : requêtes préparées, `execute_concurrent_with_args`, lots de 500 mesures.
5. Simulation : 6 bâtiments x 5 compteurs, 7 jours x 48 mesures = 10 080 mesures.
6. Analyse : somme journalière, kWh/m²/jour, z-score robuste (médiane/MAD) par créneau de 30 min.
7. Anomalies injectées : pic ponctuel (M-04), consommation nocturne (M-09), coupure (M-14),
   surconsommation journée entière (M-21), surconsommation en soirée (M-27) → à comparer avec la détection.
8. Résultats (captures du dashboard), limites (RF=1, MAD sur 7 jours, jours fériés), perspectives
   (multi-nœuds RF=3, TTL, streaming Kafka, alertes).

## Ajout : sécurité et rôles
- Authentification : mots de passe hachés (PBKDF2-SHA256, sel), jetons signés HMAC avec expiration (8 h).
- Autorisation : 3 rôles (ADMIN, ANALYST, MANAGER) vérifiés à chaque requête de l'API.
- Cloisonnement MANAGER : table `manager_buildings` ; l'API filtre les données sur les bâtiments affectés.
- Ingestion machine : clé d'API (`X-API-Key`) distincte des comptes utilisateurs.
- Tables applicatives Cassandra : users, manager_buildings, notifications_by_user,
  recommendations_by_building, anomaly_events, settings.
