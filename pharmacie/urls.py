from django.urls import path

from utilisateurs import views
from .views import *

urlpatterns = [
    path('', dashboard, name="dashboard"),
    path('liste-produit/', ListeProduits.as_view(), name="liste_produit"),
    path('ajout-un-produit/',  AjoutProduit.as_view(), name="ajout_produit"),
    path('modifier/<int:pk>/',  modifier.as_view(), name="modifier"),
    path('supprimer/<int:id>/', delete, name="supprimer"),
    path('detail/<int:pk>/', detail.as_view(), name="detail"),
    path('recherche/', search, name="recherche"),
    path('ajoutvente/<int:id>/', VenteProduits, name="ajoutvente"),
    path('enregistrement-recu/<int:id>/', saverecu, name="saverecu"),
    path('creer_facture/<int:sale_id>/', facture, name="creer_facture"),
    path("alertes/", Alertes.as_view(), name="alertes"),

    # CLIENTS
    path('clients/', ListeClients.as_view(), name='liste_clients'),
    path('clients/ajouter/', AjouterClient.as_view(), name='ajouter_client'),
    path('clients/<int:pk>/modifier/', ModifierClient.as_view(), name='modifier_client'),
    path('clients/<int:pk>/supprimer/', SupprimerClient.as_view(), name='supprimer_client'),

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
        
    # path('', home, name='home'),
    # path('ajout/', ajout_produit, name="ajout_produit"),
    # path('modification/<int:id>/', update, name="modifier"),
]