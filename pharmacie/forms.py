from django import forms
from django.forms import ModelForm
from .models import *
from django.forms import formset_factory


class AjoutProduit(ModelForm):

    class Meta:
        model = Produit

        fields = [
            'name',
            'dci',
            'dosage',
            'forme',
            'categorie',
            'code_barres',
            'prix_vente',
            'seuil_alerte',
            'sous_ordonnance',
            'description',
            'image',
            'actif',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : Doliprane',
            }),

            'dci': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : Paracétamol',
            }),

            'dosage': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : 500 mg',
            }),

            'forme': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : Comprimé, sirop, injectable...',
            }),

            'categorie': forms.Select(attrs={
                'class': 'form-select',
            }),

            'code_barres': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Code-barres du médicament',
            }),

            'prix_vente': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Prix de vente',
                'step': '0.01',
                'min': '0',
            }),

            'seuil_alerte': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : 10',
                'min': '0',
            }),

            'sous_ordonnance': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Description, indications et précautions...',
                'rows': 4,
            }),

            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),

            'actif': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }

        labels = {
            'name': 'Nom commercial',
            'dci': 'DCI (molécule active)',
            'dosage': 'Dosage',
            'forme': 'Forme pharmaceutique',
            'categorie': 'Catégorie',
            'code_barres': 'Code-barres',
            'prix_vente': 'Prix de vente',
            'seuil_alerte': "Seuil d'alerte du stock",
            'sous_ordonnance': 'Médicament soumis à ordonnance',
            'description': 'Description',
            'image': 'Image du médicament',
            'actif': 'Médicament actif',
        }

# formulaire de vente
class AjoutVente(forms.Form):

    client = forms.ModelChoiceField(
        queryset=Client.objects.all(),
        required=False,
        empty_label="Client anonyme",
        label="Client",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )


class LigneVenteForm(forms.Form):

    produit = forms.ModelChoiceField(
        queryset=Produit.objects.none(),
        label="Médicament",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    quantite = forms.IntegerField(
        min_value=1,
        label="Quantité",
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'placeholder': 'Quantité à vendre'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['produit'].queryset = (
            Produit.objects.filter(actif=True)
            .order_by('name')
        )

VenteFormSet = formset_factory(
    LigneVenteForm,
    extra=1,
    min_num=1,
    validate_min=True,
    max_num=20,
    validate_max=True,
    can_delete=True
)

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['nom', 'telephone']

        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom complet du client'
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Numéro de téléphone'
            }),
        }

class FournisseurForm(forms.ModelForm):
    class Meta:
        model = Fournisseur
        fields = ['nom', 'telephone', 'adresse']

        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du fournisseur'
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Numéro de téléphone'
            }),
            'adresse': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Adresse du fournisseur'
            }),
        }


from django import forms
from .models import Lot


class LotCreateForm(forms.ModelForm):
    """Formulaire d'enregistrement d'un nouvel arrivage."""

    class Meta:
        model = Lot
        fields = [
            'produit',
            'numero_lot',
            'date_expiration',
            'quantite',
            'prix_achat',
            'fournisseur',
            'date_reception',
        ]

        widgets = {
            'produit': forms.Select(attrs={
                'class': 'form-select'
            }),
            'numero_lot': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex : LOT-2026-001'
            }),
            'date_expiration': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'quantite': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'prix_achat': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),
            'fournisseur': forms.Select(attrs={
                'class': 'form-select'
            }),
            'date_reception': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }

    def clean_quantite(self):
        quantite = self.cleaned_data['quantite']

        if quantite <= 0:
            raise forms.ValidationError(
                "La quantité reçue doit être supérieure à zéro."
            )

        return quantite


class LotUpdateForm(forms.ModelForm):
    """Formulaire de correction des informations d'un lot."""

    class Meta:
        model = Lot
        fields = [
            'numero_lot',
            'date_expiration',
            'prix_achat',
            'fournisseur',
        ]

        widgets = {
            'numero_lot': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'date_expiration': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'prix_achat': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),
            'fournisseur': forms.Select(attrs={
                'class': 'form-select'
            }),
        }


from django import forms
from .models import Lot


class MouvementStockForm(forms.Form):

    TYPES = [
        ('ajustement', 'Ajustement de stock'),
        ('perte', 'Perte / médicament périmé'),
    ]

    SENS = [
        ('augmentation', 'Augmenter le stock'),
        ('diminution', 'Diminuer le stock'),
    ]

    lot = forms.ModelChoiceField(
        queryset=Lot.objects.none(),
        label="Lot concerné",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    type = forms.ChoiceField(
        choices=TYPES,
        label="Type d'opération",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    sens = forms.ChoiceField(
        choices=SENS,
        label="Opération",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    quantite = forms.IntegerField(
        min_value=1,
        label="Quantité",
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'placeholder': 'Ex : 5'
        })
    )

    reference = forms.CharField(
        max_length=100,
        label="Motif / Référence",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex : Inventaire du 20/11/2026'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['lot'].queryset = (
            Lot.objects.select_related('produit')
            .order_by('produit__name', 'date_expiration')
        )

    def clean(self):
        cleaned_data = super().clean()

        type_mouvement = cleaned_data.get('type')
        sens = cleaned_data.get('sens')

        if type_mouvement == 'perte' and sens == 'augmentation':
            self.add_error(
                'sens',
                "Une perte doit obligatoirement diminuer le stock."
            )

        return cleaned_data

