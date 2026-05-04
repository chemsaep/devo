# Implémentation des Réductions Commerciales

Ce document détaille les solutions techniques qui ont été mises en place au sein du projet (`devo_pro.py`) pour répondre aux besoins de réductions commerciales. Les modifications ont été faites au niveau des DataFrames et de l'interface Streamlit.

## a) Réduction par quantité de produits (Système de seuils)

*   **Solution technique :** Ajout d'un système de règles conditionnelles via un menu de contrôle (expander) "🎁 Appliquer une réduction par quantité" au-dessus du devis final.
*   **Implémentation :**  L'application dispose de deux champs pour paramétrer la règle : le `Seuil de quantité` (ex: >= 10) et la `Remise (%)`. Lors du clic sur "Appliquer aux lignes", Pandas applique de manière conditionnelle (`mask`) la valeur de la remise ciblée sur l'ensemble des produits du `panier_df` qui respectent la condition de quantité sans altérer les autres lignes.

## b) Réduction spécifique à un produit

*   **Solution technique :** Intégration d'une nouvelle colonne active dans le tableau interactif d'édition de commande.
*   **Implémentation :** Une colonne `Remise (%)` a été ajoutée directement dans le gestionnaire interactif `st.data_editor` du devis final. Les montants peuvent y être édités à la volée. Lors de la génération des calculs `Total HT`, une formule récupère cette nouvelle colonne et calcule dynamiquement le nouveau prix de la ligne (`prix unitaire * (1 - remise/100) * quantité`). De plus, le moteur d'impression PDF (`generer_rendu_ia`) a été modifié de sorte que les produits avec une remise non nulle héritent d'une balise visuelle sur le PDF de type `[Remise -X%]`.

## c) Réduction globale pour un client donné

*   **Solution technique :** Implémentation d'un champ de déduction au bas de l'éditeur de commande avant les données de synthèses récapitulatives.
*   **Implémentation :** Le champ numérique interactif `Remise Globale sur le Devis (%)` permet l'application d'un taux préférentiel. En Python, le `Total HT` standard consolidé est initialement calculé après la compilation de tous les articles. Ensuite, le script va le recouper et lui amputer le pourcentage spécifié dans le champ globale avant de générer la `TVA`. Sur le document final, conditionnellement à sa présence, la variable globale injectera une nouvelle ligne descriptive du type `Remise globale déduite : X %` sur le pied de page du devis rendu.
