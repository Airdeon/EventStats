# Lot 3 — Écran d'enregistrement : plan d'implémentation

> Spec : `docs/superpowers/specs/2026-12-15-ecran-enregistrement-design.md`
> Commande de test : `.venv/Scripts/python.exe -m pytest -q`.

## Tâche 1 — Sélecteur des compteurs

**Fichiers** : `checkin/selectors.py`, `checkin/tests/test_selectors.py`.

- [ ] **Tests** : avec deux éditions, deux utilisateurs et des visites d'hier (horodatage modifié par `update`), `get_register_counters(edition, user)` renvoie `{"today_total": N, "my_total": M}` en ne comptant que l'édition donnée et que la journée locale du jour ; aucun résultat → `0` et `0`.
- [ ] **Implémentation** : filtre `horodatage__date=timezone.localdate()` sur `Visit`.
- [ ] **Commit** : `feat: ajoute le calcul des compteurs de la journée pour l'écran d'enregistrement`.

## Tâche 2 — Compteurs dans la vue et dans l'API

**Fichiers** : `checkin/views.py`, `checkin/tests/test_views.py` (page), `checkin/tests/test_views_visit_api.py` (API).

- [ ] **Tests** :
  - `GET register` : la page contient `id="counters"`, les valeurs `today_total` / `my_total` attendues, le nom de l'édition et ses dates.
  - Lien vers les statistiques présent pour un organisateur, absent pour un bénévole.
  - `POST visit_create` (simple et `count=3`) : `response.json()["counters"]` égal au calcul base ; `id`, `ids`, `origin_nom` inchangés.
  - `POST visit_cancel` : `counters` renvoyé, valeurs diminuées.
- [ ] **Implémentation** : appeler `get_register_counters` dans `register`, `visit_create`, `visit_cancel` (dans ce dernier, avec l'édition de la visite supprimée).
- [ ] **Commit** : `feat: expose les compteurs de la journée sur l'écran et dans les réponses de l'API`.

## Tâche 3 — Gabarit, styles et script

**Fichiers** : `checkin/templates/checkin/register.html`, `checkin/static/checkin/css/base.css`, `checkin/static/checkin/js/register.js`.

- [ ] **Gabarit** : bloc `.register-header` (titre réduit, ligne édition + dates, lien Statistiques pour l'organisateur), `#counters` avec deux `<strong>` (`#counter-today`, `#counter-mine`), `role="status"` / `role="alert"` sur les bandeaux.
- [ ] **CSS** : `.confirmation` et `.error-message` en `position: fixed`, bas de l'écran, `max-width: 640px`, centrés ; `body` avec un `padding-bottom` sur cet écran pour que le dernier bouton reste accessible ; `.register-header`, `.counters` compacts.
- [ ] **JS** :
  - `updateCounters(counters)` met à jour les deux nombres ;
  - appelé après la création (valeurs du serveur) et après l'annulation (minimum des réponses) ;
  - `showConfirmation` reçoit la précision et affiche « Autre pays (Japon) enregistré ✓ ».
- [ ] **Vérification navigateur** (base de recette, mobile 390×844) : enregistrer 1 visite, un groupe de 4, annuler ; vérifier compteurs, absence de décalage des boutons (position `top` du premier bouton identique avant/pendant/après la confirmation), bandeau lisible en thèmes clair et sombre.
- [ ] **Commit** : `feat: confirmation en bandeau fixe, compteur de la journée et en-tête compact sur l'écran d'enregistrement`.

## Tâche 4 — Clôture

- [ ] Suite complète verte, captures de contrôle, mise à jour du README (compteurs).
- [ ] **Commit** : `docs: documente le compteur de l'écran d'enregistrement`.
