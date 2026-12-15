import unicodedata

from django.utils import timezone
from django.utils.text import slugify

from checkin.models import Festival, Visit


def get_active_edition(festival):
    today = timezone.localdate()
    return festival.editions.filter(date_debut__lte=today, date_fin__gte=today).first()


def generate_unique_festival_slug(nom):
    base_slug = slugify(nom)
    slug = base_slug
    counter = 1
    while Festival.objects.filter(slug=slug).exists():
        counter += 1
        slug = f"{base_slug}-{counter}"
    return slug


def normalize_for_search(text):
    """Met un texte en minuscules et sans accents, pour comparer « Tignécourt » et « tignecourt »."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def get_register_counters(edition, user):
    """Compteurs de la journée locale pour l'écran d'enregistrement : tous les bénévoles, et l'utilisateur."""
    todays_visits = Visit.objects.filter(edition=edition, horodatage__date=timezone.localdate())
    return {
        "today_total": todays_visits.count(),
        "my_total": todays_visits.filter(enregistre_par=user).count(),
    }


def get_next_edition(festival):
    """Prochaine édition qui n'a pas encore commencé, ou None."""
    return festival.editions.filter(date_debut__gt=timezone.localdate()).order_by("date_debut").first()


def count_pending_requests(festival):
    return festival.membership_requests.count()
