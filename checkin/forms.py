from django import forms
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from checkin.models import Edition


class SignupForm(UserCreationForm):
    """Inscription avec une aide courte à la place des textes détaillés de Django."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = "Lettres, chiffres et @ . + - _ uniquement."
        self.fields["password1"].help_text = "8 caractères minimum, pas uniquement des chiffres."
        self.fields["password2"].help_text = "Saisissez le même mot de passe pour confirmation."


class ShortHelpPasswordChangeForm(PasswordChangeForm):
    """Changement de mot de passe avec une aide courte à la place de la liste détaillée de Django."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].help_text = "8 caractères minimum, pas uniquement des chiffres."


class EditionForm(forms.ModelForm):
    class Meta:
        model = Edition
        fields = ["nom", "date_debut", "date_fin"]
        labels = {
            "nom": "Nom",
            "date_debut": "Date de début",
            "date_fin": "Date de fin",
        }
        widgets = {
            # format ISO obligatoire : un <input type="date"> reste vide avec le format français.
            "date_debut": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "date_fin": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        date_debut = cleaned_data.get("date_debut")
        date_fin = cleaned_data.get("date_fin")
        if date_debut and date_fin and date_fin < date_debut:
            raise forms.ValidationError("La date de fin doit être postérieure ou égale à la date de début.")
        return cleaned_data


class VolunteerCreationForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        label="Nom d'utilisateur",
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur existe déjà.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        if password:
            # Un utilisateur transitoire permet au validateur de similarité de comparer
            # le mot de passe au nom d'utilisateur saisi.
            transient_user = User(username=cleaned_data.get("username", ""))
            try:
                validate_password(password, user=transient_user)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data


class VolunteerPasswordForm(forms.Form):
    password = forms.CharField(
        label="Nouveau mot de passe",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password, user=self.user)
        return password


class FestivalCreationForm(forms.Form):
    nom = forms.CharField(max_length=200)
