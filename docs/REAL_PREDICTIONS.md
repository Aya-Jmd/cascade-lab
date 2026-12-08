# Prévisions réelles : préparer, prévoir, vérifier

Cette fonction collecte les métadonnées Polymarket et, en option, les publications X/Twitter (`twitter/web/search-timeline`), les journaux et newsletters RSS publiques (`--news`), la recherche web Tavily/Exa (`--web`) et le carnet CLOB par **SandBase**, fait travailler les 10 rôles cognitifs SWARM (températures échelonnées `0.25–0.70`, contrôle → brainstorm → débat contradictoire → re-brainstorm → arbitrage juge, avec support optionnel `--model-roster` multi-fournisseurs) par **SandBase** ou **Antinuous**, puis conserve leurs décisions et leurs citations dans **Relate**. Le graphe visuel est notre interface (vue **Prediction logic** par pari et graphe de lot `audit.rl`) ; il ne nécessite pas une installation de Neo4j Bloom. Aucun pari ni achat de crédits n'est effectué.

Les résultats de l'exécution du lot réel du 8 décembre 2026 (20 marchés ouverts scellés) sont documentés dans [`docs/PREDICTIONS_DEC8.md`](PREDICTIONS_DEC8.md).

## Lancer

Depuis le dossier du projet, lancer `./start.ps1 -Port 5174`, puis ouvrir [Cascade Lab](http://127.0.0.1:5174/).

1. Dans **Connections**, connecter **SandBase** (`SANDBASE_API_KEY` ou `.secrets/sandbase-api-key.txt`, modèle gratuit `deepseek/deepseek-v4.1-flash:free` par défaut ou autre modèle du catalogue) ou **Antinuous** par son écran officiel.
2. Dans **Prévisions réelles**, vérifier la configuration SandBase (la clé reste côté serveur et n'est jamais renvoyée par l'API de statut ni placée dans les exports).
3. Vérifier le quota gratuit dans SandBase Console, puis fixer un plafond local d'appels (jusqu'à 100/jour UTC). Le plafond compte aussi les appels échoués et survit aux redémarrages.
4. Choisir la fenêtre **aujourd'hui après 16h → demain 16h (Paris)** (`--rolling16`) ou une date Paris, activer en option la capture X/Twitter (`--x`) pour enrichir les nœuds `SocialPost`, puis préparer la sélection (15 à 20 marchés, ou tous les admissibles).
5. Lire le nombre d'appels et l'empreinte du protocole. Un marché utilise normalement **41 appels IA** : dix décisions témoins, trois tours de dix décisions en réseau et un juge.
6. Choisir le scellement local Ed25519 (`--local-only`) ou autoriser explicitement les empreintes publiques Sigstore Rekor (`--publish-hash`), puis lancer le lot.
7. Consulter ensuite le graphe Relate de lot (`audit.rl`) et la vue **Prediction logic** (`Market + Seeds -> Control / Rounds -> Judge -> Outcome`) pour chaque pari.

SandBase documente 100 appels de données admissibles gratuits par organisation et par jour UTC, puis une facturation à l'appel. Vérifier les conditions actuelles dans [la documentation officielle du connecteur](https://www.sandbase.ai/apis/polymarket/markets). La liste et les métadonnées sont les seuls appels de ce connecteur ; ni commentaires sociaux, ni carnet d'ordres payant ne sont demandés. Le contexte du modèle contient donc les règles, le prix et les métadonnées capturées, sans prétendre disposer d'une recherche d'actualité exhaustive.

## Les preuves conservées

```text
PREDICTIONS/AAAA-MM-JJ/
  selection.json                 # candidats, sélection et requêtes de données
  protocol/                      # protocole signé et reçu public
  batch.json                     # progression ; sélection contrôlée contre le protocole
  audit.rl                       # Forecast -> PublicTimestamp, puis ObservedOutcome
  <identifiant-du-marche>/
    snapshot.json                # réponse SandBase figée, règles, prix, heure UTC
    decisions.json               # décisions et citations
    antinuous.json               # réponses du fournisseur
    run.rl                      # graphe Relate réel
    predictions.json, proof.json # export canonique et signature
    rekor.json                   # reçu de l'horodatage indépendant
    forecast/                   # synthèse signée, dérivée des décisions originales
    graph.svg                   # illustration des liens réellement enregistrés
    README.md                   # choix, probabilités, votes et dates
    outcome.json                # ajouté seulement après résolution officielle
  checks/<date-heure>/report.json
  results.json                  # dernier contrôle
```

La synthèse affiche séparément **dix rôles témoins** et **dix rôles au dernier tour en réseau**. Les trois tours ne sont pas additionnés pour gonfler le nombre d'agents d'accord. Le vote YES signifie une probabilité YES au moins égale à 50 %. La prévision principale est celle du juge, déclarée avant les résultats.

L'ordre vérifié est : **protocole horodaté → capture SandBase → prévision complète horodatée → fin prévue du marché**. La signature détecte une modification ; le reçu indépendant prouve qu'une empreinte était enregistrée à cette date. Le fichier `.rl` et le registre locaux restent des données locales modifiables : leur nom ou leur date de fichier ne constituent pas une preuve externe. Le contrôle recalcule l'export depuis le graphe et le compare à la prévision signée.

Les flèches du SVG vont de la source citée vers son lecteur. Elles représentent des citations déclarées, pas une preuve causale de changement d'avis. Sans commentaires demandés, aucun commentaire social ne sera inventé pour remplir le graphe.

## Vérifier les résultats

Cliquer **Vérifier les résultats**, ou lancer depuis le projet :

```powershell
.\.venv\Scripts\python.exe -m cascade.cli predictions-check 2026-12-08_1600-to-2026-12-09_1600 --source auto
```

Adapter l'identifiant ou la date au lot existant. Avec `--source auto` (défaut dans l'interface et la CLI), la commande utilise SandBase s'il reste du quota local et bascule sinon vers l'API publique Polymarket Gamma en lecture seule (`--source gamma` pour forcer Gamma sans clé SandBase, `--source sandbase` pour exiger SandBase). Elle ne lance aucune prévision ni aucun appel Antinuous. Une fermeture seule ou un prix proche de 100 % ne suffisent pas : il faut une réponse de marché fermée, binaire et explicitement résolue. Les réponses finales sont capturées avant l'écriture des résultats dans le graphe. Les signatures et dates doivent passer avant toute évaluation.

Le rapport conserve les cas sans prévision, les résolutions en attente et les erreurs de vérification. Il donne les choix corrects et le **score de Brier**, `(probabilité YES - résultat 0 ou 1)²`, dont une valeur plus petite est meilleure. Le prix du marché capturé sert de comparaison. Les réponses API et leurs condensats fournissent une trace d'observation ; ils ne sont pas une attestation signée de Polymarket.

**Une fin prévue ne garantit pas une résolution officielle ce jour-là.** Pour certains sports, `endDate` est l'heure de début. Le filtre refuse les matchs déjà commencés et impose une marge de quatre heures avant le jour suivant ; cette hypothèse ne remplace pas la lecture des règles ou la confirmation du résultat réel. Un report ou une contestation reste en attente. Un horodatage avant la clôture prévue ne prouve pas, à lui seul, que le résultat réel était encore inconnu. L'évaluation prospective stricte requiert aussi une preuve de l'heure effective de l'événement, décrite dans [le protocole d'évaluation](EVALUATION.md).

Vingt contrats peuvent dépendre de beaucoup moins de vingt événements. Ce lot permet de mesurer ce qui s'est passé ; il ne démontre pas encore une précision générale, une rentabilité ou un avantage sur le marché. Le gain de précision reste à mesurer sur des événements futurs distincts.

Les dossiers `PREDICTIONS/`, les caches et les clés restent ignorés par Git. Une publication de leurs données exige une revue séparée. L'automatisation locale du 8 décembre à 23 h 55 dépend de la disponibilité de cet ordinateur, de Codex et des accès locaux ; elle ne remplace pas une exécution serveur garantie.
