"""P3 : connexion SQLite et CRUD (2 tables : employes, logs)."""
import sqlite3

from app.config import settings


def init_db():
    """Initialise la base de données et crée les tables."""
    chemin_db = settings.db_path
    chemin_db.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(chemin_db)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employes (
            id TEXT PRIMARY KEY,
            nom TEXT NOT NULL,
            role TEXT NOT NULL,
            encoding_visage_chiffre TEXT,
            mfcc_voix_chiffre TEXT,
            password_hash TEXT,
            actif INTEGER DEFAULT 1,
            cree_le TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employe_id TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            action TEXT NOT NULL,
            zone TEXT,
            resultat TEXT NOT NULL,
            details TEXT
        )
    """)
    conn.commit()
    conn.close()


def ajouter_employe(
    id, nom, role, encoding_visage_chiffre=None, 
    mfcc_voix_chiffre=None, password_hash=None
):
    """Ajoute un employé dans la base."""
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO employes (id, nom, role, encoding_visage_chiffre, 
                              mfcc_voix_chiffre, password_hash, actif)
        VALUES (?, ?, ?, ?, ?, ?, 1)
    """, (id, nom, role, encoding_visage_chiffre, mfcc_voix_chiffre, password_hash))
    conn.commit()
    conn.close()


def get_employe(id):
    """Récupère un employé par son ID. Retourne None si introuvable."""
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employes WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        return None
    return {
        "id": row[0], "nom": row[1], "role": row[2],
        "encoding_visage_chiffre": row[3], "mfcc_voix_chiffre": row[4],
        "password_hash": row[5], "actif": bool(row[6]), "cree_le": row[7],
    }


def revoquer_employe(id):
    """Désactive un employé et supprime ses descripteurs."""
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE employes 
        SET actif = 0, encoding_visage_chiffre = NULL, mfcc_voix_chiffre = NULL 
        WHERE id = ?
    """, (id,))
    conn.commit()
    conn.close()


def ajouter_log(employe_id, action, zone, resultat, details=None):
    """Ajoute un événement dans le journal."""
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO logs (employe_id, action, zone, resultat, details) 
        VALUES (?, ?, ?, ?, ?)
    """, (employe_id, action, zone, resultat, details))
    conn.commit()
    conn.close()


def get_logs(limite=100):
    """Récupère les derniers logs."""
    conn = sqlite3.connect(settings.db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, employe_id, timestamp, action, zone, resultat, details 
        FROM logs ORDER BY id DESC LIMIT ?
    """, (limite,))
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": r[0], "employe_id": r[1], "timestamp": r[2],
            "action": r[3], "zone": r[4], "resultat": r[5], "details": r[6],
        }
        for r in rows
    ]