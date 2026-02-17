from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import re
import os
import tempfile
import json
import shutil
from fpdf import FPDF
from PIL import Image, ImageDraw

# --- CONFIGURATION API ---
app = FastAPI(title="Devo API", description="Backend pour génération de devis")

# ⚠️ CRUCIAL POUR LE WEB : Autoriser le Frontend à parler au Backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En prod, on mettrait l'URL précise du site. "*" = tout le monde (dev).
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CHARGEMENT DU CATALOGUE ---
try:
    df_catalogue = pd.read_csv("catalogue.csv")
    # On s'assure que les colonnes sont propres
    if 'Produit' not in df_catalogue.columns or 'Prix' not in df_catalogue.columns:
        raise Exception("Colonnes manquantes")
except Exception as e:
    print(f"Attention: Problème avec catalogue.csv ({e}). Catalogue vide chargé.")
    df_catalogue = pd.DataFrame(columns=["Produit", "Prix"])

# --- MODÈLE DE DONNÉES (Ce qu'on reçoit du site web) ---
class TextInput(BaseModel):
    text: str

# --- MOTEUR PDF (Ton code original adapté) ---
class FusionIA(FPDF):
    def __init__(self, bg_path=None):
        super().__init__()
        self.bg_path = bg_path

    def header(self):
        # Fond Image
        if self.bg_path and os.path.exists(self.bg_path):
            try:
                self.image(self.bg_path, x=0, y=0, w=210, h=297)
            except: pass
        else:
            self.set_fill_color(245, 245, 245)
            self.rect(0, 0, 210, 297, 'F')

        # Titre
        self.set_y(25)
        self.set_font('Times', '', 45)
        self.set_text_color(80, 80, 80)
        self.cell(0, 15, "D E V I S", 0, 1, 'C')

        # Sous-titre
        self.set_font('Times', 'I', 14)
        self.set_text_color(50, 50, 50)
        self.cell(0, 10, "Wassah Event - Des événements sur-mesure", 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-20)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, "Document généré par Devo Pro (BTS SIO Project)", 0, 0, 'C')

def traiter_image_fond(upload_file):
    """Traite l'image reçue pour ajouter le calque blanc transparent"""
    try:
        # Créer un fichier temporaire pour l'image brute
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_raw:
            shutil.copyfileobj(upload_file.file, tmp_raw)
            raw_path = tmp_raw.name

        img = Image.open(raw_path).convert("RGBA")
        img = img.resize((1500, 2121), Image.Resampling.LANCZOS) # Format A4 haute def

        # Calque blanc transparent
        overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        # Rectangle central
        margin_x = int(1500 * 0.08) # 8% de marge
        margin_y = int(2121 * 0.05)
        draw.rectangle(
            [margin_x, margin_y, 1500 - margin_x, 2121 - margin_y],
            fill=(250, 250, 250, 210) # Blanc très opaque (210/255)
        )

        final_img = Image.alpha_composite(img, overlay).convert("RGB")

        # Sauvegarde image traitée
        processed_path = raw_path.replace(".jpg", "_processed.jpg")
        final_img.save(processed_path, quality=90)

        # Nettoyage fichier brut
        os.unlink(raw_path)

        return processed_path
    except Exception as e:
        print(f"Erreur image: {e}")
        return None

# --- ENDPOINTS API (Les portes d'entrée) ---

@app.post("/analyser")
def analyser_texte(data: TextInput):
    """Reçoit du texte brut, renvoie un panier JSON structuré"""
    print(f"Recu: {data.text}")

    lignes = data.text.split('\n')
    panier = []

    for l in lignes:
        # Regex pour trouver "2 tables" ou "10 chaises"
        match = re.search(r'(\d+)', l)
        if match:
            qte = int(match.group(1))
            # Nettoyage du nom (enlève les chiffres et tirets)
            nom_brut = re.sub(r'[-\d+]', '', l).strip()

            prix = 0.0
            nom_final = nom_brut

            # Recherche intelligente dans le catalogue
            if not df_catalogue.empty:
                for _, row in df_catalogue.iterrows():
                    # Si le mot du catalogue est dans la ligne client (insensible à la casse)
                    if str(row['Produit']).lower() in nom_brut.lower() or nom_brut.lower() in str(row['Produit']).lower():
                        prix = float(row['Prix'])
                        nom_final = row['Produit']
                        break

            panier.append({
                "designation": nom_final,
                "qte": qte,
                "prix_unit": prix,
                "total": prix * qte
            })

    return {"resultat": panier}

@app.post("/generer-pdf")
def generer_pdf(
    info_client: str = Form(...),
    panier_json: str = Form(...),
    image: UploadFile = File(None)
):
    """Génère le PDF final et le renvoie au navigateur"""

    # 1. Gestion de l'image de fond
    bg_path = None
    if image:
        bg_path = traiter_image_fond(image)

    # 2. Parsing du panier (reçu en string JSON)
    try:
        panier = json.loads(panier_json)
    except:
        panier = []

    # 3. Calcul Total
    total_ttc = sum(item['total'] for item in panier)

    # 4. Création PDF
    pdf = FusionIA(bg_path=bg_path)
    pdf.add_page()

    # Infos Client
    pdf.set_y(60)
    pdf.set_font("Helvetica", 'B', 12)
    pdf.cell(0, 10, "Informations Client :", 0, 1, 'L')
    pdf.set_font("Helvetica", '', 11)

    # Gestion des sauts de ligne client
    for ligne in info_client.split('\n'):
        safe_txt = ligne.encode('latin-1', 'replace').decode('latin-1')
        pdf.cell(0, 6, safe_txt, 0, 1, 'L')

    pdf.ln(10)

    # Tableau Panier
    pdf.set_fill_color(230, 230, 230)
    pdf.set_font("Helvetica", 'B', 10)
    pdf.cell(100, 10, "Désignation", 1, 0, 'C', 1)
    pdf.cell(30, 10, "Qté", 1, 0, 'C', 1)
    pdf.cell(30, 10, "Prix Unit.", 1, 0, 'C', 1)
    pdf.cell(30, 10, "Total", 1, 1, 'C', 1)

    pdf.set_font("Helvetica", '', 10)
    for item in panier:
        nom = item['designation'].encode('latin-1', 'replace').decode('latin-1')
        pdf.cell(100, 10, nom, 1)
        pdf.cell(30, 10, str(item['qte']), 1, 0, 'C')
        pdf.cell(30, 10, f"{item['prix_unit']} E", 1, 0, 'R')
        pdf.cell(30, 10, f"{item['total']} E", 1, 1, 'R')

    # Total Final
    pdf.ln(5)
    pdf.set_font("Helvetica", 'B', 14)
    pdf.cell(0, 10, f"TOTAL A PAYER : {total_ttc:.2f} EUR", 0, 1, 'R')

    # Nettoyage fichier image temporaire
    if bg_path and os.path.exists(bg_path):
        os.unlink(bg_path)

    # Renvoi du PDF
    pdf_bytes = pdf.output(dest='S').encode('latin-1', 'replace')
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=devis_devo.pdf"}
    )