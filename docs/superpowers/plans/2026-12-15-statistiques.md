# Lot 4 — Statistiques : plan d'implémentation

> Spec : `docs/superpowers/specs/2026-12-15-statistiques-design.md`
> Méthode : test qui échoue → implémentation minimale → suite verte → commit. Commande : `.venv/Scripts/python.exe -m pytest -q`.

## Tâche 1 — Comparaison avec l'édition précédente (serveur)

**Fichiers** : `checkin/stats.py`, `checkin/views.py` (`stats`, `stats_data`), `checkin/templates/checkin/stats.html`, `checkin/tests/test_stats.py`, `checkin/tests/test_views_stats.py`, `checkin/tests/test_views_stats_api.py`.

- [ ] **Tests** : `get_comparison` (aucune précédente → `None` ; précédente vide ignorée au profit de la précédente non vide ; hausse +50 %, baisse −25 %, égalité) ; page : texte « vs Édition 2025 (N) » et attributs `data-previous-total` / `data-previous-nom` ; absence de texte sans précédente ; `stats_data` expose `comparison`.
- [ ] **Implémentation** : fonction pure `get_comparison(edition)` ; contexte et JSON ; bloc `.kpi-compare` sous « Visiteurs ».
- [ ] **Commit** : `feat: compare les visiteurs à l'édition précédente`.

## Tâche 2 — Export CSV

**Fichiers** : `checkin/stats.py` (`rows_for_origins_csv`, `rows_for_hours_csv`), `checkin/views.py` (`stats_export`), `checkin/urls.py`, `checkin/templates/checkin/stats.html`, `checkin/tests/test_views_stats_export.py` (nouveau).

- [ ] **Tests** : voir la spec (contenu, BOM, séparateur `;`, en-têtes, bénévole refusé, 404 autre festival / sans `edition`, `jeu` inconnu → 400).
- [ ] **Implémentation** : `csv.writer(response, delimiter=";")` sur une `HttpResponse` UTF-8 préfixée de `﻿`, `lineterminator="\r\n"` ; nom de fichier avec `slugify`.
- [ ] **Commit** : `feat: ajoute l'export CSV du classement et de l'évolution horaire`.

## Tâche 3 — Classement : top 10 et libellés mobiles

**Fichiers** : `checkin/templates/checkin/stats.html`, `checkin/static/checkin/css/base.css`, `checkin/static/checkin/js/stats.js`, `checkin/tests/test_views_stats.py`.

- [ ] **Tests** : avec 12 origines → 2 lignes `bar-row--extra` et « Voir tout (12) » ; avec 10 → ni classe ni bouton.
- [ ] **Implémentation** : classe sur les lignes `forloop.counter > 10`, bouton `#ranking-toggle`, script qui masque les lignes `--extra` au chargement puis bascule ; CSS mobile en deux niveaux.
- [ ] **Commit** : `feat: replie le classement sur les 10 premières origines et adapte ses libellés au mobile`.

## Tâche 4 — Évolution lisible

**Fichiers** : `checkin/static/checkin/js/stats.js`.

- [ ] **Implémentation** : graphique `bar`, étiquettes `Intl.DateTimeFormat("fr-FR", { weekday: "short", day: "numeric", hour: "2-digit" })`, infobulle (callbacks `title`), axe Y entier ; reprise du thème et du rafraîchissement existants.
- [ ] **Vérification navigateur** (captures bureau et mobile, thèmes clair et sombre).
- [ ] **Commit** : `feat: rend le graphique d'évolution lisible (barres, étiquettes en français)`.

## Tâche 5 — Carte : légende, infobulles, hors carte

**Fichiers** : `checkin/templates/checkin/stats.html`, `checkin/static/checkin/js/map.js`, `checkin/static/checkin/css/base.css`.

- [ ] **Implémentation** : conteneurs `#map-legend` et `#map-extra` ; `applyColors` pose un `<title>` par tracé, construit la légende (dégradé CSS à partir des variables `--color-map-low/high`), liste les origines sans tracé et supprime l'avertissement console.
- [ ] **Vérification navigateur** (légende, infobulle, liste hors carte, bascule de thème).
- [ ] **Commit** : `feat: ajoute légende, infobulles et liste « hors carte » à la carte de France`.

## Tâche 6 — Comparaison dynamique et clôture

**Fichiers** : `checkin/static/checkin/js/stats.js`, `README.md`.

- [ ] **Implémentation** : fonction `renderComparison(total)` appelée au chargement et dans `applyData`.
- [ ] Suite complète verte, parcours navigateur de bout en bout, README (export, comparaison).
- [ ] **Commit** : `docs: documente l'export et la comparaison des statistiques`.
