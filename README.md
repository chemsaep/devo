# 🥐 Guide de démarrage (Projet Devo - BTS SIO)

Ce guide pas-à-pas est destiné à vous accompagner pour le premier lancement et la génération de votre premier devis personnalisé.

---

## 🚀 Étape 1 : Lancer le Site & Créer un compte
1. Assurez-vous d'avoir installé les dépendances via `pip install -r requirements.txt`.
2. Lancez l'application depuis votre terminal à la racine du projet :
   ```bash
   streamlit run devo_pro.py
   ```
3. L'application s'ouvre dans votre navigateur sur `http://localhost:8501`.
4. **Pour se connecter :**
   - Déroulez la section **"Créer un compte Classique"**.
   - Créez un identifiant : **test** (avec le mot de passe de votre choix).
   - Cliquez sur "S'inscrire".
   - **⚠️ IMPORTANT :** Une fois le message de succès affiché, **actualisez la page** du navigateur avant d'utiliser vos identifiants pour vous connecter.

---

## 🎨 Étape 2 : Configurer "Mon Espace Perso"
1. Dans le menu latéral de gauche, sélectionnez **"Mon Espace Perso"**.
2. Dans la section **Mon Logo** :
   - Cliquez sur "Charger un logo" et sélectionnez le fichier **`logo.JPG`**.
   - Cochez la position du logo : **Droite**.
   - Dans "Ajustement fin (mm)", réglez le **Décalage X** sur **-10** et le **Décalage Y** sur **9**.
3. Remplissez vos coordonnées de société si vous le souhaitez.
4. Cliquez sur le bouton bleu **"💾 Enregistrer mes informations"**.

---

## 🖼️ Étape 3 : Ajouter un Fond de Devis
1. Dans le menu de gauche, revenez sur l'onglet **"Devis & Catalogue"**.
2. Tout en bas du menu latéral, cherchez la section **"🖼️ Fond PDF"**.
3. Cliquez et importez le fichier **`fond test .png`**.

---

## 👥 Étape 4 : Enregistrer un Client (Nouveau !)
1. Dans le menu latéral de gauche, sélectionnez **"Mes Clients"**.
2. Remplissez le formulaire d'ajout (Nom, Email, Tel, Adresse).
3. Cliquez sur **"Enregistrer le client"**. Votre client apparaît désormais dans la liste.

---

## 📝 Étape 5 : Pré-remplir les Infos Client
1. Sur la page principale **"Devis & Catalogue"**, cherchez le menu déroulant **"Choisir un client enregistré"**.
2. Sélectionnez le client que vous venez de créer : ses coordonnées s'affichent automatiquement dans le champ texte !

---

## 🛒 Étape 6 : Sélectionner les articles
1. Dans la colonne centrale **"2. Commande"**, restez sur l'onglet **"🛒 Catalogue"**.
2. Dans les tableaux (ex: Catalogue Général), **cochez** les produits (colonne "Ajout") que vous souhaitez inclure.
3. Modifiez les quantités et les options directement dans le tableau.
4. Cliquez sur le bouton **"➕ Ajouter TOTALE sélection au devis"**.

---

## 📩 Étape 7 : Télécharger et Archiver le Devis
1. En bas à droite, cliquez sur **"📩 Télécharger et Archiver le PDF"**.
2. Le PDF se télécharge sur votre ordinateur ET une copie est sauvegardée dans le dossier `history/` du projet.

---

## 📜 Étape 8 : Consulter l'Historique (Nouveau !)
1. Dans le menu latéral de gauche, sélectionnez **"Historique Devis"**.
2. Vous y retrouverez la trace de tous vos devis passés, avec la date, le prix TTC et un bouton pour **re-télécharger** l'original à tout moment.

---
*Réalisé par Chamsdine Niang.*
