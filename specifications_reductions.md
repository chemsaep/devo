# Spécifications - Réductions Commerciales

Ce document récapitule les demandes d'évolution concernant la gestion des réductions commerciales pour l'édition des devis.

## 1. Catégories de réductions 

L'application doit permettre l'application de réductions commerciales sur les devis selon 3 modalités différentes :

### a) Réduction par quantité de produits (Système de seuils)
*   **Description :** La réduction s'applique en fonction d'une quantité variable de produits commandés.
*   **Mécanisme :** Le système doit pouvoir gérer des paliers (seuils). Plus la quantité d'un produit commandé augmente (et franchit ces seuils), plus la réduction accordée peut être importante.

### b) Réduction spécifique à un produit
*   **Description :** La réduction s'applique directement et d'office sur un produit donné du catalogue.
*   **Mécanisme :** Application d'un taux de remise ou d'un montant fixe en moins, peu importe la quantité ou le client (lorsque le produit est ajouté au devis).

### c) Réduction globale pour un client donné
*   **Description :** La réduction s'applique sur le montant total du devis, de manière personnalisée pour un client spécifique.
*   **Mécanisme :** Liée au profil du client (par exemple : conditions tarifaires spéciales, fidélité, etc.), cette réduction diminue le net à payer de l'ensemble de la facture/du devis.
