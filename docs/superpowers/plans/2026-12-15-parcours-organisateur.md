# Lot 2 — Parcours organisateur : plan d'implémentation

> Spec : `docs/superpowers/specs/2026-12-15-parcours-organisateur-design.md`
> Méthode : test qui échoue → implémentation minimale → suite verte → commit. Commande : `.venv/Scripts/python.exe -m pytest -q`.

## Tâche 1 — Statut d'édition et pastille

**Fichiers** : `checkin/models.py`, `checkin/templates/checkin/edition_list.html`, `checkin/static/checkin/css/base.css`, `checkin/tests/test_models.py`.

- [ ] **Tests** : `Edition.statut` vaut `"en_cours"` (aujourd'hui dans l'intervalle), `"a_venir"` (début demain), `"terminee"` (fin hier). La liste affiche « En cours », « À venir », « Terminée ».
- [ ] **Implémentation** : propriété `statut` (compare à `timezone.localdate()`), `.badge`, `.badge--en_cours`, `.badge--a_venir`, `.badge--terminee` (tokens existants).
- [ ] **Commit** : `feat: affiche le statut des éditions avec une pastille`.

## Tâche 2 — États vides avec action

**Fichiers** : `checkin/selectors.py` (`get_next_edition`), `checkin/views.py`, `checkin/templates/checkin/stats.html`, `checkin/templates/checkin/register.html`, tests (`test_views_stats.py`, `test_views.py`, `test_selectors.py`).

- [ ] **Tests** : statistiques sans édition → lien vers `edition_list` et texte « Créer une édition » ; enregistrement sans édition : organisateur voit « Gérer les éditions », bénévole voit « Prévenez un organisateur » et aucun lien ; avec une édition à venir, le message cite la date de début ; `get_next_edition` renvoie la plus proche à venir ou `None`.
- [ ] **Implémentation** : contexte `next_edition` dans `register`, blocs de gabarit conditionnels sur `request.membership.role`.
- [ ] **Commit** : `feat: propose une action dans les états vides (aucune édition)`.

## Tâche 3 — Demandes en attente visibles

**Fichiers** : `checkin/selectors.py` (`count_pending_requests`), `checkin/views.py` (`stats`, `select_festival`), `checkin/templates/checkin/stats.html`, `checkin/templates/checkin/select_festival.html`, `checkin/static/checkin/css/base.css`, tests.

- [ ] **Tests** : `count_pending_requests` compte uniquement le festival donné ; page statistiques : pastille « 2 » avec 2 demandes, aucune pastille avec 0 ; « Mes festivals » : « 1 demande en attente » (singulier) pour un organisateur, rien pour un bénévole.
- [ ] **Implémentation** : valeur calculée dans la vue, pastille `.hub-badge`, annotation des appartenances de l'organisateur dans `select_festival`.
- [ ] **Commit** : `feat: signale les demandes d'adhésion en attente aux organisateurs`.

## Tâche 4 — Confirmation avant retrait d'un bénévole et hiérarchie des boutons

**Fichiers** : `checkin/templates/checkin/volunteer_list.html`, `checkin/templates/checkin/select_festival.html`, tests.

- [ ] **Tests** : la page bénévoles contient `onsubmit="return confirm(` sur le formulaire de retrait et le nom du bénévole dans le message ; « Mes festivals » : le lien « Rejoindre un festival » porte `action-button--secondary`.
- [ ] **Implémentation** : attribut `onsubmit` (texte échappé par `escapejs`), classe secondaire.
- [ ] **Commit** : `feat: demande une confirmation avant de retirer l'accès d'un bénévole`.

## Tâche 5 — Modification et suppression d'une édition

**Fichiers** : `checkin/views.py`, `checkin/urls.py`, `checkin/templates/checkin/edition_form.html` (nouveau), `checkin/templates/checkin/edition_list.html`, `checkin/tests/test_views_editions.py`.

- [ ] **Tests** : voir la spec (modification nominale, dates invalides, bénévole refusé, 404 autre festival ; suppression refusée avec visites, réussie sans visites, GET en 405, bénévole refusé, 404 autre festival).
- [ ] **Implémentation** :
  - `edition_update(request, festival_slug, edition_id)` : `get_object_or_404(Edition, id=…, festival=request.festival)`, `EditionForm(instance=…)`.
  - `edition_delete` (`@require_POST`) : `visits = edition.visits.count()` ; si > 0, `messages.error` ; sinon `delete()` et `messages.success`.
  - Liste : liens « Modifier », formulaire « Supprimer » (confirmation navigateur) seulement si `edition.visits.count == 0` (annotation `Count` dans la vue).
- [ ] **Commit** : `feat: permet de modifier une édition et de supprimer une édition vide`.

## Tâche 6 — Vérification de bout en bout

- [ ] Suite complète verte.
- [ ] Navigateur (base de recette) : statistiques et enregistrement sans édition (créer un festival vide), pastille après une demande d'adhésion, confirmation de retrait (boîte de dialogue), modification d'une édition, suppression refusée (visites) puis réussie (édition vide), pastilles de statut, thèmes clair et sombre, mobile.
- [ ] README : gestion des éditions.
- [ ] **Commit** : `docs: documente la gestion des éditions`.
