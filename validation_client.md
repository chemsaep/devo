# Mécanisme de Validation Client

Ce document décrit l'implémentation du processus de validation des devis ("Bon pour accord") mis en place dans l'interface de gestion interne.

## 1. Suivi Interne du Statut (Interface Utilisateur)

L'accord de la partie requérante nécessite un outil de suivi afin de permettre à l'administrateur de facilement distinguer un devis signé d'un devis en attente de retour.

*   **Bases de données (`db_manager.py`) :** 
    *   La table historique `quotes_history` inclut dorénavant l'attribut dynamique `status`. 
    *   Par défaut, un nouveau devis est assigné à l'état `"En attente"`.
    *   Les transactions SQL ont été adaptées avec ajout d'une requête de mise à jour (`UPDATE`) pour ce champ cible.
*   **Tableau de bord (`devo_pro.py`) :**
    *   La section **"Historique des Devis"** récupère la valeur actuelle de cet indicateur en base de données pour en afficher une représentation graphique colorée (⏳ "En attente", ✅ "Validé", ou ❌ "Refusé").
    *   L'administrateur de l'application dispose d'un menu déroulant interactif pour basculer ce statut à tout moment, par exemple lors de la réception effective du compte de signature ou de l'acompte.
