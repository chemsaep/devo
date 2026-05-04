# Création du Tableau de Bord (Dashboard)

Ce document décrit techniquement l'implémentation de la nouvelle page de statistiques commerciales dans l'application `devo_pro.py`.

## 1. Routage et Navigation
Pour créer cette nouvelle vue, le menu latéral (sidebar) a tout d'abord été mis à jour.
*   **Composant concerné :** L'élément d'interface globale `st.radio("Navigation", [...])` a été révisé pour inclure la nouvelle proposition de route `"Tableau de bord"`.
*   **Logique de contrôle :** J'ai initié un nouveau bloc conditionnel de gestion de page avec la propriété `elif page == "Tableau de bord":`. Ce bloc structure l'entièreté de la disposition graphique du Dashboard.

## 2. Traitement des Données de l'Architecture (Data Mining)
Toutes les statistiques reposent sur l'interrogation de l'historique complet enregistré.
*   **Requête initiale :** Le code invoque au début du bloc la fonction `db.get_quotes_history(user_id)` depuis `db_manager.py`. Elle rapatrie les devis historiques sous forme de liste de dictionnaires.
*   **Filtrage en mémoire Python :** Les objets de dictionnaire récupérés sont ensuite triés, découpés et stockés séparément via des *"Compréhensions de Liste"* conditionnelles optimisées. 
    *   Exemple pour extraire les devis acceptés : `devis_acceptes = [q for q in history if q.get('status') == 'Validé']`
    *   Exemple pour les devis refusés : `devis_refuses = [q for q in history if q.get('status') == 'Refusé']`
*   **Comptage mathématique :** Les longueurs respectives de ces listes de données permettent d'incrémenter le volume métier via un simple `len(liste)`.

## 3. Rendu Graphique (Composants Métriques)
Pour le design macro-économique, Streamlit propose un composant interactif pertinent (`st.metric`) qui a été couplé avec le mode colonnes.

*   **Couche Volumétrie des Devis :** Je déclare 4 objets colonnes `col1, col2, col3, col4 = st.columns(4)`. À l'intérieur de chacun, l'application exécute un `st.metric("Label", valeur)` hébergeant les variables de comptage mathématique susmentionnées. Ce qui génère à l'écran un rendu asynchrone dynamique 4 blocs.
*   **Couche Calcul du Chiffre d'Affaires (CA) :** 
    *   Avant l'affichage graphique, le `ca_projete` est calculé avec un mapping combinatoire agrégeant les totaux : `sum([float(q['total_ht']) for q in devis_acceptes])`.
    *   D'abord placé en colonnes fractionnées via des subdivisions (`st.columns(2)`), le code a été modifié (suite à réajustement) afin d'imprimer la donnée "CA Généré" en mono-colonne pour bénéficier de toute l'attention visuelle.
    *   L'intégration se fait via `st.metric("CA Généré (Devis Validés) HT", f"{ca_projete:,.2f} €")` qui assure un formatage mathématique propre lisant les millier.
