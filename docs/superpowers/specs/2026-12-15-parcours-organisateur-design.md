# Lot 2 — Parcours organisateur : états vides, demandes visibles, éditions gérables

Date : 2026-12-15
Origine : recette complète (points 6 à 9, plus deux finitions). Le point 10 de la recette (« accès refusé sans explication ») est écarté : la vérification a montré que le message « Vous n'avez pas accès à cette page. » s'affiche bien après les redirections.

## Problèmes constatés

1. **Impasses** : « Aucune édition pour ce festival » (statistiques) et « Aucune édition en cours » (enregistrement) n'offrent aucun bouton pour créer une édition.
2. **Demandes d'adhésion invisibles** : l'organisateur ne voit une demande qu'en ouvrant la page Bénévoles.
3. **Retrait d'un bénévole immédiat** : « Retirer l'accès » agit au premier clic.
4. **Éditions non modifiables** : une faute de frappe dans un nom ou une date impose de passer par l'administration Django ; aucune suppression possible.
5. **Statut d'édition** : « — en cours » en texte brut, sans distinction visuelle des éditions à venir ou terminées.
6. **Hiérarchie des boutons** sur « Mes festivals » : « Créer » et « Rejoindre » ont le même poids.

## Conception

### 1. États vides avec action
- Statistiques sans édition : message + bouton « Créer une édition » (vers `edition_list`).
- Enregistrement sans édition en cours :
  - organisateur : message + bouton « Gérer les éditions » ;
  - bénévole : « Aucune édition en cours. Prévenez un organisateur du festival. » (pas de bouton).
- Si des éditions existent mais aucune n'est en cours, le message le précise (« La prochaine édition commence le … » quand il y en a une à venir).

### 2. Demandes en attente visibles
- `selectors.count_pending_requests(festival)`.
- Page Statistiques : le lien « Bénévoles » affiche une pastille avec le nombre de demandes en attente (absente quand il y en a 0).
- Page « Mes festivals » : pour chaque festival où l'utilisateur est organisateur, mention « N demande(s) en attente ».

### 3. Confirmation avant retrait
`onsubmit="return confirm('…')"` sur le formulaire « Retirer l'accès » : « Retirer l'accès de <nom> ? Son compte est conservé. » Aucune dépendance ajoutée ; l'attribut ne dépend pas d'un script externe.

### 4. Modifier et supprimer une édition
- `edition_update` : route `f/<slug>/editions/<id>/modifier/`, même formulaire que la création, mêmes validations, retour à la liste avec message.
- `edition_delete` : route `f/<slug>/editions/<id>/supprimer/`, **POST uniquement**. La suppression de l'édition supprimerait en cascade toutes ses visites ; elle est donc **refusée si l'édition contient au moins une visite** (message « Cette édition contient N visites : elle ne peut pas être supprimée. »). Une édition vide (créée par erreur) peut être supprimée, après confirmation navigateur.
- Réservées aux organisateurs ; une édition d'un autre festival répond 404.
- Liste des éditions : chaque ligne propose « Modifier » et, si elle est vide, « Supprimer ».

### 5. Statut d'édition
Propriété `Edition.statut` : `"en_cours"`, `"a_venir"` ou `"terminee"` ; pastille colorée « En cours » / « À venir » / « Terminée » dans la liste. `est_active` est conservée.

### 6. Hiérarchie des boutons
« Rejoindre un festival » prend le style secondaire (déjà défini : `.action-button--secondary`) ; « Créer un festival » reste principal.

## Hors périmètre
Rôles supplémentaires, transfert de propriété d'un festival, suppression d'un festival, archivage d'éditions.

## Tests
- Vues d'états vides (statistiques, enregistrement, organisateur et bénévole, édition à venir).
- `count_pending_requests` et pastille (0 → absente, 2 → « 2 »), autre festival ignoré ; mention sur « Mes festivals ».
- Attribut de confirmation présent sur le formulaire de retrait.
- Modification : nominal, validation des dates, accès refusé au bénévole, 404 pour l'édition d'un autre festival.
- Suppression : refus avec visites (édition et visites toujours présentes), succès sans visites, GET refusé (405), accès refusé au bénévole, 404 autre festival.
- `Edition.statut` pour les trois cas.
