from django.urls import path

from utilisateurs import views
from .views import *

urlpatterns = [
    path('', dashboard, name="dashboard"),
    path('dashboard/exporter-excel/', exporter_dashboard_excel, name='exporter_dashboard_excel'),

    path('liste-produit/', ListeProduits.as_view(), name="liste_produit"),
    path('ajout-un-produit/',  AjoutProduits.as_view(), name="ajout_produit"),
    path('produits/<int:pk>/detail/', detail_produit, name='detail_produit'),
    path('modifier/<int:pk>/',  modifier.as_view(), name="modifier_produit"),
    path('produits/<int:pk>/supprimer/',  SupprimerProduit.as_view(), name="supprimer_produit"),
    
    path('supprimer/<int:id>/', delete, name="supprimer"),

    path("alertes/", Alertes.as_view(), name="alertes"),

    # CLIENTS
    path('clients/', ListeClients.as_view(), name='liste_clients'),
    path('clients/ajouter/', AjouterClient.as_view(), name='ajouter_client'),
    path('clients/<int:pk>/modifier/', ModifierClient.as_view(), name='modifier_client'),
    path('clients/<int:pk>/supprimer/', SupprimerClient.as_view(), name='supprimer_client'),

    # CATEGORIES
    path('categories/', liste_categories, name='liste_categories'),
    path('categories/ajouter/', ajouter_categorie, name='ajouter_categorie'),
    path('categories/<int:pk>/modifier/', modifier_categorie, name='modifier_categorie'),
    path('categories/<int:pk>/supprimer/', supprimer_categorie, name='supprimer_categorie'),

    # FOURNISSEURS
    path('fournisseurs/', ListeFournisseurs.as_view(), name='liste_fournisseurs'),
    path('fournisseurs/ajouter/', AjouterFournisseur.as_view(), name='ajouter_fournisseur'),
    path('fournisseurs/<int:pk>/modifier/', ModifierFournisseur.as_view(), name='modifier_fournisseur'),
    path('fournisseurs/<int:pk>/supprimer/', SupprimerFournisseur.as_view(), name='supprimer_fournisseur'),

    # LOTS
    path('lots/', ListeLots.as_view(), name='liste_lots'),
    path('lots/ajouter/', AjouterLot.as_view(),name='ajouter_lot'),
    path('lots/<int:pk>/modifier/', ModifierLot.as_view(), name='modifier_lot'),
    path('lots/<int:pk>/supprimer/', SupprimerLot.as_view(), name='supprimer_lot'),

    # MOUVEMENTS STOCK
    path('mouvements/', ListeMouvements.as_view(), name='liste_mouvements'),
    path('mouvements/ajouter/', AjouterMouvement.as_view(), name='ajouter_mouvement'),

    # VENTES
    path('ventes/ajouter/', enregistrer_vente, name='ajouter_vente'),
    path('ventes/<int:pk>/facture/', DetailVente.as_view(), name='detail_vente'),
    path('ventes/', ListeVentes.as_view(),name='liste_ventes'),
    # path('', home, name='home'),
    # path('ajout/', ajout_produit, name="ajout_produit"),
    # path('modification/<int:id>/', update, name="modifier"),
]