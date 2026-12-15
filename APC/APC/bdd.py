"""Toutes les fonctions d'accès à la base de données du site."""

import APC
from APC import db
from sqlalchemy import text


def animateurs():
    if APC.session and APC.animateur:
        return APC.session.query(APC.animateur).all()
    return []


def get_animation():
    if APC.session and APC.Animation:
        return APC.session.query(APC.Animation).all()
    return []


# ---------------------------------------------------------------------------
# Calendrier d'administration : toutes les requêtes SQL restent dans ce fichier
# ---------------------------------------------------------------------------

def create_calendar_tables():
    """Initialisation MANUELLE unique des tables du calendrier.

    Cette fonction ne doit pas être appelée par les routes HTTP. Elle doit être
    exécutée une seule fois avec un compte MariaDB ayant le droit CREATE.
    """
    with db.engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS rdv_calendar (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(150) NOT NULL,
                `start` DATETIME NOT NULL,
                `end` DATETIME NOT NULL,
                id_client INT NOT NULL,
                INDEX idx_rdv_dates (`start`, `end`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS event_preset (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(150) NOT NULL UNIQUE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """))


def get_calendar_clients():
    """Retourne les clients sans jamais exposer leur mot de passe."""
    with db.engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT id, nom, prenom
            FROM Client
            ORDER BY nom, prenom
        """)).mappings().all()
    return [
        {"id": row["id"], "name": f"{row['prenom']} {row['nom']}".strip()}
        for row in rows
    ]


def get_calendar_events():
    with db.engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT id, title, `start` AS start_date, `end` AS end_date, id_client
            FROM rdv_calendar
            ORDER BY `start`
        """)).mappings().all()
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "start": row["start_date"].isoformat(),
            "end": row["end_date"].isoformat(),
            "extendedProps": {"client_id": row["id_client"]},
        }
        for row in rows
    ]


def calendar_client_exists(client_id):
    with db.engine.connect() as conn:
        row = conn.execute(
            text("SELECT id FROM Client WHERE id = :client_id"),
            {"client_id": client_id},
        ).first()
    return row is not None


def calendar_slot_conflicts(start, end, exclude_id=None):
    sql = "SELECT id FROM rdv_calendar WHERE `start` < :end AND `end` > :start"
    params = {"start": start, "end": end}
    if exclude_id is not None:
        sql += " AND id != :exclude_id"
        params["exclude_id"] = exclude_id
    with db.engine.connect() as conn:
        return conn.execute(text(sql), params).first() is not None


def create_calendar_event(title, start, end, client_id):
    with db.engine.begin() as conn:
        result = conn.execute(text("""
            INSERT INTO rdv_calendar (title, `start`, `end`, id_client)
            VALUES (:title, :start, :end, :client_id)
        """), {"title": title, "start": start, "end": end, "client_id": client_id})
    return result.lastrowid


def get_calendar_event(event_id):
    with db.engine.connect() as conn:
        return conn.execute(text("""
            SELECT id, title, `start` AS start_date, `end` AS end_date, id_client
            FROM rdv_calendar WHERE id = :id
        """), {"id": event_id}).mappings().first()


def update_calendar_event(event_id, title, start, end, client_id):
    with db.engine.begin() as conn:
        result = conn.execute(text("""
            UPDATE rdv_calendar
            SET title = :title, `start` = :start, `end` = :end, id_client = :client_id
            WHERE id = :id
        """), {"title": title, "start": start, "end": end,
               "client_id": client_id, "id": event_id})
    return result.rowcount > 0


def delete_calendar_event(event_id):
    with db.engine.begin() as conn:
        result = conn.execute(
            text("DELETE FROM rdv_calendar WHERE id = :id"), {"id": event_id}
        )
    return result.rowcount > 0


def get_calendar_presets():
    with db.engine.connect() as conn:
        rows = conn.execute(
            text("SELECT title FROM event_preset ORDER BY title")
        ).mappings().all()
    return [dict(row) for row in rows]


def create_calendar_preset(title):
    with db.engine.begin() as conn:
        conn.execute(
            text("INSERT INTO event_preset (title) VALUES (:title)"),
            {"title": title},
        )


def delete_calendar_preset(title):
    with db.engine.begin() as conn:
        result = conn.execute(
            text("DELETE FROM event_preset WHERE title = :title"),
            {"title": title},
        )
    return result.rowcount > 0

# ------------------------
# Calendrier des activités 
# ------------------------

def get_activities_calendar(client_id=None):
    with db.engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT a.IdAnimation, a.NomAnim, a.Date, a.HeureDebutAnim,
                   a.HeureFinAnim, ta.LibelleTypeAnim,
                   GROUP_CONCAT(DISTINCT CONCAT(an.Prenom, ' ', an.Nom) SEPARATOR ', ') AS animateurs,
                   COUNT(DISTINCT r.id_client) AS inscrits,
                   MAX(CASE WHEN r.id_client = :client_id THEN 1 ELSE 0 END) AS is_registered
            FROM Animation a
            LEFT JOIN TypeAnimation ta ON ta.IdTypeAnim = a.IdTypeAnim
            LEFT JOIN animer aa ON aa.IdAnimation = a.IdAnimation
            LEFT JOIN animateur an ON an.IdAnim = aa.IdAnimateur
            LEFT JOIN reserver r ON r.id_animation = a.IdAnimation
            GROUP BY a.IdAnimation, a.NomAnim, a.Date, a.HeureDebutAnim,
                     a.HeureFinAnim, ta.LibelleTypeAnim
            ORDER BY a.Date, a.HeureDebutAnim
        """), {"client_id": client_id if client_id is not None else -1}).mappings().all()
    result=[]
    for r in rows:
        start=f"{r['Date'].isoformat()}T{r['HeureDebutAnim']}"
        end=f"{r['Date'].isoformat()}T{r['HeureFinAnim']}"
        result.append({"id":r['IdAnimation'], "title":r['NomAnim'], "start":start,
                       "end":end, "extendedProps":{"type":r['LibelleTypeAnim'] or '',
                       "animateur":r['animateurs'] or 'Non attribué',
                       "registered_count":int(r['inscrits'] or 0),
                       "is_registered":bool(r['is_registered'])}})
    return result


def register_for_activity(client_id, animation_id):
    with db.engine.begin() as conn:
        exists=conn.execute(text("SELECT IdAnimation FROM Animation WHERE IdAnimation=:id"),{"id":animation_id}).first()
        if not exists: return False
        conn.execute(text("INSERT IGNORE INTO reserver (id_client, id_animation) VALUES (:client, :animation)"),
                     {"client":client_id,"animation":animation_id})
    return True


def unregister_from_activity(client_id, animation_id):
    with db.engine.begin() as conn:
        result=conn.execute(text("DELETE FROM reserver WHERE id_client=:client AND id_animation=:animation"),
                            {"client":client_id,"animation":animation_id})
    return result.rowcount > 0


def get_activity_admin_details(animation_id):
    with db.engine.connect() as conn:
        activity=conn.execute(text("""
            SELECT a.IdAnimation, a.NomAnim, a.Date, a.HeureDebutAnim, a.HeureFinAnim, a.IdTypeAnim,
                   ta.LibelleTypeAnim
            FROM Animation a LEFT JOIN TypeAnimation ta ON ta.IdTypeAnim=a.IdTypeAnim
            WHERE a.IdAnimation=:id
        """),{"id":animation_id}).mappings().first()
        if not activity: return None
        clients=conn.execute(text("""
            SELECT c.id, c.nom, c.prenom, c.email FROM reserver r
            JOIN Client c ON c.id=r.id_client WHERE r.id_animation=:id ORDER BY c.nom,c.prenom
        """),{"id":animation_id}).mappings().all()
        linked=conn.execute(text("SELECT IdAnimateur FROM animer WHERE IdAnimation=:id"),{"id":animation_id}).mappings().all()
    return {"activity":{k:(v.isoformat() if hasattr(v,'isoformat') else str(v)) for k,v in activity.items()},
            "clients":[dict(c) for c in clients], "animator_ids":[r['IdAnimateur'] for r in linked]}


def get_all_animators():
    with db.engine.connect() as conn:
        rows=conn.execute(text("SELECT IdAnim, Nom, Prenom FROM animateur ORDER BY Nom, Prenom")).mappings().all()
    return [dict(r) for r in rows]


def assign_activity_animator(animation_id, animator_id):
    with db.engine.begin() as conn:
        if not conn.execute(text("SELECT IdAnimation FROM Animation WHERE IdAnimation=:id"),{"id":animation_id}).first():
            return False
        if not conn.execute(text("SELECT IdAnim FROM animateur WHERE IdAnim=:id"),{"id":animator_id}).first():
            return None
        conn.execute(text("DELETE FROM animer WHERE IdAnimation=:id"),{"id":animation_id})
        conn.execute(text("INSERT INTO animer (IdAnimateur, IdAnimation) VALUES (:animator,:animation)"),
                     {"animator":animator_id,"animation":animation_id})
    return True


def get_login_record(role, login):
    with db.engine.connect() as conn:
        if role == 'client':
            row=conn.execute(text("SELECT id, nom, prenom, email AS login, mdpClient AS password_hash FROM Client WHERE email=:login LIMIT 1"),{"login":login}).mappings().first()
        else:
            row=conn.execute(text("SELECT IdAnim AS id, Nom AS nom, Prenom AS prenom, Identifiant AS login, Mdp AS password_hash, Admin AS is_admin FROM animateur WHERE Identifiant=:login OR Mail=:login LIMIT 1"),{"login":login}).mappings().first()
    return dict(row) if row else None


def create_client_account(nom, prenom, email, password_hash, birthdate, phone):
    with db.engine.begin() as conn:
        result=conn.execute(text("""
            INSERT INTO Client (nom, prenom, email, mdpClient, age, telephoneClient)
            VALUES (:nom,:prenom,:email,:password,:birthdate,:phone)
        """),{"nom":nom,"prenom":prenom,"email":email,"password":password_hash,
              "birthdate":birthdate or None,"phone":phone or None})
    return result.lastrowid


def client_email_exists(email):
    with db.engine.connect() as conn:
        return conn.execute(text("SELECT id FROM Client WHERE email=:email LIMIT 1"),{"email":email}).first() is not None


# Gestion du calendrier partagé (table Animation)
def get_activity_types():
    with db.engine.connect() as conn:
        rows = conn.execute(text("SELECT IdTypeAnim, LibelleTypeAnim FROM TypeAnimation ORDER BY LibelleTypeAnim")).mappings().all()
    return [dict(r) for r in rows]

def create_activity(title, date_value, start_time, end_time, type_id):
    with db.engine.begin() as conn:
        result = conn.execute(text("""INSERT INTO Animation (NomAnim, Date, HeureDebutAnim, HeureFinAnim, IdTypeAnim) VALUES (:title,:date_value,:start_time,:end_time,:type_id)"""), {"title":title,"date_value":date_value,"start_time":start_time,"end_time":end_time,"type_id":type_id})
    return result.lastrowid

def update_activity(animation_id, title, date_value, start_time, end_time, type_id):
    with db.engine.begin() as conn:
        result = conn.execute(text("""UPDATE Animation SET NomAnim=:title, Date=:date_value, HeureDebutAnim=:start_time, HeureFinAnim=:end_time, IdTypeAnim=:type_id WHERE IdAnimation=:id"""), {"title":title,"date_value":date_value,"start_time":start_time,"end_time":end_time,"type_id":type_id,"id":animation_id})
    return result.rowcount > 0

def delete_activity(animation_id):
    with db.engine.begin() as conn:
        exists=conn.execute(text("SELECT IdAnimation FROM Animation WHERE IdAnimation=:id"),{"id":animation_id}).first()
        if not exists: return False
        conn.execute(text("DELETE FROM reserver WHERE id_animation=:id"),{"id":animation_id})
        conn.execute(text("DELETE FROM animer WHERE IdAnimation=:id"),{"id":animation_id})
        conn.execute(text("DELETE FROM Animation WHERE IdAnimation=:id"),{"id":animation_id})
    return True

def set_activity_animators(animation_id, animator_ids):
    with db.engine.begin() as conn:
        if not conn.execute(text("SELECT IdAnimation FROM Animation WHERE IdAnimation=:id"),{"id":animation_id}).first(): return False
        for aid in animator_ids:
            if not conn.execute(text("SELECT IdAnim FROM animateur WHERE IdAnim=:aid"),{"aid":aid}).first(): raise ValueError("Animateur introuvable")
        conn.execute(text("DELETE FROM animer WHERE IdAnimation=:id"),{"id":animation_id})
        for aid in animator_ids:
            conn.execute(text("INSERT INTO animer (IdAnimateur, IdAnimation) VALUES (:aid,:id)"),{"aid":aid,"id":animation_id})
    return True
