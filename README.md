# Festival Count

Application Django d'enregistrement du département/pays d'origine des visiteurs d'un festival photo, avec statistiques et graphiques. Supporte plusieurs festivals indépendants (multi-tenant).

## Prérequis

- Python 3.14
- pip

## Installation

```bash
python -m venv .venv
.venv/Scripts/activate  # ou source .venv/bin/activate sous Linux/macOS
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

## Créer un compte et un festival

1. Lancer `python manage.py runserver`, ouvrir `/inscription/` et créer un compte.
2. Depuis le tableau de bord, cliquer sur « Créer un festival » (le slug est généré automatiquement à partir du nom) : vous devenez Organisateur de ce festival.
3. Depuis la page « Éditions » du festival, créer une édition (nom + dates du week-end du festival).
4. Les bénévoles créent eux-mêmes un compte via `/inscription/`, puis « Rejoindre un festival » pour envoyer une demande — à valider depuis la page « Bénévoles » du festival. Un organisateur peut aussi créer directement un compte bénévole depuis cette même page.

La page « Éditions » affiche le statut de chaque édition (en cours, à venir, terminée) et permet de la modifier. Une édition ne peut être supprimée que si elle ne contient aucune visite (sinon les visites seraient perdues). Le lien « Bénévoles » de la page Statistiques signale le nombre de demandes d'adhésion en attente.

Le compte superuser Django (`createsuperuser` + `/admin/`) reste utile pour l'administration technique (suppression de données, etc.) mais n'est plus nécessaire pour créer le premier festival.

## Comptes et mots de passe

- La page d'accueil (`/`) présente l'application ; un utilisateur déjà connecté est redirigé vers « Mes festivals ».
- Les mots de passe suivent les règles Django (8 caractères minimum, ni trop courant, ni entièrement numérique, ni trop proche du nom d'utilisateur).
- Chaque utilisateur peut changer son mot de passe depuis « Mes festivals » → « Changer mon mot de passe ».
- Un organisateur peut définir un nouveau mot de passe pour un bénévole depuis la page « Bénévoles » (bouton « Nouveau mot de passe »), uniquement si ce compte n'appartient qu'à son festival : un compte qui possède d'autres festivals ne peut être modifié que par son propriétaire.

## Écran d'enregistrement

L'écran affiche l'édition en cours, un compteur de la journée (« Aujourd'hui » : tous les bénévoles ; « Vous » : vos propres enregistrements) et une confirmation en bandeau fixe avec un bouton « Annuler » qui annule le dernier enregistrement (y compris un groupe entier). Les organisateurs y trouvent aussi un lien vers les statistiques.

## Statistiques

La page Statistiques (organisateurs) affiche le total de visiteurs, comparé à l'édition précédente du festival (celle qui a commencé avant et contient des visites), le classement des origines (10 premières, bouton « Voir tout » pour le reste), l'évolution par heure et la carte de France avec légende, infobulles et liste des origines « hors carte » (outre-mer, pays étrangers). Deux exports CSV sont proposés (classement, évolution horaire) : encodage UTF-8 avec BOM, séparateur `;`, directement lisibles dans Excel.

## Lancer l'application

```bash
python manage.py runserver
```

## Lancer les tests

```bash
pytest -v
```
