# Lot 4 — Statistiques : lisibilité, carte, export et comparaison

Date : 2026-12-15
Origine : recette complète (points 14 à 18). Page Statistiques observée avec 265 visites sur 91 origines.

## Problèmes constatés

1. Le classement liste les 91 origines d'un bloc : il repousse l'évolution et la carte à plusieurs écrans de distance.
2. L'axe de l'évolution affiche des horodatages ISO bruts (`2026-12-14T10:00:00+01:00`), et la courbe relie les dernières heures d'un jour aux premières du lendemain comme si le temps était continu.
3. La carte n'a ni légende, ni infobulle, et les DOM-TOM et pays étrangers n'y figurent pas (la console signalait `971, 973, 974, 976, NL, DE, AUTRE, BE, LU, MC, PT` sans tracé).
4. Sur mobile, les libellés du classement sont tronqués (« Alpes-Maritim… »).
5. Aucun export des données, aucune comparaison avec l'édition précédente.

## Conception

### 1. Classement : top 10 repliable
- Les 10 premières lignes sont visibles ; les suivantes portent la classe `bar-row--extra` et sont masquées.
- Un bouton « Voir tout (N) » apparaît seulement s'il y a plus de 10 origines ; il bascule en « Réduire ». Le comportement est dans `stats.js` ; sans JavaScript, tout reste visible (le masquage est ajouté par le script, pas par le CSS seul).

### 2. Évolution lisible
- Graphique en **barres** (comptes discrets par heure) au lieu d'une courbe : plus de liaison trompeuse entre deux jours.
- Étiquettes formatées côté client avec `Intl.DateTimeFormat("fr-FR")` : « lun. 15 · 14 h ». L'infobulle donne la date complète et le nombre.
- Axe Y limité aux entiers (`precision: 0`) ; nombre d'étiquettes X limité automatiquement.

### 3. Carte
- **Légende** sous la carte : dégradé de la couleur « faible » à « forte » avec les bornes `1` et `max`, plus une pastille « aucune visite ».
- **Infobulle** : un élément `<title>` par département (« 37 — Indre-et-Loire : 6 »), natif et accessible.
- **Hors carte** : les origines sans tracé (DOM-TOM, pays étrangers, « Autre pays ») sont listées sous la carte avec leur nombre : « Hors carte : 971 — Guadeloupe (2) · DE — Allemagne (2) … ». L'avertissement console disparaît.

### 4. Mobile
Sous 540 px, chaque ligne du classement passe sur deux niveaux : libellé complet sur la première ligne, barre et nombre sur la seconde.

### 5. Export CSV
- Route `f/<slug>/stats/export/` (organisateur), paramètres `edition` (obligatoire, id d'une édition du festival, sinon 404) et `jeu` = `origines` (défaut) ou `heures`.
- `origines` : colonnes `code;origine;type;nombre;part_pourcentage` triées par nombre décroissant.
- `heures` : `heure_locale;nombre`, heure au format `AAAA-MM-JJ HH:00` en heure locale.
- Format pensé pour Excel en français : séparateur `;`, UTF-8 avec BOM, fin de ligne CRLF.
- Nom de fichier : `<slug-festival>_<slug-edition>_<jeu>.csv`.
- Deux liens « Exporter le classement (CSV) » et « Exporter l'évolution (CSV) » sous les cartes de chiffres clés.

### 6. Comparaison avec l'édition précédente
- `stats.get_comparison(edition)` : édition précédente = la plus récente du même festival qui a commencé avant celle-ci **et** contient au moins une visite. Renvoie `None` s'il n'y en a pas ; sinon `previous_nom`, `previous_total`, `difference`, `pourcentage` (`None` si le total précédent est 0, ce qui est exclu par le critère).
- Affichage sous la carte « Visiteurs » : « ▲ +12 % vs Édition 2025 (230) » (▲ / ▼ / « = »). Le script recalcule ce texte à chaque rafraîchissement des données (30 s) avec les attributs `data-previous-total` et `data-previous-nom`.
- L'écart n'est qu'indicatif : l'édition en cours peut être incomplète, ce que le libellé « vs … (N) » laisse voir.

## Hors périmètre
Rafraîchissement automatique du classement (il reste figé jusqu'au rechargement, comme aujourd'hui), filtres par jour, graphiques par groupe d'origine, impression PDF.

## Tests
- `get_comparison` : aucune édition précédente → `None` ; précédente sans visite ignorée ; calcul de l'écart et du pourcentage (hausse, baisse, égalité).
- Page : lignes `bar-row--extra` à partir de la 11ᵉ et bouton « Voir tout (N) » seulement au-delà de 10 ; ligne de comparaison et attributs de données ; liens d'export.
- Export : contenu des deux jeux, BOM, séparateur, en-têtes de réponse (`Content-Type`, `Content-Disposition`), refus au bénévole, 404 pour l'édition d'un autre festival, 404 sans paramètre `edition`, jeu inconnu → 400.
- Navigateur : top 10 et bascule, axe lisible, légende, infobulle, liste hors carte, libellés complets sur mobile, thèmes clair et sombre.
