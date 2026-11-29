from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import *
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from .forms import AjoutProduit, AjoutVente 
from django.urls import reverse_lazy, reverse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from datetime import timedelta
from django.db.models import Sum, F, Q, DecimalField, ExpressionWrapper
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from .models import LigneVente
from .models import *
from datetime import timedelta
from django.db.models import Sum, Q, F
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    CreateView,
    UpdateView,
    DeleteView,
    FormView,
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from .models import Client, Fournisseur
from .forms import *
from django.db import transaction
from decimal import Decimal

from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum
from django.core.exceptions import ValidationError

from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST

# Seuil de prévention pour l'expiration des lots
SEUIL_PEREMPTION_JOURS = 30

def _produits_en_alerte():
    """
    Produits actifs avec leur stock actuel,
    en excluant les lots périmés.
    """
    aujourdhui = timezone.localdate()

    return Produit.objects.filter(
        actif=True
    ).annotate(
        stock_actuel=Sum(
            "lots__quantite",
            filter=Q(lots__date_expiration__gte=aujourdhui)
        )
    )

def _lots_en_alerte():
    """
    Lots encore en stock qui sont périmés
    ou qui expirent bientôt.
    """
    aujourdhui = timezone.localdate()
    limite = aujourdhui + timedelta(days=SEUIL_PEREMPTION_JOURS)

    lots = Lot.objects.select_related(
        "produit",
        "fournisseur"
    ).filter(quantite__gt=0)

    perimes = lots.filter(
        date_expiration__lt=aujourdhui
    ).order_by("date_expiration")

    proches = lots.filter(
        date_expiration__gte=aujourdhui,
        date_expiration__lte=limite
    ).order_by("date_expiration")

    return perimes, proches

@login_required(login_url='login')
def dashboard(request):

    aujourd_hui = timezone.localdate()
    dans_30_jours = aujourd_hui + timedelta(days=30)

    # ==========================================
    # 1. STATISTIQUES GENERALES
    # ==========================================

    total_produits = Produit.objects.filter(actif=True).count()

    total_categories = Categorie.objects.count()

    total_clients = Client.objects.count()

    # ==========================================
    # 2. STATISTIQUES DES VENTES
    # ==========================================

    ventes_du_jour = Vente.objects.filter(
        date__date=aujourd_hui
    )

    total_ventes_jour = ventes_du_jour.count()

    chiffre_affaires_jour = ventes_du_jour.aggregate(
        total=Sum('total')
    )['total'] or 0

    # Chiffre d'affaires global
    chiffre_affaires_total = Vente.objects.aggregate(
        total=Sum('total')
    )['total'] or 0

    # ==========================================
    # 3. STATISTIQUES DU STOCK
    # ==========================================

    produits_stock = Produit.objects.filter(actif=True).annotate(
        stock_actuel=Sum(
            'lots__quantite',
            filter=Q(lots__date_expiration__gte=aujourd_hui)
        )
    )

    produits_rupture = produits_stock.filter(
        Q(stock_actuel=0) | Q(stock_actuel__isnull=True)
    ).count()

    produits_stock_bas = produits_stock.filter(
        stock_actuel__gt=0,
        stock_actuel__lte=F('seuil_alerte')
    ).count()

    # Quantité totale disponible
    stock_total = Lot.objects.filter(
        date_expiration__gte=aujourd_hui
    ).aggregate(
        total=Sum('quantite')
    )['total'] or 0

    # Valeur du stock au prix d'achat
    valeur_stock = Lot.objects.filter(
        date_expiration__gte=aujourd_hui
    ).aggregate(
        total=Sum(
            ExpressionWrapper(
                F('quantite') * F('prix_achat'),
                output_field=DecimalField(max_digits=20, decimal_places=2)
            )
        )
    )['total'] or 0

    # ==========================================
    # 4. LOTS QUI EXPIRENT BIENTOT
    # ==========================================

    lots_expiration = Lot.objects.filter(
        date_expiration__gte=aujourd_hui,
        date_expiration__lte=dans_30_jours,
        quantite__gt=0
    ).select_related('produit').order_by('date_expiration')

    # ==========================================
    # 5. DERNIERES VENTES
    # ==========================================

    dernieres_ventes = Vente.objects.select_related(
        'client',
        'vendeur'
    ).order_by('-date')[:5]

    # ==========================================
    # 7. TOP 5 DES MEDICAMENTS LES PLUS VENDUS
    # ==========================================

    top_medicaments = LigneVente.objects.values(
        'produit_id',
        'produit__name',
        'produit__dosage'
    ).annotate(
        quantite_vendue=Sum('quantite'),

        chiffre_affaires=Sum(
            ExpressionWrapper(
                F('quantite') * F('prix_unitaire'),
                output_field=DecimalField(
                    max_digits=20,
                    decimal_places=2
                )
            )
        )

    ).order_by('-quantite_vendue', '-chiffre_affaires')[:5]

    # ==========================================
    # 6. DONNEES ENVOYEES AU TEMPLATE
    # ==========================================

    context = {
        'total_produits': total_produits,
        'total_categories': total_categories,
        'total_clients': total_clients,

        'total_ventes_jour': total_ventes_jour,
        'chiffre_affaires_jour': chiffre_affaires_jour,
        'chiffre_affaires_total': chiffre_affaires_total,

        'produits_rupture': produits_rupture,
        'produits_stock_bas': produits_stock_bas,
        'stock_total': stock_total,
        'valeur_stock': valeur_stock,

        'lots_expiration': lots_expiration,
        'dernieres_ventes': dernieres_ventes,
        'top_medicaments': top_medicaments,

        'top_medicaments': top_medicaments,
    }

    return render(request, "dashboard.html", context)

@login_required(login_url='login')
def exporter_dashboard_excel(request):

    # Créer le classeur Excel
    wb = Workbook()

    # Styles communs
    entete_fill = PatternFill(
        fill_type='solid',
        fgColor='198754'
    )
    entete_font = Font(
        bold=True,
        color='FFFFFF'
    )

    def preparer_feuille(feuille, titre, colonnes):
        feuille.title = titre
        feuille.append(colonnes)

        for cellule in feuille[1]:
            cellule.fill = entete_fill
            cellule.font = entete_font
            cellule.alignment = Alignment(
                horizontal='center',
                vertical='center'
            )

        feuille.freeze_panes = 'A2'

    def ajuster_largeurs(feuille):
        for colonne in feuille.columns:
            longueur = max(
                len(str(cellule.value or ''))
                for cellule in colonne
            )
            lettre = colonne[0].column_letter
            feuille.column_dimensions[lettre].width = min(
                longueur + 3, 40
            )

    # =====================================================
    # 1. TABLEAU DE BORD
    # =====================================================

    ws_dashboard = wb.active
    ws_dashboard.title = 'Tableau de bord'

    nombre_produits = Produit.objects.filter(actif=True).count()

    stock_total = Lot.objects.filter(
        date_expiration__gte=timezone.localdate()
    ).aggregate(total=Sum('quantite'))['total'] or 0

    nombre_ventes = Vente.objects.count()

    chiffre_affaires = Vente.objects.aggregate(
        total=Sum('total')
    )['total'] or 0

    ws_dashboard.append(['INDICATEUR', 'VALEUR'])
    ws_dashboard.append(['Produits actifs', nombre_produits])
    ws_dashboard.append(['Unités en stock', stock_total])
    ws_dashboard.append(['Nombre de ventes', nombre_ventes])
    ws_dashboard.append(['Total des ventes', float(chiffre_affaires)])
    ws_dashboard.append([
        'Date de l’export',
        timezone.localtime().strftime('%d/%m/%Y %H:%M')
    ])

    for cellule in ws_dashboard[1]:
        cellule.fill = entete_fill
        cellule.font = entete_font

    ws_dashboard.column_dimensions['A'].width = 30
    ws_dashboard.column_dimensions['B'].width = 25

    # =====================================================
    # 2. PRODUITS
    # =====================================================

    ws_produits = wb.create_sheet()
    preparer_feuille(
        ws_produits,
        'Produits',
        [
            'ID',
            'Nom commercial',
            'DCI',
            'Dosage',
            'Forme',
            'Catégorie',
            'Code-barres',
            'Prix de vente',
            'Seuil alerte',
            'Actif'
        ]
    )

    produits = Produit.objects.select_related('categorie').all()

    for produit in produits:
        ws_produits.append([
            produit.pk,
            produit.name,
            produit.dci,
            produit.dosage,
            produit.forme,
            produit.categorie.name,
            produit.code_barres,
            float(produit.prix_vente),
            produit.seuil_alerte,
            'Oui' if produit.actif else 'Non'
        ])

    # =====================================================
    # 3. LOTS ET STOCKS
    # =====================================================

    ws_lots = wb.create_sheet()
    preparer_feuille(
        ws_lots,
        'Lots et stocks',
        [
            'ID',
            'Médicament',
            'Numéro de lot',
            'Date de réception',
            'Date expiration',
            'Quantité',
            'Prix achat',
            'Fournisseur'
        ]
    )

    lots = Lot.objects.select_related(
        'produit',
        'fournisseur'
    ).all()

    for lot in lots:
        ws_lots.append([
            lot.pk,
            str(lot.produit),
            lot.numero_lot,
            lot.date_reception,
            lot.date_expiration,
            lot.quantite,
            float(lot.prix_achat),
            lot.fournisseur.nom if lot.fournisseur else 'Non renseigné'
        ])

    # =====================================================
    # 4. HISTORIQUE DES VENTES
    # =====================================================

    ws_ventes = wb.create_sheet()
    preparer_feuille(
        ws_ventes,
        'Historique des ventes',
        [
            'N° facture',
            'Date',
            'Client',
            'Téléphone client',
            'Vendeur',
            'Montant total'
        ]
    )

    ventes = Vente.objects.select_related(
        'client',
        'vendeur'
    ).order_by('-date')

    for vente in ventes:
        date_vente = timezone.localtime(vente.date).replace(tzinfo=None)

        ws_ventes.append([
            f'FAC-{vente.pk:06d}',
            date_vente,
            vente.client.nom if vente.client else 'Client anonyme',
            vente.client.telephone if vente.client else '',
            vente.vendeur.username,
            float(vente.total)
        ])

    # =====================================================
    # 5. DÉTAILS DES VENTES
    # =====================================================

    ws_details = wb.create_sheet()
    preparer_feuille(
        ws_details,
        'Détails des ventes',
        [
            'N° facture',
            'Date vente',
            'Médicament',
            'Numéro de lot',
            'Quantité vendue',
            'Prix unitaire',
            'Sous-total'
        ]
    )

    lignes_vente = LigneVente.objects.select_related(
        'vente',
        'produit',
        'lot'
    ).order_by('vente__date')

    for ligne in lignes_vente:
        date_vente = timezone.localtime(
            ligne.vente.date
        ).replace(tzinfo=None)

        ws_details.append([
            f'FAC-{ligne.vente.pk:06d}',
            date_vente,
            str(ligne.produit),
            ligne.lot.numero_lot,
            ligne.quantite,
            float(ligne.prix_unitaire),
            float(ligne.sous_total)
        ])

    # =====================================================
    # 6. MOUVEMENTS DE STOCK
    # =====================================================

    ws_mouvements = wb.create_sheet()
    preparer_feuille(
        ws_mouvements,
        'Mouvements de stock',
        [
            'Date',
            'Médicament',
            'Numéro de lot',
            'Type de mouvement',
            'Quantité',
            'Utilisateur',
            'Référence'
        ]
    )

    mouvements = MouvementStock.objects.select_related(
        'lot__produit',
        'utilisateur'
    ).order_by('-date')

    for mouvement in mouvements:
        date_mouvement = timezone.localtime(
            mouvement.date
        ).replace(tzinfo=None)

        ws_mouvements.append([
            date_mouvement,
            str(mouvement.lot.produit),
            mouvement.lot.numero_lot,
            mouvement.get_type_display(),
            mouvement.quantite,
            mouvement.utilisateur.username,
            mouvement.reference
        ])

    # =====================================================
    # FORMATER LES FEUILLES ET GÉNÉRER LE FICHIER
    # =====================================================

    for feuille in wb.worksheets:
        ajuster_largeurs(feuille)
        feuille.auto_filter.ref = feuille.dimensions

    # Préparer la réponse HTTP
    fichier = BytesIO()
    wb.save(fichier)
    fichier.seek(0)

    nom_fichier = (
        f"export_pharmacie_"
        f"{timezone.localdate().strftime('%Y%m%d')}.xlsx"
    )

    response = HttpResponse(
        fichier.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )

    response['Content-Disposition'] = (
        f'attachment; filename="{nom_fichier}"'
    )

    return response

class ListeProduits(LoginRequiredMixin, ListView):
#   # utilisation  du templates
    template_name = 'liste_produits.html'
#   # récupération du produit dans la base de données
    queryset = Produit.objects.all()


class AjoutProduits(LoginRequiredMixin, CreateView):
    # utilisation du modèle
    model = Produit
    # spécifier le formulaire à utiliser
    form_class = AjoutProduit
    # affichage du templates
    template_name = 'ajout_produit.html'
    #rediriger vers la page d'accueil
    success_url = reverse_lazy('liste_produit')
class modifier(LoginRequiredMixin, UpdateView):
    #utilisation du modèle
    model = Produit
    #spécifier le formulaire utiliser
    form_class = AjoutProduit
    #affichage du templates
    template_name = 'modifier.html'
    #rediriger vers la page d'accueil
    success_url = reverse_lazy('home')

@login_required(login_url='login')
def detail_produit(request, pk):

    produit = get_object_or_404(
        Produit.objects.select_related('categorie'),
        pk=pk
    )

    # Tous les lots du médicament, du plus proche au plus lointain
    lots = produit.lots.select_related('fournisseur').order_by(
        'date_expiration', 'id'
    )

    aujourd_hui = timezone.localdate()

    # Séparer les lots encore valides des lots périmés
    lots_valides = lots.filter(date_expiration__gte=aujourd_hui)
    lots_perimes = lots.filter(date_expiration__lt=aujourd_hui)

    # Calculer le stock périmé
    stock_perime = lots_perimes.aggregate(
        total=Sum('quantite')
    )['total'] or 0

    # Calculer le stock physique total
    stock_physique = lots.aggregate(
        total=Sum('quantite')
    )['total'] or 0

    return render(request, 'produits/detail_produit.html', {
        'produit': produit,
        'lots_valides': lots_valides,
        'lots_perimes': lots_perimes,
        'stock_perime': stock_perime,
        'stock_physique': stock_physique,
        'aujourd_hui': aujourd_hui,
    })

@login_required(login_url='login')
def delete(request, id):
    if request == "POST":
        produit = get_object_or_404(Produit, id=id)
        produit.delete()
        return JsonResponse({'success': True, 'message':"Le produit à été supprimer avec succès"})
    return JsonResponse({'success': False, 'message': "Methode non autorisée"})

@login_required(login_url='login')
def liste_categories(request):
    categories = Categorie.objects.all()

    # Calculer le nombre de médicaments associés à chaque catégorie
    for categorie in categories:
        categorie.nombre_produits = categorie.produit_set.count()

    # Calculer le nombre total de médicaments
    nombre_produits = Produit.objects.count()

    return render(request, 'categories/liste_categories.html', {
        'categories': categories,
        'nombre_produits': nombre_produits,
    })

@login_required(login_url='login')
def ajouter_categorie(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, "Le nom de la catégorie est obligatoire.")

        elif Categorie.objects.filter(name__iexact=name).exists():
            messages.error(request, "Cette catégorie existe déjà.")

        else:
            Categorie.objects.create(name=name)
            messages.success(request, "Catégorie ajoutée avec succès.")
            return redirect('liste_categories')

    return render(request, 'categories/formulaire.html', {
        'titre': 'Ajouter une catégorie'
    })

@login_required(login_url='login')
def modifier_categorie(request, pk):
    categorie = get_object_or_404(Categorie, pk=pk)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, "Le nom de la catégorie est obligatoire.")

        elif Categorie.objects.filter(
            name__iexact=name
        ).exclude(pk=categorie.pk).exists():
            messages.error(request, "Cette catégorie existe déjà.")

        else:
            categorie.name = name
            categorie.save()
            messages.success(request, "Catégorie modifiée avec succès.")
            return redirect('liste_categories')

    return render(request, 'categories/formulaire.html', {
        'categorie': categorie,
        'titre': 'Modifier une catégorie'
    })

@login_required(login_url='login')
@user_passes_test(lambda user: user.is_superuser, login_url='dashboard')
@require_POST
def supprimer_categorie(request, pk):
    categorie = get_object_or_404(Categorie, pk=pk)

    try:
        categorie.delete()
        messages.success(request, "Catégorie supprimée avec succès.")

    except Exception:
        messages.error(
            request,
            "Impossible de supprimer cette catégorie : "
            "elle est peut-être associée à des médicaments."
        )

    return redirect('liste_categories')
# =========================================================
# FOURNISSEURS
# =========================================================

class ListeFournisseurs(LoginRequiredMixin, ListView):
    model = Fournisseur
    template_name = 'fournisseurs/liste_fournisseurs.html'
    context_object_name = 'fournisseurs'
    ordering = ['nom']

class AjouterFournisseur(LoginRequiredMixin, CreateView):
    model = Fournisseur
    form_class = FournisseurForm
    template_name = 'fournisseurs/formulaire.html'
    success_url = reverse_lazy('liste_fournisseurs')

class ModifierFournisseur(LoginRequiredMixin, UpdateView):
    model = Fournisseur
    form_class = FournisseurForm
    template_name = 'fournisseurs/formulaire.html'
    success_url = reverse_lazy('liste_fournisseurs')

class SupprimerFournisseur(LoginRequiredMixin, DeleteView):
    model = Fournisseur
    template_name = 'fournisseurs/confirmer_suppression.html'
    success_url = reverse_lazy('liste_fournisseurs')

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied(
                "Seul le propriétaire peut supprimer un fournisseur."
            )

        return super().dispatch(request, *args, **kwargs)


# =========================================================
# CLIENTS
# =========================================================

class ListeClients(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'clients/liste_clients.html'
    context_object_name = 'clients'
    ordering = ['nom']

class AjouterClient(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'clients/formulaire.html'
    success_url = reverse_lazy('liste_clients')

class ModifierClient(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'clients/formulaire.html'
    success_url = reverse_lazy('liste_clients')

class SupprimerClient(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'pharmacie/clients/confirmer_suppression.html'
    success_url = reverse_lazy('liste_clients')

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied(
                "Seul le propriétaire peut supprimer un client."
            )

        return super().dispatch(request, *args, **kwargs)
# GESTION DES LOTS
class ListeLots(LoginRequiredMixin, ListView):
    model = Lot
    template_name = 'lots/liste_lots.html'
    context_object_name = 'lots'
    ordering = ['date_expiration']

    def get_queryset(self):
        return Lot.objects.select_related(
            'produit',
            'fournisseur'
        ).order_by('date_expiration')
    
# Fonctions pour la gestion des lots
class AjouterLot(LoginRequiredMixin, CreateView):
    model = Lot
    form_class = LotCreateForm
    template_name = 'lots/formulaire.html'
    success_url = reverse_lazy('liste_lots')

    # Lorsqu'un lot est créé, on enregistre automatiquement un mouvement de stock correspondant.
    def form_valid(self, form):
        with transaction.atomic():

            response = super().form_valid(form)

            MouvementStock.objects.create(
                lot=self.object,
                type='entree',
                quantite=self.object.quantite,
                utilisateur=self.request.user,
                reference='Réception initiale du lot'
            )

        messages.success(
            self.request,
            "Le lot et son entrée de stock ont été enregistrés."
        )

        return response

class ModifierLot(LoginRequiredMixin, UpdateView):
    model = Lot
    form_class = LotUpdateForm
    template_name = 'lots/formulaire.html'
    success_url = reverse_lazy('liste_lots')

class SupprimerLot(LoginRequiredMixin, DeleteView):
    model = Lot
    template_name = 'lots/confirmer_suppression.html'
    success_url = reverse_lazy('liste_lots')

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied(
                "Seul le propriétaire peut supprimer un lot."
            )

        return super().dispatch(request, *args, **kwargs)

class ListeMouvements(LoginRequiredMixin, ListView):
    model = MouvementStock
    template_name = 'mouvements/liste_mouvements.html'
    context_object_name = 'mouvements'
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            MouvementStock.objects
            .select_related(
                'lot',
                'lot__produit',
                'utilisateur'
            )
            .order_by('-date')
        )

        type_mouvement = self.request.GET.get('type')
        if type_mouvement:
            queryset = queryset.filter(type=type_mouvement)

        return queryset

class AjouterMouvement(LoginRequiredMixin, FormView):
    template_name = 'mouvements/formulaire.html'
    form_class = MouvementStockForm
    success_url = reverse_lazy('liste_mouvements')

    def form_valid(self, form):
        lot_id = form.cleaned_data['lot'].pk
        type_mouvement = form.cleaned_data['type']
        sens = form.cleaned_data['sens']
        quantite = form.cleaned_data['quantite']
        reference = form.cleaned_data['reference']

        # La quantité est signée selon le sens choisi.
        quantite_signee = (
            quantite if sens == 'augmentation' else -quantite
        )

        try:
            with transaction.atomic():

                # Verrouiller le lot pendant l'opération.
                lot = Lot.objects.select_for_update().get(pk=lot_id)

                # Une perte ou une sortie ne peut pas dépasser le stock.
                if quantite_signee < 0 and abs(quantite_signee) > lot.quantite:
                    form.add_error(
                        'quantite',
                        f"Stock insuffisant. Quantité disponible : {lot.quantite}."
                    )
                    return self.form_invalid(form)

                # Modifier la quantité du lot.
                lot.quantite += quantite_signee
                lot.save(update_fields=['quantite'])

                # Enregistrer le mouvement correspondant.
                MouvementStock.objects.create(
                    lot=lot,
                    type=type_mouvement,
                    quantite=quantite_signee,
                    utilisateur=self.request.user,
                    reference=reference
                )

            messages.success(
                self.request,
                "Le mouvement de stock a été enregistré avec succès."
            )

            return super().form_valid(form)

        except Lot.DoesNotExist:
            form.add_error(
                'lot',
                "Le lot sélectionné n'existe plus."
            )
            return self.form_invalid(form)


class StockInsuffisant(Exception):
    """Erreur lorsque le stock disponible ne suffit pas."""
    pass

# Fonction pour enregistrer une vente avec plusieurs lignes de produits
@login_required(login_url='login')
def enregistrer_vente(request):

    produits = Produit.objects.filter(actif=True).order_by('name')

    if request.method == 'POST':

        form = AjoutVente(request.POST)
        formset = VenteFormSet(request.POST, prefix='lignes')

        if form.is_valid() and formset.is_valid():

            lignes = [
                ligne for ligne in formset.cleaned_data
                if ligne
                and not ligne.get('DELETE', False)
                and ligne.get('produit')
            ]

            if not lignes:
                formset._non_form_errors = formset.error_class([
                    "Ajoutez au moins un médicament à la vente."
                ])

                return render(request, 'ventes/ajouter_vente.html', {
                    'form': form,
                    'formset': formset,
                    'produits': produits
                })

            # Regrouper les quantités par médicament.
            # Cela évite de vendre deux fois le même stock
            # lorsque le médicament apparaît sur plusieurs lignes.
            quantites = {}

            for ligne in lignes:
                produit = ligne['produit']
                quantite = ligne['quantite']

                quantites[produit.pk] = (
                    quantites.get(produit.pk, 0) + quantite
                )

            try:

                with transaction.atomic():

                    vente = Vente.objects.create(
                        client=form.cleaned_data.get('client'),
                        vendeur=request.user,
                        total=Decimal('0.00')
                    )

                    total_vente = Decimal('0.00')

                    # Traiter les produits dans un ordre stable.
                    for produit_id in sorted(quantites):

                        quantite_restante = quantites[produit_id]

                        produit = Produit.objects.get(
                            pk=produit_id,
                            actif=True
                        )

                        # Lots valides classés selon FEFO.
                        lots = list(
                            Lot.objects.select_for_update()
                            .filter(
                                produit=produit,
                                quantite__gt=0,
                                date_expiration__gte=timezone.localdate()
                            )
                            .order_by('date_expiration', 'id')
                        )

                        stock_disponible = sum(
                            lot.quantite for lot in lots
                        )

                        if stock_disponible < quantite_restante:
                            # Calculer la quantité qui existe dans les lots déjà périmés.
                            stock_perime = sum(
                                Lot.objects.filter(
                                    produit=produit,
                                    quantite__gt=0,
                                    date_expiration__lt=timezone.localdate()
                                ).values_list('quantite', flat=True)
                            )

                            message_erreur = (
                                f"Stock vendable insuffisant pour {produit}. "
                                f"Stock disponible non périmé : {stock_disponible}. "
                                f"Quantité demandée : {quantite_restante}."
                            )

                            if stock_perime > 0:
                                message_erreur += (
                                    f" Attention : {stock_perime} unité(s) sont périmées "
                                    f"et ne peuvent pas être vendues."
                                )

                            raise StockInsuffisant(message_erreur)

                        # Répartition automatique entre les lots.
                        for lot in lots:

                            if quantite_restante == 0:
                                break

                            quantite_vendue = min(
                                lot.quantite,
                                quantite_restante
                            )

                            # Déduction du stock.
                            lot.quantite -= quantite_vendue

                            lot.save(update_fields=['quantite'])

                            # Enregistrement de la ligne de vente.
                            ligne_vente = LigneVente.objects.create(
                                vente=vente,
                                produit=produit,
                                lot=lot,
                                quantite=quantite_vendue,
                                prix_unitaire=produit.prix_vente
                            )

                            # Calcul du sous-total.
                            total_vente += (
                                ligne_vente.sous_total
                            )

                            # Enregistrement du mouvement négatif.
                            MouvementStock.objects.create(
                                lot=lot,
                                type='vente',
                                quantite=-quantite_vendue,
                                utilisateur=request.user,
                                reference=f"Vente n°{vente.pk}"
                            )

                            quantite_restante -= quantite_vendue

                    # Enregistrement du montant total.
                    vente.total = total_vente
                    vente.save(update_fields=['total'])

                messages.success(
                    request,
                    "La vente a été enregistrée avec succès."
                )

                return redirect(
                    'detail_vente',
                    pk=vente.pk
                )

            except StockInsuffisant as erreur:

                formset._non_form_errors = formset.error_class([str(erreur)])

            except Produit.DoesNotExist:

                formset._non_form_errors = formset.error_class([
                    "Un médicament sélectionné n'est plus disponible."
                ])
            except ValidationError as erreur:
                formset._non_form_errors = formset.error_class(
                    erreur.messages
                )

    else:
        form = AjoutVente()
        formset = VenteFormSet(prefix='lignes')

    return render(
        request,
        'ventes/ajouter_vente.html',
        {
            'form': form,
            'formset': formset,
            'produits': produits
        }
    )
# Fonction pour afficher le détail d'une vente (Facture)
class DetailVente(LoginRequiredMixin, DetailView):
    model = Vente
    template_name = 'ventes/facture.html'
    context_object_name = 'vente'

    def get_queryset(self):
        return Vente.objects.select_related(
            'client',
            'vendeur'
        ).prefetch_related(
            'lignes__produit',
            'lignes__lot'
        )
# Fonction pour afficher la liste des ventes
class ListeVentes(LoginRequiredMixin, ListView):
    model = Vente
    template_name = 'ventes/liste_ventes.html'
    context_object_name = 'ventes'
    login_url = 'login'
    ordering = ['-date']
    paginate_by = 15

    def get_queryset(self):
        return Vente.objects.select_related(
            'client',
            'vendeur'
        ).prefetch_related(
            'lignes'
        ).order_by('-date')
    
class Alertes(LoginRequiredMixin, TemplateView):
    template_name = "alertes.html"

    def get_context_data(self, **kwargs):
        contexte = super().get_context_data(**kwargs)

        perimes, proches = _lots_en_alerte()
        produits = _produits_en_alerte()

        contexte.update({
            "lots_perimes": perimes,
            "lots_proches": proches,

            "ruptures": produits.filter(
                Q(stock_actuel=0) | Q(stock_actuel__isnull=True)
            ).order_by("name"),

            "stock_bas": produits.filter(
                stock_actuel__gt=0,
                stock_actuel__lte=F("seuil_alerte")
            ).order_by("stock_actuel", "name"),

            "seuil_jours": SEUIL_PEREMPTION_JOURS,
        })

        return contexte