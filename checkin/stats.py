from django.db.models import Count
from django.db.models.functions import TruncHour

from checkin.models import Origin, Visit


def get_key_figures(edition):
    visits = Visit.objects.filter(edition=edition)
    total = visits.count()
    nombre_departements = (
        visits.filter(origin__type__in=[Origin.TYPE_DEPARTEMENT, Origin.TYPE_DOM_TOM])
        .values("origin")
        .distinct()
        .count()
    )
    nombre_pays = (
        visits.filter(origin__type__in=[Origin.TYPE_PAYS, Origin.TYPE_AUTRE])
        .values("origin")
        .distinct()
        .count()
    )
    return {
        "total_visiteurs": total,
        "nombre_departements": nombre_departements,
        "nombre_pays": nombre_pays,
    }


def get_ranking(edition):
    return list(
        Visit.objects.filter(edition=edition)
        .values("origin__code", "origin__nom")
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )


def get_hourly_evolution(edition):
    rows = (
        Visit.objects.filter(edition=edition)
        .annotate(heure=TruncHour("horodatage"))
        .values("heure")
        .annotate(nombre=Count("id"))
        .order_by("heure")
    )
    return [{"heure": row["heure"].isoformat(), "nombre": row["nombre"]} for row in rows]


def get_comparison(edition):
    """Compare le total de l'édition à celui de l'édition précédente du même festival.

    L'édition précédente est la plus récente qui a commencé avant celle-ci et contient au moins
    une visite (une édition vide créée par erreur ne sert pas de référence). Renvoie None sinon.
    """
    previous = (
        edition.festival.editions.filter(date_debut__lt=edition.date_debut)
        .annotate(nombre_visites=Count("visits"))
        .filter(nombre_visites__gt=0)
        .order_by("-date_debut")
        .first()
    )
    if previous is None:
        return None

    total = Visit.objects.filter(edition=edition).count()
    difference = total - previous.nombre_visites
    return {
        "previous_nom": previous.nom,
        "previous_total": previous.nombre_visites,
        "difference": difference,
        "pourcentage": round(difference / previous.nombre_visites * 100),
    }
