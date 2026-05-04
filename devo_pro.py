import streamlit as st
import pandas as pd
import re
from fpdf import FPDF
import tempfile
import os
from PIL import Image, ImageDraw
import db_manager as db

# --- 1. CONFIGURATION ---
st.set_page_config(page_title="Devo Pro", layout="wide", page_icon="🥐")

# Initialisation DB (Always run to ensure migrations)
db.init_db()

# --- UTILS AUTH ---
def login_form():
    st.markdown("""
    <div style="display:flex; justify-content:center; align-items:center; height:100px;">
        <h1 style='color:#6c5ce7;'>🥐 Bienvenue sur Devo Pro</h1>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login"):
            username = st.text_input("Identifiant")
            password = st.text_input("Mot de passe", type="password")
            submitted = st.form_submit_button("Se connecter", use_container_width=True)
            
            if submitted:
                if username and password:
                    user_id = db.authenticate_user(username, password)
                    if user_id:
                        st.session_state['logged_in'] = True
                        st.session_state['user_id'] = user_id
                        st.session_state['username'] = username
                        st.rerun()
                    else:
                        st.error("Identifiants incorrects.")

        # --- GOOGLE AUTH SIMULATION ---
        st.markdown("<p style='text-align:center;'>OU</p>", unsafe_allow_html=True)
        
        # NOTE: Real Google Auth requires Client ID/Secret and redirects.
        # This is a SIMPLIFIED DEMO version requested by user ("si pas trop complexe").
        # In a real app, use `streamlit-authenticator` or OAuth flow.
        if st.button("🔵 Se connecter avec Google (Simulation)", use_container_width=True):
            # This simulates a successful OAuth callback for a demo user
            fake_google_email = "demo.google@gmail.com"
            user_id = db.get_or_create_google_user(fake_google_email)
            
            st.session_state['logged_in'] = True
            st.session_state['user_id'] = user_id
            st.session_state['username'] = "Demo Google User"
            st.success("Connexion Google réussie !")
            st.rerun()

        with st.expander("Créer un compte Classique"):
            new_user = st.text_input("Nouvel Identifiant")
            new_pass = st.text_input("Nouveau Mot de passe", type="password")
            if st.button("S'inscrire"):
                if new_user and new_pass:
                    if db.create_user(new_user, new_pass):
                        st.success("Compte créé ! Connectez-vous.")
                    else:
                        st.error("Ce nom d'utilisateur existe déjà.")

# --- MOTEUR PDF ---
class FusionIA(FPDF):
    def __init__(self, bg_path=None, user_profile=None):
        super().__init__()
        self.bg_path = bg_path
        self.user_profile = user_profile or {}

    def header(self):
        if self.bg_path and os.path.exists(self.bg_path):
            try:
                self.image(self.bg_path, x=0, y=0, w=210, h=297)
            except: pass
        else:
            self.set_fill_color(245, 245, 245)
            self.rect(15, 15, 180, 267, 'F') 
        
        self.set_y(25) 
        self.set_font('Times', '', 45) 
        self.set_text_color(80, 80, 80)
        self.cell(0, 15, "D E V I S", 0, 1, 'C')
        
        self.set_font('Times', 'I', 14)
        self.set_text_color(50, 50, 50) 
        
        # Use profile data
        company = self.user_profile.get('company_name')
        if not company:
             company = st.session_state.get('username', 'Pro').title() + " Events"
        
        self.cell(0, 10, f"{company}", 0, 1, 'C')

        # Slogan if exists
        slogan = self.user_profile.get('slogan')
        if slogan:
            font_family = self.user_profile.get('slogan_font', 'Times')
            self.set_font(font_family, 'I', 11)
            self.set_text_color(100, 100, 100)
            self.cell(0, 6, f"{slogan}", 0, 1, 'C')
        
        self.set_draw_color(100, 100, 100)
        self.set_line_width(0.3)
        # Shortened Line (60 to 150)
        self.line(60, self.get_y()+2, 150, self.get_y()+2)

        # --- LOGO RENDERING ---
        logo_path = self.user_profile.get('logo_path')
        logo_pos = self.user_profile.get('logo_position', 'Gauche')
        # Offsets
        off_x = self.user_profile.get('logo_offset_x', 0)
        off_y = self.user_profile.get('logo_offset_y', 0)
        
        if logo_path and os.path.exists(logo_path):
            try:
                # Calculate dimensions for background patch
                with Image.open(logo_path) as img:
                    w_px, h_px = img.size
                    aspect = h_px / w_px
                
                logo_w = 30
                logo_h = logo_w * aspect
                
                # Base Position
                if logo_pos == "Gauche":
                    base_x = 15
                    base_y = 15
                else: # Droite
                    base_x = 165
                    base_y = 15
                
                # Apply offsets
                final_x = base_x + off_x
                final_y = base_y + off_y

                # Draw white background patch to hide underlying background elements and overlapping lines
                self.set_fill_color(255, 255, 255)
                self.rect(final_x, final_y, logo_w, logo_h, 'F')
                
                # Draw Logo
                self.image(logo_path, x=final_x, y=final_y, w=logo_w)
            except:
                pass
        
        self.ln(10)

    def footer(self):
        self.set_y(-20)
        self.set_font('Helvetica', 'I', 7)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, "Document généré par Devo ", 0, 0, 'C')

def generer_rendu_ia(info_client, df_panier, total_ht_val, uploaded_bg_file, user_profile=None, remise_globale=0.0):
    bg_path = None
    if uploaded_bg_file:
        try:
            img = Image.open(uploaded_bg_file).convert("RGBA")
            img = img.resize((1500, 2121), Image.Resampling.LANCZOS)
            overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
            draw = ImageDraw.Draw(overlay)
            margin_x = int(1500 * (15 / 210))
            margin_y = int(2121 * (15 / 297))
            draw.rectangle(
                [margin_x, margin_y, 1500 - margin_x, 2121 - margin_y], 
                fill=(245, 245, 245, 170) 
            )
            final_img = Image.alpha_composite(img, overlay).convert("RGB")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
                final_img.save(temp_file.name, format="JPEG", quality=95)
                bg_path = temp_file.name
        except Exception as e:
            st.error(f"Erreur image : {e}")
    
    pdf = FusionIA(bg_path=bg_path, user_profile=user_profile)
    pdf.add_page()
    
    y_start = 65 
    pdf.set_y(y_start)
    
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(10, 10, 10)
    
    x_left = 25
    pdf.set_xy(x_left, y_start)
    pdf.set_font("Helvetica", 'B', 10)
    pdf.cell(80, 5, "Contact :", 0, 1)
    
    # Custom contact info
    pdf.set_font("Helvetica", size=10)
    pdf.set_x(x_left)
    
    phone = user_profile.get('phone') if user_profile else None
    email = user_profile.get('contact_email') if user_profile else None
    
    if phone:
        pdf.cell(80, 5, f"Tel : {phone}", 0, 1)
    else:
        pdf.cell(80, 5, "Tel : 06.XX.XX.XX.XX", 0, 1)
        
    if email:
        pdf.set_x(x_left)
        pdf.cell(80, 5, f"Email : {email}", 0, 1)
    
    x_right = 110
    pdf.set_xy(x_right, y_start)
    pdf.set_font("Helvetica", 'B', 10)
    pdf.cell(80, 5, "Devis pour :", 0, 1, 'R')
    pdf.set_font("Helvetica", size=10)
    txt_client = info_client if info_client else "Client Inconnu"
    for ligne in txt_client.split('\n'):
        safe_txt = str(ligne).encode('latin-1', 'replace').decode('latin-1')
        pdf.set_x(x_right)
        pdf.cell(80, 5, txt=safe_txt, ln=True, align='R')
    
    pdf.set_y(pdf.get_y() + 15)
    pdf.set_font("Times", 'I', 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 10, "Détail de la prestation", 0, 1, 'C')
    
    pdf.ln(5)
    pdf.set_font("Helvetica", size=11)
    pdf.set_text_color(0, 0, 0)
    
    for _, row in df_panier.iterrows():
        try:
            nom = str(row['Désignation'])
            qte = int(float(row['Qté']))
            options = str(row.get('Options', '')).strip()

            safe_nom = nom.encode('latin-1', 'replace').decode('latin-1')
            item_text = f"{safe_nom}"
            if qte > 1:
                item_text += f" (x{qte})"
            
            # --- OPTIONS ---
            if options and options.lower() != 'nan' and options.lower() != 'none':
                safe_opts = options.encode('latin-1', 'replace').decode('latin-1')
                item_text += f" - {safe_opts}"
                
            remise_pct = float(row.get('Remise (%)', 0))
            if remise_pct > 0:
                item_text += f" [Remise -{remise_pct:.0f}%]"

            pdf.cell(0, 7, item_text, 0, 1, 'C')
        except: pass
        
    pdf.ln(15)
    x_sep = (210 - 50) / 2
    pdf.set_draw_color(100, 100, 100)
    pdf.line(x_sep, pdf.get_y(), x_sep + 50, pdf.get_y())
    pdf.ln(5)

    # --- CALCULS TVA ---
    total_ht = total_ht_val # Le total calculé passé en argument
    if remise_globale > 0:
        pdf.set_font("Helvetica", 'I', 10)
        pdf.cell(0, 6, f"Remise globale déduite : {remise_globale:.0f} %", 0, 1, 'R')
        pdf.ln(2)

    tva = total_ht * 0.20
    total_ttc_final = total_ht + tva

    pdf.set_font("Helvetica", '', 10)
    pdf.cell(0, 6, f"Total HT : {total_ht:.2f} EUR", 0, 1, 'R')
    pdf.cell(0, 6, f"TVA (20%) : {tva:.2f} EUR", 0, 1, 'R')
    
    pdf.ln(2)
    pdf.set_font("Helvetica", 'B', 12)
    pdf.set_text_color(108, 92, 231) # Une couleur pour faire ressortir le total
    pdf.cell(0, 10, f"TOTAL TTC : {total_ttc_final:.2f} EUR", 0, 1, 'R')
    pdf.set_text_color(0, 0, 0)
    
    pdf.ln(5)
    pdf.set_font("Helvetica", size=8)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(0, 4, "Conditions : Acompte 50% required.", 0, 'C')
    
    pdf.set_y(240)
    pdf.set_font("Times", 'I', 22)
    pdf.set_text_color(160, 120, 90)
    pdf.cell(0, 10, "MERCI DE VOTRE CONFIANCE", 0, 1, 'C')

    try:
        if bg_path and os.path.exists(bg_path): os.unlink(bg_path)
    except: pass
    return pdf.output(dest='S').encode('latin-1', 'replace')

# --- MAIN APP LOGIC ---

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    login_form()
else:
    # --- DASHBOARD UTILISATEUR ---
    user_id = st.session_state['user_id']
    username = st.session_state['username']
    
    # Initialize default products if empty
    db.init_default_catalogue(user_id)
    
    # Load profile info if not loaded
    if 'user_profile' not in st.session_state:
        st.session_state['user_profile'] = db.get_user_profile(user_id) or {}

    # Navbar
    with st.sidebar:
        st.title(f"👤 {username.title()}")
        
        page = st.radio("Navigation", ["Devis & Catalogue", "Historique Devis", "Mon Espace Perso", "Tableau de bord"], label_visibility="collapsed")
        
        st.divider()
        
        if page == "Devis & Catalogue":
            # --- GESTION DES SECTIONS ---
            with st.expander("Gérer les Tableaux"):
                new_sec = st.text_input("Nouveau tableau (Catégorie)")
                if st.button("Créer tableau"):
                    if new_sec:
                        db.create_section(user_id, new_sec)
                        st.success(f"Tableau '{new_sec}' créé !")
                        st.rerun()
                
                # List existing sections to delete
                sections = db.get_sections(user_id)
                if sections:
                    s_to_del = st.selectbox("Supprimer un tableau", [""] + [s['name'] for s in sections])
                    if s_to_del and st.button("Supprimer le tableau"):
                        # Find id
                        sid = next((s['id'] for s in sections if s['name'] == s_to_del), None)
                        if sid:
                            db.delete_section(user_id, sid)
                            st.warning(f"Tableau '{s_to_del}' supprimé.")
                            st.rerun()

            st.divider()

            # --- AJOUTER UN PRODUIT ---
            with st.expander("Ajouter un produit"):
                sections = db.get_sections(user_id)
                # If no sections, create default "Général"
                if not sections:
                    db.create_section(user_id, "Général")
                    st.rerun()
                    
                sec_opts = {s['name']: s['id'] for s in sections}
                
                new_prod = st.text_input("Nom du produit")
                new_price = st.number_input("Prix", min_value=0.0)
                target_sec = st.selectbox("Dans le tableau", list(sec_opts.keys()))
                
                if st.button("Ajouter"):
                    if new_prod:
                        sid = sec_opts[target_sec]
                        db.add_product_to_catalogue(user_id, new_prod, new_price, section_id=sid)
                        st.success("Ajouté !")
                        st.rerun()
            
            # Load user's catalogue
            try:
                df_catalogue = db.get_user_catalogue(user_id)
                # Display simplified list (optional, maybe just show sections in main view)
                # st.dataframe(df_catalogue, hide_index=True, use_container_width=True)
                
                # Selection for deleting?
                prod_to_del = st.selectbox("Supprimer un produit", [""] + list(df_catalogue['Produit']))
                if prod_to_del and st.button("Supprimer"):
                    db.delete_product_from_catalogue(user_id, prod_to_del)
                    st.rerun()
            except Exception as e:
                st.error("Erreur chargement catalogue")
                df_catalogue = pd.DataFrame()
    
            st.divider()
            
            # Background management
            if 'bg_path' not in st.session_state:
                 st.session_state['bg_path'] = db.get_user_bg_image(user_id)
            
            uploaded_bg = st.file_uploader("🖼️ Fond PDF (Optionnel)", type=["jpg", "png"])
            
            if uploaded_bg:
                # Save uploaded file
                uploads_dir = "uploads"
                if not os.path.exists(uploads_dir):
                    os.makedirs(uploads_dir)
                
                # Create a unique filename for the user
                ext = uploaded_bg.name.split('.')[-1]
                user_bg_filename = f"bg_user_{user_id}.{ext}"
                saved_path = os.path.join(uploads_dir, user_bg_filename)
                
                with open(saved_path, "wb") as f:
                    f.write(uploaded_bg.getbuffer())
                
                # Update DB and session
                db.update_user_bg_image(user_id, saved_path)
                st.session_state['bg_path'] = saved_path
                st.success("Fond sauvegardé !")
            
            # Display current background info
            if st.session_state.get('bg_path') and os.path.exists(st.session_state['bg_path']):
                st.caption("✅ Fond personnalisé actif")
                
        if st.button("Se déconnecter"):
            st.session_state['logged_in'] = False
            st.session_state.pop('user_profile', None)
            st.rerun()

    # --- MAIN CONTENT ---
    
    if page == "Mon Espace Perso":
        st.markdown(f"<h1>🥐 Mon Espace Personnel</h1>", unsafe_allow_html=True)
        st.info("Configurez ici les informations qui apparaîtront sur vos devis (En-tête, Téléphone, Email...).")
        
        with st.form("profile_form"):
            current_profile = st.session_state.get('user_profile', {})
            
            # --- Logo Upload ---
            st.subheader("Mon Logo")
            c_logo_1, c_logo_2, c_logo_3 = st.columns([1, 1, 1])
            with c_logo_1:
                uploaded_logo = st.file_uploader("Charger un logo", type=["png", "jpg", "jpeg"])
            with c_logo_2:
                logo_pos = st.radio("Position du logo", ["Gauche", "Droite"], horizontal=True, index=0 if current_profile.get('logo_position') != "Droite" else 1)
            with c_logo_3:
                st.caption("Ajustement fin (mm)")
                offset_x = st.number_input("Décalage X", value=current_profile.get('logo_offset_x', 0), step=1)
                offset_y = st.number_input("Décalage Y", value=current_profile.get('logo_offset_y', 0), step=1)
            
            if current_profile.get('logo_path') and os.path.exists(current_profile.get('logo_path')):
                st.image(current_profile.get('logo_path'), width=100, caption="Logo actuel")

            st.divider()
            st.subheader("Mes Coordonnées")
            
            c_slogan_1, c_slogan_2 = st.columns([3, 1])
            with c_slogan_1:
                slogan = st.text_input("Phrase d'accroche / Slogan (sous le titre)", value=current_profile.get('slogan', ""), max_chars=50)
            with c_slogan_2:
                slogan_font = st.selectbox("Police", ["Times", "Helvetica", "Courier", "Symbol", "ZapfDingbats"], index=["Times", "Helvetica", "Courier", "Symbol", "ZapfDingbats"].index(current_profile.get('slogan_font', 'Times')))

            c_pf_1, c_pf_2 = st.columns(2)
            with c_pf_1:
                new_company = st.text_input("Nom de la Société / Titre du Devis", value=current_profile.get('company_name') or "")
                new_phone = st.text_input("Numéro de Téléphone", value=current_profile.get('phone') or "")
            with c_pf_2:
                new_email = st.text_input("Email de contact", value=current_profile.get('contact_email') or "")
            
            if st.form_submit_button("💾 Enregistrer mes informations"):
                # Handle Logo Save
                saved_logo_path = current_profile.get('logo_path')
                if uploaded_logo:
                    uploads_dir = "uploads"
                    if not os.path.exists(uploads_dir):
                        os.makedirs(uploads_dir)
                    ext = uploaded_logo.name.split('.')[-1]
                    user_logo_filename = f"logo_user_{user_id}.{ext}"
                    saved_logo_path = os.path.join(uploads_dir, user_logo_filename)
                    with open(saved_logo_path, "wb") as f:
                        f.write(uploaded_logo.getbuffer())
                
                db.update_user_profile(user_id, new_company, new_phone, new_email, logo_path=saved_logo_path, logo_position=logo_pos, logo_offset_x=offset_x, logo_offset_y=offset_y, slogan=slogan, slogan_font=slogan_font)
                
                # Update session
                new_profile = {
                    'company_name': new_company, 
                    'phone': new_phone, 
                    'contact_email': new_email,
                    'logo_path': saved_logo_path,
                    'logo_position': logo_pos,
                    'logo_offset_x': offset_x,
                    'logo_offset_y': offset_y,
                    'slogan': slogan,
                    'slogan_font': slogan_font
                }
                st.session_state['user_profile'] = new_profile
                st.success("Informations, Slogan et Logo mis à jour !")
                st.rerun()

    elif page == "Historique Devis":
        st.markdown(f"<h1>📜 Historique des Devis</h1>", unsafe_allow_html=True)
        
        history = db.get_quotes_history(user_id)
        if not history:
            st.info("Votre historique est vide.")
        else:
            for q in history:
                with st.container():
                    col_info, col_status, col_actions = st.columns([2.5, 1.5, 1])
                    with col_info:
                        st.markdown(f"**Devis pour : {q['client_name']}**")
                        st.caption(f"Le {q['created_at']} | Total TTC : {q['total_ttc']:.2f} €")
                    
                    with col_status:
                        status = q.get('status', 'En attente')
                        if status == 'Validé':
                            st.success("✅ Validé (Bon pour accord)")
                        elif status == 'Refusé':
                            st.error("❌ Refusé")
                        else:
                            st.warning("⏳ En attente de signature")
                            
                        # Change status
                        new_stat = st.selectbox(
                            "Changer le statut", 
                            ["En attente", "Validé", "Refusé"], 
                            index=["En attente", "Validé", "Refusé"].index(status), 
                            key=f"stat_{q['id']}", 
                            label_visibility="collapsed"
                        )
                        if new_stat != status:
                            db.update_quote_status(user_id, q['id'], new_stat)
                            st.rerun()

                    with col_actions:
                        # Re-download button
                        if q['pdf_path'] and os.path.exists(q['pdf_path']):
                            with open(q['pdf_path'], "rb") as f:
                                st.download_button("📩", f, f"devis_{q['id']}.pdf", "application/pdf", key=f"dl_{q['id']}")
                        
                        if st.button("🗑️", key=f"del_{q['id']}"):
                            db.delete_quote_from_history(user_id, q['id'])
                            st.rerun()
                    st.divider()

    elif page == "Tableau de bord":
        st.markdown(f"<h1>📊 Tableau de Bord</h1>", unsafe_allow_html=True)
        st.write("Retrouvez ici vos indicateurs commerciaux basés sur l'historique des devis.")
        
        history = db.get_quotes_history(user_id)
        
        total_devis = len(history)
        devis_acceptes = [q for q in history if q.get('status') == 'Validé']
        nb_acceptes = len(devis_acceptes)
        
        devis_attente = [q for q in history if q.get('status') == 'En attente' or not q.get('status')]
        nb_attente = len(devis_attente)
        
        devis_refuses = [q for q in history if q.get('status') == 'Refusé']
        nb_refuses = len(devis_refuses)
        
        ca_projete = sum([float(q['total_ht']) for q in devis_acceptes])
        ca_potentiel = sum([float(q['total_ht']) for q in devis_attente])
        
        st.markdown("### Volumétrie des Devis")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Créés", f"{total_devis}")
        col2.metric("En attente ⏳", f"{nb_attente}")
        col3.metric("Validés ✅", f"{nb_acceptes}")
        col4.metric("Refusés ❌", f"{nb_refuses}")
        
        st.divider()
        st.markdown("### Chiffre d'Affaires")
        st.metric("CA Généré (Devis Validés) HT", f"{ca_projete:,.2f} €".replace(',', ' '), help="Total HT des devis ayant le statut 'Validé'")

    elif page == "Devis & Catalogue":
        # Header styled
        col_title, col_btn = st.columns([4, 1])
        with col_title:
            st.markdown(f"<h1>🥐 Devo : Espace de <span style='color:#6c5ce7;'>{username}</span></h1>", unsafe_allow_html=True)
        with col_btn:
            st.write("") # spacer
            if st.button("🧹 Nouveau Client", use_container_width=True, help="Remet à zéro le panier, les coordonnées et les paramètres de réduction"):
                st.session_state['panier_df'] = pd.DataFrame(columns=["Désignation", "Options", "Prix Unit.", "Qté", "Remise (%)"])
                st.session_state['in_client_txt'] = ""
                st.session_state['in_remise_globale'] = 0.0
                st.session_state['cart_version'] = st.session_state.get('cart_version', 0) + 1
                st.rerun()
    
        if 'panier_df' not in st.session_state: 
            st.session_state['panier_df'] = pd.DataFrame(columns=["Désignation", "Options", "Prix Unit.", "Qté", "Remise (%)"])
        if 'in_client_txt' not in st.session_state:
            st.session_state['in_client_txt'] = ""
        if 'in_remise_globale' not in st.session_state:
            st.session_state['in_remise_globale'] = 0.0
        
        c1, c2, c3 = st.columns([1, 1, 1.2])
    
        with c1:
            st.subheader("1. Infos Client")
            client_txt = st.text_area("Coordonnées...", height=150, placeholder="Nom : Khadija\nDate : 08/11/2025", key="in_client_txt")
            
            st.markdown("#### Réduction Commerciale")
            remise_globale_pct = st.number_input("Remise globale pour ce client (%)", min_value=0.0, max_value=100.0, step=1.0, key="in_remise_globale")
    
        with c2:
            st.subheader("2. Commande")
            
            tab_easy, tab_ia = st.tabs(["🛒 Catalogue", "📝 Texte / IA"])
            
            with tab_easy:
                # Versioning for clearing checkboxes after add
                if 'cart_version' not in st.session_state:
                    st.session_state['cart_version'] = 0

                # 1. Fetch Sections
                sections = db.get_sections(user_id)
                if not sections:
                    db.init_default_catalogue(user_id)
                    sections = db.get_sections(user_id)

                # Store the editable dataframes to process them later
                editors_results = []
                cv = st.session_state['cart_version']

                if not df_catalogue.empty:
                    # Iterate sections
                    for sec in sections:
                        # Filter products for this section
                        sec_products = df_catalogue[df_catalogue['section_id'] == sec['id']].copy()
                        
                        if not sec_products.empty:
                            st.markdown(f"#### {sec['name']}")
                            # Add interactive columns - default False
                            sec_products.insert(0, "Selection", False)
                            # --- ADD OPTIONS COLUMN ---
                            sec_products["Options"] = ""
                            sec_products["Qté"] = 1
                            
                            # Widget key includes cart_version to force reset on update
                            res_df = st.data_editor(
                                sec_products,
                                column_config={
                                    "Selection": st.column_config.CheckboxColumn("Ajout", default=False, width="small"),
                                    "Produit": st.column_config.TextColumn("Produit", disabled=True),
                                    "Options": st.column_config.TextColumn("Options (Couleur...)", width="medium"),
                                    "Prix": st.column_config.NumberColumn("Prix", format="%.2f €", disabled=True),
                                    "Qté": st.column_config.NumberColumn("Qté", min_value=1, step=1, width="small"),
                                    "section_id": None, # Hide ID
                                    "id": None
                                },
                                hide_index=True,
                                use_container_width=True,
                                key=f"editor_sec_{sec['id']}_v{cv}"
                            )
                            editors_results.append(res_df)
                    
                    # Orphans (Null section_id)
                    orphans = df_catalogue[df_catalogue['section_id'].isna() | (df_catalogue['section_id'] == 0)].copy()
                    if not orphans.empty:
                        st.markdown("#### Autres Produits")
                        orphans.insert(0, "Selection", False)
                        orphans["Options"] = ""
                        orphans["Qté"] = 1
                        res_orphans = st.data_editor(
                            orphans,
                            column_config={
                                "Selection": st.column_config.CheckboxColumn("Ajout", default=False, width="small"),
                                "Produit": st.column_config.TextColumn("Produit", disabled=True),
                                "Options": st.column_config.TextColumn("Options (Couleur...)", width="medium"),
                                "Prix": st.column_config.NumberColumn("Prix", format="%.2f €", disabled=True),
                                "Qté": st.column_config.NumberColumn("Qté", min_value=1, step=1, width="small"),
                                "section_id": None,
                                "id": None
                            },
                            hide_index=True,
                            use_container_width=True,
                            key=f"editor_orphans_v{cv}"
                        )
                        editors_results.append(res_orphans)
                else:
                    st.info("Catalogue vide.")

                st.divider()
                
                # Button Logic using the captured editors_results from THIS RUN
                if st.button("➕ Ajouter TOTALE sélection au devis", use_container_width=True, type="primary"):
                    items_collected = []
                    
                    for df_res in editors_results:
                        if df_res is not None and not df_res.empty:
                             # Filter selected rows
                             # Ensure Selection column exists and check true
                             if "Selection" in df_res.columns:
                                 sel = df_res[df_res["Selection"] == True]
                                 for _, row in sel.iterrows():
                                     items_collected.append({
                                        "Désignation": row["Produit"],
                                        "Options": row["Options"],
                                        "Prix Unit.": float(row["Prix"]),
                                        "Qté": int(row["Qté"]),
                                        "Remise (%)": 0.0
                                     })

                    if items_collected:
                        if not st.session_state['panier_df'].empty:
                            st.session_state['panier_df'] = pd.concat([st.session_state['panier_df'], pd.DataFrame(items_collected)], ignore_index=True)
                        else:
                            st.session_state['panier_df'] = pd.DataFrame(items_collected)
                        
                        st.success(f"{len(items_collected)} produits ajoutés !")
                        
                        # Increment version to reset checkboxes
                        st.session_state['cart_version'] += 1
                        st.rerun()
                    else:
                        st.warning("Rien de sélectionné.")
    
            with tab_ia:
                # Pre-fill specific logic
                if 'produits_text' not in st.session_state: st.session_state['produits_text'] = ""
                
                prod_txt = st.text_area("Collez votre liste ici...", value=st.session_state['produits_text'], height=150)
                st.session_state['produits_text'] = prod_txt
                
                if st.button("✨ Analyser le texte", use_container_width=True):
                    lignes = prod_txt.split('\n')
                    panier = []
                    for l in lignes:
                        match = re.search(r'(\d+)', l)
                        qte = 1
                        if match: qte = int(match.group(1))
                        nom = re.sub(r'[-\d+]', '', l).strip()
                        if not nom: continue
                        
                        prix = 0.0
                        
                        # Search in USER's catalogue
                        if not df_catalogue.empty:
                            for _, row in df_catalogue.iterrows(): 
                                if nom.lower() in str(row['Produit']).lower() or str(row['Produit']).lower() in nom.lower():
                                    prix = float(row['Prix'])
                                    nom = row['Produit'] # Norm
                                    break
                        
                        panier.append({"Désignation": nom, "Options": "", "Prix Unit.": prix, "Qté": qte, "Remise (%)": 0.0})
                    
                    if panier:
                        st.session_state['panier_df'] = pd.concat([st.session_state['panier_df'], pd.DataFrame(panier)], ignore_index=True)
                        st.success(f"{len(panier)} éléments détectés !")
                        st.rerun()
                    else:
                        st.warning("Aucun élément détecté.")
    
        with c3:
            st.subheader("3. Devis Final")
            # --- REDUCTIONS PAR LOT ---
            with st.expander("🎁 Appliquer une réduction par quantité"):
                col_seuil, col_rem, col_btn = st.columns([1, 1, 1])
                with col_seuil:
                    seuil_qte = st.number_input("Si Qté >=", min_value=2, value=10, step=1)
                with col_rem:
                    seuil_remise = st.number_input("Remise (%) à appliquer", min_value=0.0, max_value=100.0, value=5.0, step=1.0)
                with col_btn:
                    st.write("") # spacer
                    st.write("")
                    if st.button("Appliquer aux lignes"):
                        if not st.session_state['panier_df'].empty:
                            if "Remise (%)" not in st.session_state['panier_df'].columns:
                                st.session_state['panier_df']["Remise (%)"] = 0.0
                            mask = st.session_state['panier_df']['Qté'].astype(int) >= seuil_qte
                            st.session_state['panier_df'].loc[mask, 'Remise (%)'] = seuil_remise
                            st.rerun()

            if not st.session_state['panier_df'].empty:
                # Ensure Remise column exists for older sessions
                if "Remise (%)" not in st.session_state['panier_df'].columns:
                    st.session_state['panier_df']["Remise (%)"] = 0.0

                # Show Options column in final editor
                ed_df = st.data_editor(
                    st.session_state['panier_df'], 
                    num_rows="dynamic", 
                    use_container_width=True,
                    column_config={
                        "Options": st.column_config.TextColumn("Options", width="medium"),
                        "Prix Unit.": st.column_config.NumberColumn("Prix", format="%.2f €"),
                        "Qté": st.column_config.NumberColumn("Qté", step=1),
                        "Remise (%)": st.column_config.NumberColumn("Remise (%)", min_value=0.0, max_value=100.0, format="%.2f %%")
                    }
                )
                
                try:
                    remise_serie = ed_df.get("Remise (%)")
                    # Handle case where column might be missing robustly
                    if remise_serie is None:
                        remise_serie = pd.Series(0, index=ed_df.index)
                    else:
                        remise_serie = remise_serie.fillna(0).astype(float)
                        
                    prix_unitaire_remise = ed_df["Prix Unit."].astype(float) * (1 - remise_serie / 100)
                    tot_ht_avant_globale = (prix_unitaire_remise * ed_df["Qté"].astype(float)).sum()
                    tot_ht = tot_ht_avant_globale * (1 - remise_globale_pct / 100)
                    tva = tot_ht * 0.20
                    tot_ttc = tot_ht + tva
                except Exception as e: 
                    tot_ht, tva, tot_ttc = 0.0, 0.0, 0.0
                
                # Bloc d'affichage stylisé
                c_ht, c_tva, c_ttc = st.columns(3)
                c_ht.metric("Total HT", f"{tot_ht:.2f} €")
                c_tva.metric("TVA (20%)", f"{tva:.2f} €")
                c_ttc.metric("Total TTC", f"{tot_ttc:.2f} €", delta_color="normal")
                
                # Use background from session if no new file is active
                active_bg = uploaded_bg if uploaded_bg else st.session_state.get('bg_path')
                
                # Pass user profile
                current_profile = st.session_state.get('user_profile', {})
                
                pdf_bytes = generer_rendu_ia(client_txt, ed_df, tot_ht, active_bg, user_profile=current_profile, remise_globale=remise_globale_pct)
                
                # --- AUTO-SAVE TO HISTORY ---
                if st.download_button("📩 Télécharger et Archiver le PDF", pdf_bytes, f"devis_{username}.pdf", "application/pdf", use_container_width=True):
                    # For Streamlit, button click triggers rerun. 
                    # We save the PDF to history folder.
                    history_dir = "history"
                    if not os.path.exists(history_dir):
                        os.makedirs(history_dir)
                    
                    import time
                    fname = f"quote_{user_id}_{int(time.time())}.pdf"
                    h_path = os.path.join(history_dir, fname)
                    
                    with open(h_path, "wb") as f:
                        f.write(pdf_bytes)
                    
                    # Log in DB
                    c_name = client_txt.split('\n')[0] if client_txt else "Inconnu"
                    db.add_quote_to_history(user_id, c_name, tot_ht, tva, tot_ttc, h_path)
                    st.success("Devis archivé dans l'historique !")
