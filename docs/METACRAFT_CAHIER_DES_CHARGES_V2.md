# MetaCraft — Cahier des charges technique v2.0

**Date :** 12 décembre 2026  
**Projet :** MetaCraft  
**Dépôt :** `nxtex/MetaCraft`  
**Branche de travail :** `feat/metacraft-metadata-suite`

> Ce document transpose la méthode du cahier des charges SocialOS v2.0 à MetaCraft. Il distingue explicitement l'état constaté dans le dépôt, les décisions recommandées et les fonctionnalités futures. Une fonctionnalité décrite dans la cible n'est pas considérée comme livrée tant que son critère d'acceptation n'est pas passé.

---

## 1. Verdict sur l'existant et changements de la v2.0

MetaCraft possède déjà une base fonctionnelle : interface React/Vite, authentification JWT, API Go/Gin, stockage objet MinIO, base PostgreSQL, service Python/FastAPI pour les métadonnées et service R pour l'analyse par lot. Une page de métadonnées permet de consulter et modifier des champs, de lancer un audit heuristique et de créer une copie nettoyée.

Le principal risque n'est pas l'absence de fonctionnalités, mais la coexistence de plusieurs architectures et contrats qui ne sont pas encore alignés. La v2.0 doit stabiliser le socle avant d'ajouter des fonctions forensiques ou des traitements lourds.

| Problème constaté | Décision v2.0 |
|---|---|
| `SETUP.md` décrit Firebase alors que le code et Docker Compose utilisent JWT, PostgreSQL et MinIO | Une architecture de référence unique ; documentation de déploiement réécrite après validation |
| Plusieurs chemins d'extraction (extracteur Python spécialisé et moteur ExifTool) | ExifTool devient le moteur de référence des métadonnées ; les parseurs spécialisés enrichissent les résultats |
| Édition actuelle pouvant réécrire l'objet source | Édition non destructive par défaut : création d'une nouvelle version/cop ie de travail |
| Nettoyage et édition n'ont pas encore un historique complet avant/après | Chaque transformation devient une opération traçable et réversible par conservation de l'original |
| Audit fondé sur quelques heuristiques | Résultats classés par sévérité, règle, preuve observée, limites et version du moteur |
| Limite d'upload actuelle de 100 Mio | Garder cette limite au MVP ; concevoir le multipart pour une évolution ultérieure |
| Vidéo analysée essentiellement via ExifTool | Ajouter FFprobe pour les flux, codecs, durées, dimensions et pistes |
| Plusieurs services sans contrat de résultat versionné | Schéma commun `MetadataDocument` et version d'analyse |
| Risque de confondre indicateur et preuve forensique | MetaCraft signale des anomalies ; il ne certifie pas l'authenticité d'un fichier |

### Principes non négociables

1. L'original est immuable après ingestion.
2. Toute modification ou suppression de métadonnées produit une nouvelle version.
3. Chaque résultat est accompagné de sa provenance : outil, version, date, paramètres et fichier analysé.
4. Un constat heuristique n'est jamais présenté comme une preuve de falsification.
5. Le backend contrôle les droits d'accès ; le frontend ne décide jamais de l'accès à un fichier.
6. Les fichiers et métadonnées restent privés par défaut.

---

## 2. Périmètre produit : formats et capacités

MetaCraft est un atelier d'inspection, de gestion, d'édition contrôlée et d'audit des métadonnées de fichiers. Le produit est organisé par capacités réelles des formats et des outils, pas par promesses universelles.

| Famille | MVP | V1 | V2 |
|---|---|---|---|
| Images | JPEG, PNG, TIFF, WebP ; EXIF, IPTC, XMP, dimensions, profil couleur quand disponible | GIF, BMP, HEIC/HEIF selon support et tests | Formats RAW selon matrice ExifTool et corpus de validation |
| Vidéos | MP4, MOV, WebM, MKV ; tags disponibles via ExifTool | FFprobe complet : streams, codecs, durée, bitrate, time base | Analyse approfondie de conteneur et comparaison de versions |
| Audio | MP3, WAV, FLAC, OGG, M4A ; tags et propriétés | Couverture étendue des conteneurs et tags | Analyse de lots avancée et normalisation |
| PDF | Métadonnées document, auteur, producteur, dates, pages, chiffrement | Inventaire des pièces jointes, formulaires et révisions lorsque détectables | Analyse structurelle approfondie et rapports comparatifs |
| Documents bureautiques | DOCX, XLSX, PPTX : propriétés de base via outils compatibles | Propriétés étendues et inventaire des contenus incorporés | Audit approfondi par format |
| Archives | Détection du format et des propriétés générales | Inventaire sécurisé du contenu, sans extraction automatique par défaut | Analyse contrôlée des métadonnées des éléments internes |

Les formats non couverts par le moteur principal doivent être marqués « partiellement pris en charge » ou « non pris en charge ». Le système ne doit jamais afficher une extraction vide comme si elle était complète.

### Capacités MVP

- Importer un fichier et détecter son type réel.
- Extraire et présenter les métadonnées avec leurs groupes et valeurs originales.
- Rechercher et filtrer les champs.
- Modifier un ensemble limité de champs descriptifs compatibles avec le format.
- Créer une copie nettoyée selon un profil explicite.
- Lancer un audit heuristique transparent.
- Télécharger l'original ou une version dérivée.
- Consulter l'historique des opérations.
- Analyser un lot de fichiers et produire des statistiques descriptives.

### Hors périmètre du MVP

- Certification d'authenticité ou conclusion juridique.
- Récupération garantie de métadonnées supprimées.
- Détection certaine d'une manipulation à partir des seules métadonnées.
- Modification arbitraire de tous les champs de tous les formats.
- Décompression automatique d'archives non fiables.
- Exécution de macros, scripts ou contenus embarqués.
- Édition du contenu visuel ou sonore (retouche, montage, transcodage).
- Traitement illimité de fichiers volumineux sans pipeline asynchrone.

---

## 3. Architecture cible et état réel

### 3.1 Architecture de référence

Le choix recommandé est un monolithe modulaire pour l'API et des workers spécialisés pour les opérations coûteuses. On évite de multiplier les microservices tant que la charge et l'organisation de l'équipe ne le justifient pas.

| Couche | Technologie de référence | Responsabilité |
|---|---|---|
| Interface | React + Vite + TypeScript | Navigation, visualisation, édition, comparaison |
| API principale | Go + Gin | Authentification, autorisation, fichiers, versions, historique |
| Moteur métadonnées | Python + FastAPI + ExifTool | Extraction, édition contrôlée, nettoyage, audit |
| Analyse vidéo | FFprobe (à intégrer) | Flux, codecs, durée, dimensions, bitrate |
| Analyse par lot | Service R existant, à conserver seulement si sa valeur est confirmée | Statistiques agrégées |
| Base de données | PostgreSQL | Comptes, fichiers, versions, opérations, tâches |
| Stockage objet | MinIO en local / stockage S3 compatible en production | Originaux et dérivés |
| Déploiement | Docker Compose en local ; services déployés séparément en production | Configuration reproductible |

**État constaté dans la branche étudiée :** les éléments ci-dessus existent en partie. Le frontend dépend de React, Vite et TypeScript ; le backend Go utilise Gin et pgx ; le backend Python utilise FastAPI et MinIO ; PostgreSQL et MinIO sont définis dans Docker Compose ; un backend R est configuré. FFprobe n'est pas encore présent dans les dépendances Python consultées. Le pipeline d'upload est limité à 100 Mio dans le handler Go.

### 3.2 Règles d'architecture

1. Le frontend ne reçoit jamais les clés MinIO, clés internes ou secrets de base de données.
2. Les fichiers transitent directement entre l'API et le stockage objet ; les opérations de traitement utilisent des fichiers temporaires isolés.
3. Go est le point d'entrée public unique. Le service Python et le service R ne sont pas exposés publiquement.
4. Les appels internes sont authentifiés par secret de service rotatif ou mécanisme équivalent.
5. Les contrats interservices sont documentés et versionnés.
6. Les tâches longues sont exécutées en arrière-plan avec état persistant en PostgreSQL.
7. Les timestamps sont stockés en UTC (`timestamptz`).
8. Les migrations sont versionnées et reproductibles.

### 3.3 Incohérences à résoudre avant extension

- Unifier le guide d'installation avec la topologie réellement utilisée.
- Clarifier la coexistence du répertoire historique `backend` et des services `backend-go` / `backend-python`.
- Vérifier le contrat entre le frontend et l'API, notamment les réponses d'erreur et les types.
- Vérifier que les routes d'audit, nettoyage et édition sont compilées et testées de bout en bout.
- Définir une seule source de vérité pour le schéma de métadonnées.
- Retirer ou documenter les dépendances inutilisées.

---

## 4. Modèle de données

PostgreSQL est la source de vérité des utilisateurs, fichiers, versions et opérations. Le stockage objet contient les octets des fichiers ; il ne remplace pas les enregistrements métier.

| Table | Rôle | Champs/contraintes essentiels |
|---|---|---|
| `users` | Comptes | id, email unique, password_hash, created_at |
| `files` | Identité logique d'un fichier | id, user_id, original_name, mime_type, size_bytes, current_version_id |
| `file_versions` | Original et dérivés immuables | file_id, version_number, object_key, sha256, size_bytes, source_version_id, operation_id |
| `metadata_documents` | Extraction structurée | version_id, schema_version, engine, engine_version, extracted_at, metadata JSONB |
| `metadata_fields` | Index facultatif des champs | version_id, group_name, tag_name, normalized_value, raw_value |
| `processing_jobs` | Tâches asynchrones | type, status, attempts, locked_until, next_run_at, error_code |
| `processing_events` | Journal des transitions | job_id, from_status, to_status, details, created_at |
| `transformations` | Édition/nettoyage | source_version_id, output_version_id, profile, changes JSONB |
| `audit_reports` | Résultats d'audit | version_id, ruleset_version, findings JSONB, limitations JSONB |
| `audit_logs` | Actions sensibles | user_id, action, target_id, timestamp, request_id |

### Contraintes

- Chaque fichier appartient à un seul utilisateur dans le MVP.
- Toute requête métier filtre par `user_id` côté serveur.
- `object_key` est unique et n'est jamais construit depuis un chemin utilisateur non validé.
- Le SHA-256 est calculé côté serveur après réception.
- L'original est une version immuable ; les dérivés référencent leur version source.
- Une suppression logique peut précéder la purge physique du stockage.
- Les métadonnées JSONB conservent les groupes, doublons et valeurs structurées renvoyés par le moteur.
- Les champs indexés servent à la recherche ; le document JSON complet reste la référence d'affichage.

---

## 5. Import, validation et stockage

### Flux MVP

1. Le client demande une session d'import à l'API authentifiée.
2. L'API vérifie les quotas et crée un enregistrement de fichier en état `Uploading`.
3. Le fichier est reçu avec une limite initiale de 100 Mio.
4. Le serveur détermine le type réel à partir du contenu, sans faire confiance à l'extension ou au MIME déclaré.
5. Le serveur calcule SHA-256 et écrit l'original dans MinIO sous une clé générée.
6. L'enregistrement passe à `Queued` pour extraction.
7. Le worker extrait les métadonnées, enregistre le résultat et passe le fichier à `Ready`.
8. En cas d'échec, l'état et un code d'erreur exploitable sont conservés ; l'original n'est pas perdu.

### Évolution gros fichiers

Pour dépasser 100 Mio, mettre en place un upload multipart direct vers un stockage S3 compatible via URLs pré-signées. Le navigateur ne doit pas faire transiter de gros fichiers par une fonction serverless ou une route frontend. La reprise après interruption, l'expiration des sessions et le nettoyage des uploads incomplets devront être testés avant d'augmenter la limite.

### États de fichier

`Uploading` → `Queued` → `Processing` → `Ready`

États alternatifs : `Failed`, `Quarantined`, `Deleted`.

Un fichier dont le type réel est incohérent, dont la signature est invalide ou dont le traitement dépasse les limites est refusé ou placé en quarantaine.

---

## 6. Moteur de métadonnées et éditeur

### Extraction

Le résultat doit conserver :
- Le groupe de métadonnées (EXIF, IPTC, XMP, QuickTime, PDF, etc.).
- Le nom exact du tag et sa valeur.
- Les doublons et occurrences multiples quand le moteur les expose.
- Les structures imbriquées.
- Les informations techniques distinctes des métadonnées descriptives.
- Les avertissements, erreurs et limites d'extraction.

Le schéma de sortie commun doit contenir au minimum :

```json
{
  "schema_version": "1.0",
  "file": {
    "mime_type": "image/jpeg",
    "size_bytes": 0,
    "sha256": "..."
  },
  "engine": {
    "name": "ExifTool",
    "version": "...",
    "executed_at": "..."
  },
  "metadata": {},
  "warnings": [],
  "unsupported_features": []
}
```

Ce schéma est illustratif ; il devra être validé et typé avant d'être considéré comme contrat API.

### Édition

- L'interface distingue les champs lisibles, modifiables et non modifiables.
- La compatibilité d'un tag dépend du format et du groupe ; le backend valide le couple format/tag.
- Les valeurs sont validées par type et longueur.
- Les champs inconnus ou non autorisés sont rejetés.
- L'édition produit une nouvelle version, sans écraser l'original.
- Le rapport conserve les valeurs avant/après et les tags effectivement écrits.
- Une relecture après écriture vérifie que la valeur attendue est présente.
- Les erreurs partielles sont présentées clairement ; aucune sauvegarde silencieuse.

### Nettoyage de confidentialité

Profils recommandés :
- **Conserver tout** : aucune suppression.
- **Retirer la géolocalisation** : suppression des champs GPS connus.
- **Nettoyage standard** : retrait des métadonnées non essentielles, avec préservation des éléments nécessaires au rendu lorsque supporté.
- **Nettoyage personnalisé** : liste explicite des groupes/tags à retirer.

Le nettoyage crée toujours une copie. Avant le téléchargement, MetaCraft affiche un rapport des champs supprimés et conservés. Les profils ne garantissent pas la suppression de toute information cachée dans tous les formats ; les limites par format doivent être visibles.

Les informations de provenance, signatures, C2PA et mentions de contenu généré ne doivent jamais être supprimées silencieusement. Toute suppression éventuelle doit être explicite, expliquée et confirmée.

---

## 7. Audit et analyse forensique prudente

MetaCraft propose un audit technique et de confidentialité, pas une certification d'authenticité.

### Familles de contrôles

| Domaine | Contrôles MVP | Interprétation |
|---|---|---|
| Dates | Dates divergentes ou impossibles à interpréter | Indicateur à examiner, pas preuve de manipulation |
| Géolocalisation | Présence de coordonnées GPS | Risque de confidentialité |
| Logiciels | Logiciel, encodeur ou producteur déclaré | Trace déclarative modifiable |
| Structure PDF | Marqueurs de révision/fin multiples | Peut être normal, nécessite contexte |
| Cohérence technique | Extension, MIME, signature et format détecté | Incohérence ou fichier mal identifié |
| Vidéo (V1) | Durée, pistes, codecs, dimensions, timestamps | Cohérence technique entre conteneur et flux |
| Intégrité | SHA-256 à l'ingestion et à chaque version | Détecte un changement d'octets après calcul |

### Format d'un finding

Chaque constat comprend :
- `code` stable ;
- `severity` : info, privacy, review, warning ou critical ;
- titre et explication en langage clair ;
- preuve observée (valeur/champ/offset lorsque pertinent) ;
- règle et version du ruleset ;
- limites et faux positifs possibles ;
- recommandation de vérification.

Le rapport doit séparer clairement :
1. observations directes ;
2. incohérences calculées ;
3. hypothèses à vérifier ;
4. éléments impossibles à conclure.

Aucun score global de « fichier authentique » ne sera affiché dans le MVP. Un score de risque éventuel devra être explicable et ne pourra pas être interprété comme une probabilité de fraude.

---

## 8. Traitements asynchrones et analyse par lot

Les opérations d'extraction, audit, nettoyage, génération de dérivés et analyse de lots sont susceptibles de prendre du temps. Elles doivent être représentées par des jobs persistés en base.

### Cycle de job

1. Réservation atomique avec verrouillage de ligne PostgreSQL (`FOR UPDATE SKIP LOCKED`).
2. Passage à `Processing`, avec `locked_by` et `locked_until`.
3. Contrôle du propriétaire, du statut du fichier et des limites de ressources.
4. Exécution dans un répertoire temporaire isolé.
5. Écriture du résultat ou de la nouvelle version.
6. Enregistrement de l'événement et passage à `Succeeded` ou `Failed`.
7. Nettoyage garanti des fichiers temporaires.

États : `Queued`, `Processing`, `Succeeded`, `Failed`, `Cancelled`, `Retrying`.

Les tâches doivent être idempotentes : une reprise ne doit ni créer plusieurs copies ni écraser un résultat déjà validé. Les erreurs temporaires peuvent être réessayées avec backoff ; les erreurs de format ou de validation sont permanentes.

### Analyse par lot

- Sélection de fichiers appartenant à l'utilisateur courant.
- Statistiques de formats, tailles, dates et présence de GPS.
- Résumé des champs communs et des divergences.
- Export CSV/JSON des résultats.
- Pas de fusion de données de différents utilisateurs.
- Limite de taille du lot et de concurrence configurable.

Le service R existant est conservé uniquement pour les calculs statistiques qui justifient réellement son usage. Les règles de sécurité et d'accès restent dans l'API Go.

---

## 9. Interface et expérience utilisateur

Navigation cible :
1. **Workspace** : vue d'ensemble des fichiers récents, tâches et alertes.
2. **Importer** : dépôt, validation et progression.
3. **Bibliothèque** : recherche, filtres, tri et sélection multiple.
4. **Détail du fichier** : aperçu, propriétés techniques et métadonnées.
5. **Éditeur** : modification contrôlée avec aperçu avant/après.
6. **Audit** : constats, preuves, niveaux de sévérité et limites.
7. **Historique** : versions, opérations et téléchargements.
8. **Analyse par lot** : statistiques et exports.
9. **Paramètres** : profil, confidentialité, stockage et sécurité.

### Détail fichier

Onglets recommandés :
- Overview ;
- Metadata ;
- Technical ;
- Audit ;
- Versions ;
- Activity.

### Principes UX

- Thèmes sombre et clair cohérents avec l'identité visuelle existante.
- Recherche instantanée par nom de tag et valeur.
- Groupes EXIF/XMP/IPTC/QuickTime/PDF repliables.
- Diff visuel avant/après pour chaque transformation.
- Badges de statut sobres et cohérents.
- Affichage explicite des formats partiellement pris en charge.
- Navigation clavier, contraste WCAG AA et libellés accessibles.
- Aucun état fictif : les KPI proviennent de requêtes réelles.
- Les tâches longues affichent progression, état et possibilité d'annulation lorsque techniquement possible.

---

## 10. Sécurité, confidentialité et conservation

### Sécurité

- HTTPS obligatoire en production.
- JWT avec durée de vie courte pour l'access token et mécanisme de renouvellement protégé.
- Vérification du propriétaire sur chaque endpoint fichier.
- Secret interne distinct pour les appels Go → Python/R, avec rotation.
- Secrets uniquement dans l'environnement serveur ou un gestionnaire de secrets.
- CORS limité aux origines autorisées.
- Rate limiting par utilisateur et IP.
- Limites de taille, de durée CPU, de mémoire et de concurrence.
- ExifTool/FFmpeg exécutés sans shell, avec arguments séparés et timeout.
- Fichiers temporaires dans un répertoire isolé, permissions minimales et suppression garantie.
- Vérification du type réel et du SHA-256.
- Journalisation sans contenu sensible ni secret.
- Tests automatiques d'accès croisé entre utilisateurs.

### Confidentialité

- Les fichiers sont privés par défaut.
- Les URLs de téléchargement sont pré-signées, courtes et générées à la demande.
- Les métadonnées GPS sont signalées ; elles ne sont jamais exposées publiquement.
- Les originaux ne sont pas envoyés à un service IA externe dans le MVP.
- Toute intégration IA ultérieure exige un réglage explicite, un fournisseur identifié et une politique de conservation documentée.
- Export et suppression des données utilisateur.
- Région d'hébergement européenne privilégiée lorsque disponible et compatible avec les besoins.

### Conservation par défaut proposée

- Originaux : conservés jusqu'à suppression par l'utilisateur.
- Versions dérivées : conservées tant qu'elles sont rattachées à un fichier ; politique de purge configurable.
- Rapports et historique : 12 mois par défaut, à confirmer selon les besoins du produit.
- Logs techniques : 30 à 90 jours selon coût et obligations.
- Suppression : retrait logique, puis purge du stockage et des index après délai documenté.

Ces durées sont des valeurs de conception à valider, pas une politique déjà déployée.

---

## 11. API cible

L'API actuelle utilise le préfixe `/api`. La cible recommandée est `/api/v1`, à introduire par migration documentée plutôt que par rupture silencieuse.

| Domaine | Endpoints cibles | Description |
|---|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | Session utilisateur |
| Fichiers | `POST /files`, `GET /files`, `GET /files/{id}`, `DELETE /files/{id}` | Ingestion et bibliothèque |
| Métadonnées | `GET /files/{id}/metadata`, `PATCH /files/{id}/metadata` | Lecture et édition non destructive |
| Audit | `POST /files/{id}/audits`, `GET /audits/{id}` | Lancer et consulter un audit |
| Nettoyage | `POST /files/{id}/cleaning-jobs` | Créer une copie nettoyée |
| Versions | `GET /files/{id}/versions`, `GET /versions/{id}/download` | Historique et téléchargement |
| Jobs | `GET /jobs/{id}`, `POST /jobs/{id}/cancel`, `POST /jobs/{id}/retry` | Suivi des traitements |
| Batch | `POST /batch-analyses`, `GET /batch-analyses/{id}` | Analyse par lot |
| Santé | `GET /health`, `GET /ready` | Santé et disponibilité |

Conventions :
- Authentification obligatoire sauf santé publique.
- Pagination par curseur pour les listes volumineuses.
- Erreurs JSON avec code stable, message lisible et request_id.
- Toute opération longue répond `202 Accepted` avec un job_id.
- Les créations de transformation acceptent une clé d'idempotence.
- Les réponses n'exposent jamais object_key interne, secrets ou chemins temporaires.
- OpenAPI est publié et sert de contrat pour les types frontend.

---

## 12. Roadmap par jalons

Estimation indicative pour un développeur expérimenté à temps plein ; elle doit être recalée après audit de compilation, tests et déploiement. Les dépendances d'infrastructure peuvent allonger le calendrier.

| Phase | Durée indicative | Livrable |
|---|---:|---|
| 0 — Stabilisation | 1 semaine | Audit du dépôt, architecture de référence, documentation et configuration alignées |
| 1 — Socle fichiers | 1 à 2 semaines | Upload fiable, validation MIME/signature, SHA-256, autorisations, stockage |
| 2 — Metadata Core | 2 semaines | Schéma unifié, extraction par format, tests de corpus |
| 3 — Éditeur non destructif | 1 à 2 semaines | Versions immuables, whitelist par format, diff avant/après |
| 4 — Privacy & Audit | 1 à 2 semaines | Profils de nettoyage, findings documentés, rapports |
| 5 — Jobs & Batch | 1 semaine | File PostgreSQL, reprise, analyse par lot |
| 6 — UX & sécurité | 1 à 2 semaines | Bibliothèque, détail, historique, tests d'isolation, accessibilité |
| 7 — Préproduction | 1 semaine | Déploiement staging, monitoring, sauvegarde/restauration, tests de charge |

Le MVP cible est atteint lorsque les portes d'acceptation de la section 13 passent. Les fonctions avancées (RAW étendu, forensic avancé, IA, traitement multi-Go) restent en V1/V2.

---

## 13. Critères d'acceptation, risques et décisions

### Critères d'acceptation MVP

| Domaine | Test | Seuil de réussite |
|---|---|---|
| Isolation | Utilisateur A tente de lire, modifier ou supprimer un fichier de B | 100 % des accès refusés |
| Original immuable | Éditer ou nettoyer un fichier | SHA-256 de l'original inchangé |
| Édition | Modifier un champ autorisé puis relire le dérivé | Valeur relue identique à la valeur demandée |
| Whitelist | Envoyer un tag non autorisé | Requête rejetée sans changement de fichier |
| Compatibilité | Corpus de référence par format | Résultats attendus documentés ; aucune réussite silencieuse |
| Nettoyage | Créer une copie nettoyée | Nouvelle version, original intact, rapport des champs restants |
| Audit | Fichier contenant GPS et dates divergentes | Findings attendus, sans conclusion d'authenticité |
| Intégrité | Modifier les octets après ingestion | SHA-256 différent détecté |
| Idempotence | Rejouer le même job de transformation | Une seule version dérivée publiée |
| Résilience | Arrêter un worker pendant un traitement | Job repris ou marqué en échec explicite ; aucun original perdu |
| Upload | Dépasser la limite configurée | Refus propre, sans objet orphelin |
| Temporaires | Succès et échec d'analyse | Aucun fichier temporaire résiduel |
| API | Réponses d'erreur et documentation OpenAPI | Contrat stable et tests automatisés |
| Déploiement | Déployer staging depuis une configuration vierge | Services prêts et health checks verts |

### Risques principaux

| Risque | Impact | Parade |
|---|---|---|
| Architectures/documentations divergentes | Déploiement fragile | Source de vérité unique, matrice d'environnement |
| Tags différents selon format | Édition partielle ou corrompue | Matrice format/tag, tests de corpus, copie non destructive |
| Fichiers malformés ou hostiles | Crash ou consommation excessive | Sandboxing, timeouts, quotas, validation |
| Métadonnées incomplètes | Faux sentiment d'exhaustivité | Warnings et limites explicites |
| Faux positifs d'audit | Mauvaise interprétation | Preuves observées, règles versionnées, pas de score opaque |
| Gros fichiers | Mémoire et latence | Streaming/multipart et workers dédiés |
| Défaillance du stockage | Perte d'accès aux fichiers | Sauvegarde, vérification d'intégrité et procédure de restauration |

### Décisions par défaut

| Décision | Valeur recommandée |
|---|---|
| Architecture | Go API + Python metadata engine + PostgreSQL + MinIO |
| Source de vérité | PostgreSQL pour les états ; stockage objet pour les octets |
| Original | Immuable |
| Édition | Nouvelle version par défaut |
| Nettoyage | Copie distincte, profil visible |
| Audit | Heuristique explicable, jamais certification |
| Moteur principal | ExifTool ; FFprobe pour la vidéo |
| Traitements longs | Jobs persistés en PostgreSQL |
| Auth | JWT existant, durées et rotation à durcir |
| Hébergement | Europe lorsque disponible |
| Limite upload MVP | 100 Mio jusqu'à validation d'un flux multipart |
| IA | Hors MVP ; aucune transmission de fichier sans consentement |
| Interface | Web responsive, thèmes clair et sombre |

---

## Annexe A — État observé dans le dépôt étudié

Cette annexe est un instantané de la branche `feat/metacraft-metadata-suite`, pas une certification de fonctionnement.

- Frontend : React, Vite, TypeScript ; navigation protégée et page `/metadata/:fileId`.
- API : Go/Gin, authentification JWT, routes fichiers, métadonnées, audit et nettoyage.
- Base : PostgreSQL ; tables observées `users`, `files`, `revoked_tokens`.
- Stockage : MinIO ; objets nommés à partir de l'identifiant utilisateur et d'un UUID.
- Python : FastAPI, ExifTool, Pillow, Mutagen, pypdf et client MinIO.
- R : service prévu pour l'analyse par lot.
- Docker Compose : PostgreSQL, MinIO, Go, Python, R et Nginx.
- Limite d'upload dans le handler Go : 100 Mio.
- Le moteur d'audit actuel inclut notamment divergence de dates, présence GPS, traces de logiciel et marqueurs EOF PDF multiples.
- Le nettoyage actuel crée une copie séparée et tente de conserver orientation et profil ICC lorsque supporté.
- Le backend d'édition actuel appelle ExifTool avec une liste blanche, mais l'endpoint Python consulté réécrit encore le même object key. La migration vers les versions immuables est donc une priorité avant une mise en production de l'éditeur.
- La page frontend consultée propose édition, audit et nettoyage ; les parcours complets doivent être vérifiés en environnement réel.
- Les builds, tests d'intégration, tests de sécurité et déploiements n'ont pas été validés dans le cadre de la rédaction de ce document.

## Annexe B — Définition du MVP terminé

Le MVP MetaCraft est terminé uniquement lorsque :
1. Un utilisateur peut importer un fichier pris en charge et retrouver son original.
2. Les métadonnées sont extraites avec provenance et limites explicites.
3. Il peut modifier les champs autorisés sans altérer l'original.
4. Il peut créer une copie nettoyée et comprendre ce qui a été retiré.
5. Il peut exécuter un audit et distinguer observation, risque et hypothèse.
6. Il peut comparer les versions et télécharger chacune d'elles.
7. L'isolation entre utilisateurs, l'intégrité, les erreurs et la reprise des jobs sont testées.
8. Le déploiement staging est reproductible et monitoré.
