from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import *
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from datetime import datetime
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
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from .models import Client, Fournisseur
from .forms import *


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


class ListeProduits(LoginRequiredMixin, ListView):
#   # utilisation  du templates
    template_name = 'liste_produits.html'
#   # récupération du produit dans la base de données
    queryset = Produit.objects.all()


class AjoutProduit(LoginRequiredMixin, CreateView):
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
def delete(request, id):
    if request == "POST":
        produit = get_object_or_404(Produit, id=id)
        produit.delete()
        return JsonResponse({'success': True, 'message':"Le produit à été supprimer avec succès"})
    return JsonResponse({'success': False, 'message': "Methode non autorisée"})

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
    
class detail(LoginRequiredMixin, DetailView):
    model = Produit
    template_name = 'detail.html' 


@login_required(login_url='login')
def search(request):
    query = request.GET.get('produit')
    donnees = Produit.objects.filter(name__icontains=query)
    return render(request, 'search.html', {'donnees': donnees})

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
    
class AjouterLot(LoginRequiredMixin, CreateView):
    model = Lot
    form_class = LotCreateForm
    template_name = 'lots/formulaire.html'
    success_url = reverse_lazy('liste_lots')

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
#fonction pour la vente 
def VenteProduits(request, id):
    produit = get_object_or_404(Produit, id=id)
    message = None

    if request.method == "POST":
        form = AjoutVente(request.POST)

        if form.is_valid():
            quantite = form.cleaned_data["quantite"]
            customer = form.cleaned_data["customer"]

            if quantite > produit.quantite:
                messages.error(request, "la quantité demandée est supérieure à votre stock")
            
            else:
                customer, _ =Client.objects.get_or_create(name = customer)
                total_amount = produit.price * quantite

                #créer la vente avec l'instance Customer 
                sale = Vente(produit = produit, quantite= quantite, total_amount=total_amount, customer=customer)
                sale.save()

                produit.quantite -= quantite
                produit.save()

                return redirect('creer_facture', sale_id = sale.id)
        else:
            messages.error(request, "Formulaire invalide !")
    else:
        form = AjoutVente()
        
        if produit.quantite <= 5 and not message:
            message = "Attention, stock est trop bas !"
    return render(request, 'formulaire-vente.html', {'produit': produit, 'form':form, 'message':message})

#fonction pour le récu
def saverecu(request, id):
    vente = get_object_or_404(Vente, id=id)

    facture = Facture_client(
        produit = vente.produit,
        customer = vente.customer,
        quantite = vente.quantite,
        total_amount = vente.total_amount,
        sale_date = vente.sale_date
    )

    facture.save()
    message = "Réçu enregistré avec succès pour la vente {}".format(id)
    return redirect("creer_facture", sale_id = id)

#fonction pour la facture
def facture(request, sale_id):
    sale = get_object_or_404(Vente, id = sale_id)
    # facture = get_object_or_404(Facture_client, id = sale_id)
    # customer = get_object_or_404(Customer, id = sale_id)
    # message = "Réçu enregistré avec succès pour la vente {}".format(sale_id)

    context = {
        'produit': sale.produit.name,
        'customer': sale.customer,
        'quantite': sale.quantite,
        'total_amount': sale.total_amount,
        'sale': sale.id,
        'price': sale.produit.price,
        'date_achat': sale.sale_date
    }
    return render(request, 'facture-client.html', context)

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