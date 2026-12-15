# Lot 1 — Page d'accueil et corrections issues de la recette : conception

Date : 2026-12-15
Origine : recette complète de l'application (parcours nouvel arrivant, organisateur, bénévole ; ordinateur et mobile ; thèmes clair et sombre).

## Contexte

La racine `/` renvoie une 404, `favicon.ico` aussi. La recette a également montré un mot de passe bénévole de 1 caractère accepté, une recherche de festival sensible aux accents, une touche Entrée sans effet sur « Autre pays », et plusieurs libellés non français ou absents.

## Périmètre

1. Page d'accueil `/` et favicon.
2. Mots de passe : validation à la création d'un bénévole, changement par l'utilisateur, réinitialisation par l'organisateur.
3. Recherche de festival insensible aux accents et à la casse, avec message « aucun résultat ».
4. Touche Entrée sur le champ « Précisez le pays ».
5. Libellés français et messages de liste vide.

Hors périmètre : le rôle `'O'` stocké pour `testuser` dans `db.sqlite3` (donnée locale, pas un défaut de code).

## 1. Page d'accueil

- Nouvelle vue `home`, route `""`, nom `checkin:home`.
- Utilisateur connecté : redirection vers `checkin:select_festival` (le raccourci « un seul festival → on y va » est conservé).
- Visiteur anonyme : page `checkin/home.html` — nom de l'appli, phrase d'accroche, trois points forts, boutons « Se connecter » et « Créer un compte ».
- Les pages de connexion et d'inscription gagnent un lien « ← Accueil » (connexion) ; l'inscription garde « ← Connexion ».
- Favicon : fichier statique `checkin/svg/favicon.svg`, référencé par `<link rel="icon">` dans `base.html`. Avec un lien explicite, les navigateurs ne demandent plus `/favicon.ico`.
- `base.html` charge `{% load static %}` en tête de document (le chargement est aujourd'hui fait au milieu d'un attribut `href`).
- Styles : classes `.hero`, `.hero-points` dans `base.css`, avec les tokens existants uniquement.

## 2. Mots de passe

### 2.1 Validation à la création d'un bénévole
`VolunteerCreationForm.clean()` appelle `django.contrib.auth.password_validation.validate_password` avec un `User` transitoire portant le nom saisi (le validateur de similarité fonctionne ainsi). Les erreurs (messages Django en français) sont rattachées au champ `password`.

### 2.2 Changement par l'utilisateur
- Route `mot-de-passe/`, nom `checkin:password_change`, sous-classe de `PasswordChangeView` avec message de succès, retour sur `select_festival?all=1`.
- Template `checkin/password_change.html` (même présentation que `.page-card`).
- Lien « Changer mon mot de passe » en bas de la page « Mes festivals » (l'en-tête mobile est déjà saturé).

### 2.3 Réinitialisation par l'organisateur
- Route `f/<slug>/benevoles/<membership_id>/mot-de-passe/`, nom `checkin:volunteer_set_password`, réservée aux organisateurs.
- Un bouton « Nouveau mot de passe » apparaît sur chaque ligne bénévole éligible ; la page affiche un formulaire (un champ, mêmes validateurs) puis redirige vers la liste avec un message.
- **Règle d'éligibilité (sécurité)** : un compte peut être réinitialisé seulement si
  - sa seule appartenance est celle de ce festival, et
  - ce n'est pas un compte `is_staff` ou `is_superuser`.
  Sinon l'organisateur pourrait prendre le contrôle d'un compte qui possède d'autres festivals. Un membre non éligible n'affiche pas le bouton, et la route répond par un message d'erreur et une redirection.
- Justification : « Retirer l'accès » ne supprime que l'appartenance ; le nom d'utilisateur reste pris, donc un bénévole ayant oublié son mot de passe serait aujourd'hui dans une impasse.

## 3. Recherche de festival

- `selectors.normalize_for_search(texte)` : `casefold` + décomposition NFKD + suppression des caractères combinants.
- `festival_search` charge les festivals dont l'utilisateur n'est pas membre et filtre en Python sur le nom normalisé (peu de festivals ; pas de migration).
- Template : si la requête n'est pas vide et qu'il n'y a pas de résultat, afficher « Aucun festival ne correspond à « … ». ».

## 4. Touche Entrée sur « Autre pays »

`register.js` : écouteur `keydown` sur `#autre-input` ; sur `Enter`, `preventDefault()` puis même traitement que le bouton Valider.

## 5. Libellés et listes vides

- `VolunteerCreationForm` : « Nom d'utilisateur », « Mot de passe ».
- `EditionForm` : « Nom », « Date de début », « Date de fin ».
- `aria-label` du bouton de thème : « Changer de thème ».
- Messages `{% empty %}` : « Aucune demande en attente. », « Aucun bénévole pour le moment. », « Aucune édition pour le moment. ».
- CSS : libellés des formulaires en bloc avec une marge basse (connexion, inscription, création), pour qu'ils ne touchent plus les champs.

## Tests

Un test par comportement, écrit avant le code (pytest, style existant) : redirection de `/` pour un connecté, contenu de l'accueil anonyme, lien favicon, rejet d'un mot de passe faible, acceptation d'un mot de passe valide, changement de mot de passe, réinitialisation (cas nominal, bénévole d'un autre festival, compte multi-festivals, compte staff, rôle insuffisant), recherche sans accent et sans résultat, libellés, messages vides. La touche Entrée est vérifiée en navigateur (pas d'infrastructure de test JavaScript dans le projet).
