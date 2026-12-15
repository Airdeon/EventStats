# Lot 1 — Accueil et corrections : plan d'implémentation

> Spec : `docs/superpowers/specs/2026-12-15-accueil-corrections-design.md`
> Méthode : pour chaque tâche, test qui échoue → implémentation minimale → suite complète → commit.
> Commande de test : `.venv/Scripts/python.exe -m pytest -q` (depuis la racine du projet).

## Tâche 1 — Page d'accueil et favicon

**Fichiers** : `checkin/views.py`, `checkin/urls.py`, `checkin/templates/checkin/home.html` (nouveau), `checkin/templates/checkin/base.html`, `templates/registration/login.html`, `checkin/static/checkin/svg/favicon.svg` (nouveau), `checkin/static/checkin/css/base.css`, `checkin/tests/test_views_home.py` (nouveau).

- [ ] **Tests** (`test_views_home.py`) :
  - `GET /` anonyme → 200, contient « Se connecter » et « Créer un compte » (liens vers `checkin:login` et `checkin:signup`).
  - `GET /` connecté → 302 vers `checkin:select_festival`.
  - `GET /login/` → contient `rel="icon"` ; `GET /` → idem.
  - `GET /login/` → contient un lien vers `checkin:home`.
- [ ] **Implémentation** :
  - `views.home` (redirige si authentifié, sinon rend `checkin/home.html`), route `path("", views.home, name="home")` placée en tête de `urlpatterns`.
  - `base.html` : `{% load static %}` en première ligne après `<!DOCTYPE html>`, `<link rel="icon" type="image/svg+xml" href="{% static 'checkin/svg/favicon.svg' %}">`, et la feuille de style référencée sans `{% load %}` en ligne.
  - `home.html` : bloc `.hero` (titre « Festival Count », accroche, liste `.hero-points` de trois points, deux boutons `.action-button`).
  - `login.html` : bloc `back_link` vers `checkin:home` (« ← Accueil »).
  - `favicon.svg` : carré arrondi aux couleurs d'accent avec un repère de carte.
  - CSS : `.hero`, `.hero-points`, libellés de formulaire `.page-card label { display:block; margin-bottom:.35rem }` et `.form-section label` idem.
- [ ] **Commit** : `feat: ajoute la page d'accueil, le favicon et les liens de retour vers l'accueil`.

## Tâche 2 — Validation du mot de passe à la création d'un bénévole

**Fichiers** : `checkin/forms.py`, `checkin/tests/test_views_volunteers.py`.

- [ ] **Tests** : POST `volunteer_list` avec `password="b"` → 200, aucun compte créé, message d'erreur présent ; mot de passe 100 % numérique → rejeté ; mot de passe identique au nom d'utilisateur → rejeté ; mot de passe valide (`"Tignecourt-2026"`) → 302 et compte créé. Mettre à jour les tests existants qui utilisent des mots de passe faibles (`pass67890` si les validateurs le refusent).
- [ ] **Implémentation** : `clean()` avec `validate_password(password, user=User(username=username))` ; erreurs via `add_error("password", exc)`. Libellés « Nom d'utilisateur » / « Mot de passe », `autocomplete="new-password"` sur le mot de passe.
- [ ] **Commit** : `fix: applique les validateurs de mot de passe à la création d'un bénévole`.

## Tâche 3 — Changement de mot de passe par l'utilisateur

**Fichiers** : `checkin/views.py` (ou `checkin/views_account.py` si `views.py` dépasse 350 lignes), `checkin/urls.py`, `checkin/templates/checkin/password_change.html` (nouveau), `checkin/templates/checkin/select_festival.html`, `checkin/tests/test_views_password.py` (nouveau).

- [ ] **Tests** : anonyme → 302 vers login ; connecté GET → 200 ; POST avec ancien mot de passe correct et nouveau valide → 302 vers `select_festival?all=1`, `check_password` sur le nouveau, utilisateur toujours connecté (session conservée) ; ancien mot de passe faux → 200 et mot de passe inchangé ; la page « Mes festivals » contient le lien.
- [ ] **Implémentation** : `class PasswordChangeFlow(SuccessMessageMixin, PasswordChangeView)` avec `template_name`, `success_url`, `success_message="Mot de passe modifié."`, protégée par `login_required` (la vue Django l'est déjà). Route `mot-de-passe/`.
- [ ] **Commit** : `feat: permet à chaque utilisateur de changer son mot de passe`.

## Tâche 4 — Réinitialisation du mot de passe d'un bénévole par l'organisateur

**Fichiers** : `checkin/forms.py` (`VolunteerPasswordForm`), `checkin/views.py` (`volunteer_set_password`), `checkin/urls.py`, `checkin/templates/checkin/volunteer_password.html` (nouveau), `checkin/templates/checkin/volunteer_list.html`, `checkin/tests/test_views_volunteers.py`.

- [ ] **Tests** :
  - organisateur, bénévole éligible : GET → 200 ; POST mot de passe valide → 302, `check_password` OK, message de succès.
  - mot de passe faible → 200, inchangé.
  - bénévole d'un autre festival (membership_id étranger) → 404 ou redirection, mot de passe inchangé.
  - bénévole possédant une seconde appartenance → refus (302 + message), inchangé.
  - compte `is_staff` → refus.
  - utilisateur bénévole du même festival tentant l'accès → 302 (rôle insuffisant).
  - la liste n'affiche le bouton « Nouveau mot de passe » que pour les comptes éligibles.
- [ ] **Implémentation** :
  - fonction `can_reset_password(membership)` dans `checkin/permissions.py` : `not user.is_staff and not user.is_superuser and user.memberships.count() == 1`.
  - La vue charge le membership (`festival=request.festival`, `role=ROLE_BENEVOLE`, 404 sinon), vérifie l'éligibilité, gère le formulaire, `user.set_password`, `messages.success`.
  - `volunteer_list` annote chaque membership avec `resettable` pour le template.
- [ ] **Commit** : `feat: l'organisateur peut définir un nouveau mot de passe pour un bénévole`.

## Tâche 5 — Recherche de festival insensible aux accents

**Fichiers** : `checkin/selectors.py`, `checkin/views.py`, `checkin/templates/checkin/festival_search.html`, `checkin/tests/test_selectors.py`, `checkin/tests/test_views_festivals.py`.

- [ ] **Tests** : `normalize_for_search("Tignécourt")` == `"tignecourt"` ; recherche `tignecourt` trouve « Tignécourt » ; recherche `TIGNÉ` trouve aussi ; recherche sans correspondance → message « Aucun festival ne correspond » ; requête vide → pas de message ; les festivals dont l'utilisateur est déjà membre restent exclus ; un encodage spécial dans `q` (existant) reste valide.
- [ ] **Implémentation** : `normalize_for_search` (casefold + NFKD + filtre `unicodedata.combining`), filtre Python dans `festival_search`, bloc `{% elif query %}` dans le template.
- [ ] **Commit** : `fix: rend la recherche de festival insensible aux accents et signale l'absence de résultat`.

## Tâche 6 — Libellés français et messages de liste vide

**Fichiers** : `checkin/forms.py`, `checkin/templates/checkin/base.html`, `checkin/templates/checkin/volunteer_list.html`, `checkin/templates/checkin/edition_list.html`, tests existants.

- [ ] **Tests** : la page éditions contient « Date de début » et « Aucune édition pour le moment. » quand il n'y en a pas ; la page bénévoles contient « Nom d'utilisateur », « Aucun bénévole pour le moment. » et « Aucune demande en attente. » ; la page d'accueil connectée contient `aria-label="Changer de thème"`.
- [ ] **Implémentation** : `labels` dans `EditionForm`, `{% empty %}` dans les listes, `aria-label` corrigé.
- [ ] **Commit** : `fix: francise les libellés et ajoute des messages pour les listes vides`.

## Tâche 7 — Touche Entrée sur « Autre pays »

**Fichiers** : `checkin/static/checkin/js/register.js`.

- [ ] **Implémentation** : après le gestionnaire de `autreSubmit`, ajouter `autreInput.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); autreSubmit.click(); } })`.
- [ ] **Vérification navigateur** (Playwright, base de recette) : Autre pays → saisie « Japon » + Entrée → confirmation « Japon enregistré ✓ » et ligne `AUTRE` avec `precision_libre="Japon"` en base.
- [ ] **Commit** : `fix: valide la saisie « Autre pays » avec la touche Entrée`.

## Tâche 8 — Vérification de bout en bout

- [ ] Suite complète verte.
- [ ] Parcours navigateur sur la base de recette : accueil anonyme (sombre et clair, mobile et bureau), favicon sans 404, création d'un bénévole avec mot de passe faible (refusé), changement et réinitialisation, recherche « tignecourt », libellés.
- [ ] Mettre à jour le README (page d'accueil, mot de passe oublié).
- [ ] **Commit** : `docs: met à jour le README pour l'accueil et la gestion des mots de passe`.
