import os
import sqlite3
from passlib.context import CryptContext
import pandas as pd

# Password hashing configuration
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DB_NAME = "devo.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            company_name TEXT,
            phone TEXT,
            contact_email TEXT,
            bg_image_path TEXT,
            logo_path TEXT,
            logo_position TEXT,
            logo_offset_x INTEGER DEFAULT 0,
            logo_offset_y INTEGER DEFAULT 0,
            slogan TEXT,
            slogan_font TEXT
        )
    ''')
    # Sections table (tables of products)
    c.execute('''
        CREATE TABLE IF NOT EXISTS sections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''') 

    # Catalogues table (linked to users)
    c.execute('''
        CREATE TABLE IF NOT EXISTS catalogues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            produit TEXT NOT NULL,
            prix REAL NOT NULL,
            section_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(section_id) REFERENCES sections(id)
        )
    ''') 
    
    # Clients table
    c.execute('''
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    # Quotes History table
    c.execute('''
        CREATE TABLE IF NOT EXISTS quotes_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            client_name TEXT,
            total_ht REAL,
            tva REAL,
            total_ttc REAL,
            pdf_path TEXT,
            items_json TEXT,
            status TEXT DEFAULT 'En attente',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    # Check if section_id exists in catalogues, if not add it
    try:
        c.execute("SELECT section_id FROM catalogues LIMIT 1")
    except sqlite3.OperationalError:
        try:
            c.execute("ALTER TABLE catalogues ADD COLUMN section_id INTEGER")
        except: pass

    # Check if status exists in quotes_history, if not add it
    try:
        c.execute("SELECT status FROM quotes_history LIMIT 1")
    except sqlite3.OperationalError:
        try:
            c.execute("ALTER TABLE quotes_history ADD COLUMN status TEXT DEFAULT 'En attente'")
        except: pass

    conn.commit()
    conn.close()

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        hashed_pw = get_password_hash(password)
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_pw))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def authenticate_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
    user = c.fetchone()
    conn.close()
    
    if user and verify_password(password, user[1]):
        return user[0] # Returns user_id
    return None

def get_or_create_google_user(email):
    """
    Creates a user for Google Login if not exists.
    For security in production, this should verify the OAuth token.
    Here strictly for DEMO purposes as requested.
    """
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if exists
    c.execute("SELECT id FROM users WHERE username = ?", (email,))
    user = c.fetchone()
    
    if user:
        conn.close()
        return user[0]
    else:
        # Create with a dummy unguessable password
        dummy_pw = get_password_hash("GOOGLE_AUTH_SECRET_Pas$word")
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (email, dummy_pw))
        user_id = c.lastrowid
        conn.commit()
        conn.close()
        return user_id

# --- SECTIONS MANAGEMENT ---
def create_section(user_id, name):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO sections (user_id, name) VALUES (?, ?)", (user_id, name))
    sec_id = c.lastrowid
    conn.commit()
    conn.close()
    return sec_id

def get_sections(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, name FROM sections WHERE user_id = ?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_section(user_id, section_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Delete section
    c.execute("DELETE FROM sections WHERE id = ? AND user_id = ?", (section_id, user_id))
    # Optional: Delete products in that section or move them? 
    # For now, let's delete them to avoid orphans or nulls cluttering
    c.execute("DELETE FROM catalogues WHERE section_id = ? AND user_id = ?", (section_id, user_id))
    conn.commit()
    conn.close()

def get_user_catalogue(user_id):
    conn = sqlite3.connect(DB_NAME)
    try:
        # Includes section_id
        df = pd.read_sql_query("SELECT id, produit as Produit, prix as Prix, section_id FROM catalogues WHERE user_id = ?", conn, params=(user_id,))
    except:
        df = pd.DataFrame(columns=["Produit", "Prix", "section_id"])
    finally:
        conn.close()
    return df

def add_product_to_catalogue(user_id, produit, prix, section_id=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO catalogues (user_id, produit, prix, section_id) VALUES (?, ?, ?, ?)", (user_id, produit, prix, section_id))
    conn.commit()
    conn.close()

def delete_product_from_catalogue(user_id, produit):
    # This might be ambiguous if same product name exists in multiple sections. 
    # Better to delete by ID, but to keep backward compat mostly... 
    # Let's try to delete by ID if we switched to IDs in UI, but UI passes product name currently.
    # For now, we'll delete all matching names or just one.
    pass 

def delete_product_by_id(user_id, prod_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM catalogues WHERE id = ? AND user_id = ?", (prod_id, user_id))
    conn.commit()
    conn.close()

def init_default_catalogue(user_id):
    """Adds default items if catalogue is empty"""
    # Check if we have sections
    secs = get_sections(user_id)
    if not secs:
        # Create default section
        sid = create_section(user_id, "Catalogue Général")
    else:
        sid = secs[0]['id']
        
    current = get_user_catalogue(user_id)
    if current.empty:
        defaults = [
            ("Table Ronde", 15.0),
            ("Chaise Napoléon", 4.5),
            ("Nappe Blanche", 8.0),
            ("Structure Arche", 120.0),
            ("Néon 'Happy Birthday'", 45.0)
        ]
        for p, price in defaults:
            add_product_to_catalogue(user_id, p, price, section_id=sid)

def update_user_bg_image(user_id, image_path):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("UPDATE users SET bg_image_path = ? WHERE id = ?", (image_path, user_id))
        conn.commit()
    except:
        pass
    finally:
        conn.close()

def get_user_bg_image(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("SELECT bg_image_path FROM users WHERE id = ?", (user_id,))
        result = c.fetchone()
        return result[0] if result else None
    except:
        return None
    finally:
        conn.close()

def update_user_profile(user_id, company_name, phone, contact_email, logo_path=None, logo_position=None, logo_offset_x=0, logo_offset_y=0, slogan="", slogan_font="Times"):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        # Check columns and add missing ones
        c.execute("PRAGMA table_info(users)")
        cols = [info[1] for info in c.fetchall()]
        
        missing_cols = {
            'company_name': 'TEXT',
            'phone': 'TEXT',
            'contact_email': 'TEXT',
            'bg_image_path': 'TEXT',
            'logo_path': 'TEXT',
            'logo_position': 'TEXT',
            'logo_offset_x': 'INTEGER DEFAULT 0',
            'logo_offset_y': 'INTEGER DEFAULT 0',
            'slogan': 'TEXT',
            'slogan_font': 'TEXT'
        }
        
        for col, col_type in missing_cols.items():
            if col not in cols:
                try:
                    c.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
                except: pass
        
        if logo_path is not None:
             c.execute("""
                UPDATE users 
                SET company_name = ?, phone = ?, contact_email = ?, logo_path = ?, logo_position = ?, logo_offset_x = ?, logo_offset_y = ?, slogan = ?, slogan_font = ?
                WHERE id = ?
            """, (company_name, phone, contact_email, logo_path, logo_position, logo_offset_x, logo_offset_y, slogan, slogan_font, user_id))
        else:
             c.execute("""
                UPDATE users 
                SET company_name = ?, phone = ?, contact_email = ?, logo_position = ?, logo_offset_x = ?, logo_offset_y = ?, slogan = ?, slogan_font = ?
                WHERE id = ?
            """, (company_name, phone, contact_email, logo_position, logo_offset_x, logo_offset_y, slogan, slogan_font, user_id))
             
        conn.commit()
    except Exception as e:
        print(f"Update error: {e}")
        pass
    finally:
        conn.close()

def get_user_profile(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("PRAGMA table_info(users)")
        cols = [info[1] for info in c.fetchall()]
        
        # Default dict
        profile = {
            "company_name": "", "phone": "", "contact_email": "", 
            "logo_path": None, "logo_position": "Gauche",
            "logo_offset_x": 0, "logo_offset_y": 0, "slogan": "", "slogan_font": "Times"
        }

        # Build query dynamically based on existing columns to avoid errors if migration failed halfway
        fields = ["company_name", "phone", "contact_email"]
        if 'logo_path' in cols: fields.extend(["logo_path", "logo_position"])
        if 'logo_offset_x' in cols: fields.extend(["logo_offset_x", "logo_offset_y"])
        if 'slogan' in cols: fields.append("slogan")
        if 'slogan_font' in cols: fields.append("slogan_font")
        
        query = f"SELECT {', '.join(fields)} FROM users WHERE id = ?"
        c.execute(query, (user_id,))
        result = c.fetchone()
        
        if result:
            for i, field in enumerate(fields):
                profile[field] = result[i]
            return profile
        
        return {}
    except:
        return {}
    finally:
        conn.close()
# --- CLIENTS MANAGEMENT ---
def add_client(user_id, name, email="", phone="", address=""):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO clients (user_id, name, email, phone, address) VALUES (?, ?, ?, ?, ?)", (user_id, name, email, phone, address))
    conn.commit()
    conn.close()

def get_clients(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM clients WHERE user_id = ? ORDER BY name", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_client(user_id, client_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM clients WHERE id = ? AND user_id = ?", (client_id, user_id))
    conn.commit()
    conn.close()

# --- QUOTES HISTORY ---
def add_quote_to_history(user_id, client_name, total_ht, tva, total_ttc, pdf_path, items_json=""):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO quotes_history (user_id, client_name, total_ht, tva, total_ttc, pdf_path, items_json) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, client_name, total_ht, tva, total_ttc, pdf_path, items_json))
    conn.commit()
    conn.close()

def get_quotes_history(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM quotes_history WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_quote_from_history(user_id, quote_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Find PDF path to delete file
    c.execute("SELECT pdf_path FROM quotes_history WHERE id = ? AND user_id = ?", (quote_id, user_id))
    row = c.fetchone()
    if row and row[0] and os.path.exists(row[0]):
        try: os.unlink(row[0])
        except: pass
    
    c.execute("DELETE FROM quotes_history WHERE id = ? AND user_id = ?", (quote_id, user_id))
    conn.commit()
    conn.close()

def update_quote_status(user_id, quote_id, new_status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE quotes_history SET status = ? WHERE id = ? AND user_id = ?", (new_status, quote_id, user_id))
    conn.commit()
    conn.close()
