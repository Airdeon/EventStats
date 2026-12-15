from django.db.models import Count
from django.db.models.functions import TruncHour
from django.utils import timezone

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


def get_origin_export_rows(edition):
    """Lignes du classement pour l'export : code, origine, type, nombre, part en % (virgule décimale)."""
    rows = list(
        Visit.objects.filter(edition=edition)
        .values("origin__code", "origin__nom", "origin__type")
        .annotate(nombre=Count("id"))
        .order_by("-nombre", "origin__ordre_affichage")
    )
    total = sum(row["nombre"] for row in rows)
    return [
        [
            row["origin__code"],
            row["origin__nom"],
            row["origin__type"],
            row["nombre"],
            f"{row['nombre'] / total * 100:.1f}".replace(".", ","),
        ]
        for row in rows
    ]


def get_hour_export_rows(edition):
    """Lignes de l'évolution pour l'export : heure locale (AAAA-MM-JJ HH:00) et nombre."""
    rows = (
        Visit.objects.filter(edition=edition)
        .annotate(heure=TruncHour("horodatage"))
        .values("heure")
        .annotate(nombre=Count("id"))
        .order_by("heure")
    )
    return [[timezone.localtime(row["heure"]).strftime("%Y-%m-%d %H:00"), row["nombre"]] for row in rows]
