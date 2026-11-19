from django import forms
from django.forms import ModelForm
from .models import *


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

    quantite = forms.IntegerField(
        min_value=1,
        help_text="Veuillez entrer la quantité à vendre",
        required=True,
        widget=forms.NumberInput(attrs={
            'placeholder': 'Quantité à vendre',
            'class': 'form-control'
        })
    )

    client = forms.CharField(
        max_length=250,
        required=False,
        help_text="Nom du client (facultatif)",
        widget=forms.TextInput(attrs={
            'placeholder': 'Nom du client',
            'class': 'form-control'
        })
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
