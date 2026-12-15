# Lot 3 — Écran d'enregistrement : compteur, confirmation fixe, en-tête allégé

Date : 2026-12-15
Origine : recette complète (points 11 à 13) — l'écran utilisé sur le terrain par les bénévoles, surtout sur téléphone.

## Problèmes constatés

1. Aucun total n'est affiché : le bénévole ne sait pas combien de visiteurs il a enregistrés, ni où en est le festival.
2. Le message « … enregistré ✓ » est inséré dans le flux de la page : il pousse les boutons vers le bas quand il apparaît, puis les remonte quand il disparaît 5 s plus tard. En enchaînant les enregistrements, un tap peut tomber sur le mauvais bouton.
3. L'en-tête occupe beaucoup de place sur mobile (grand titre sur 2 lignes) et n'indique pas l'édition en cours.
4. L'organisateur n'a aucun lien vers les statistiques depuis cet écran.
5. Après « Autre pays », la confirmation dit « Autre pays enregistré ✓ » sans rappeler la précision saisie.

## Conception

### Compteur
- Deux nombres, pour l'édition en cours et la journée locale du jour :
  - `today_total` : visites enregistrées aujourd'hui par tous les bénévoles ;
  - `my_total` : visites enregistrées aujourd'hui par l'utilisateur connecté.
- Calcul dans `selectors.get_register_counters(edition, user)`.
- Affichage : une ligne « Aujourd'hui **128** · Vous **37** » sous le titre (`#counters`, `aria-live="polite"`).
- Les réponses JSON de `visit_create` et `visit_cancel` ajoutent la clé `counters` (les clés existantes `id`, `ids`, `origin_nom`, `deleted` sont conservées). Le client remplace les valeurs affichées par celles du serveur, ce qui reflète aussi les autres bénévoles.
- Annulation groupée : le client envoie une requête par visite ; les compteurs ne font que baisser, donc il retient le minimum de chaque valeur reçue.

### Confirmation et erreur en bandeau fixe
- `.confirmation` et `.error-message` passent en `position: fixed` au bas de l'écran (marges latérales, `z-index` au-dessus du contenu, largeur maximale sur grand écran) : plus aucun décalage de la mise en page. Le bouton « Annuler » reste à portée de pouce.
- `role="status"` sur la confirmation, `role="alert"` sur l'erreur.
- Durée d'affichage inchangée (5 s pour la confirmation, 4 s pour l'erreur).
- La confirmation après « Autre pays » devient « Autre pays (Japon) enregistré ✓ ».

### En-tête compact
- Le nom du festival passe en titre plus petit (`.register-header`), suivi d'une ligne discrète : nom de l'édition et dates (« Édition 2026 · 14 – 20 déc. 2026 »).
- Les organisateurs voient un lien « Statistiques → » sur cette ligne ; les bénévoles non.

## Hors périmètre
Mode hors-ligne / file d'attente d'enregistrements, historique détaillé des visites, objectifs par jour.

## Tests
- `get_register_counters` : ne compte que l'édition et le jour donnés, `my_total` ne compte que l'utilisateur.
- `register` : le contexte et la page contiennent les compteurs, le nom d'édition et les dates ; lien « Statistiques » pour l'organisateur seulement.
- `visit_create` et `visit_cancel` : la réponse contient `counters` cohérents avec la base ; les clés existantes sont inchangées.
- Navigateur : bandeau fixe (aucun décalage des boutons mesuré avec `getBoundingClientRect`), compteurs mis à jour après un enregistrement de groupe puis une annulation, confirmation « Autre pays (Japon) ».
