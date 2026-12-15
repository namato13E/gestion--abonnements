"""Toutes les fonctions d'accès à la base de données du site."""
import APC
from datetime import date, timedelta
import bcrypt
from sqlalchemy import text

from APC import db

def debug_animateurs():
    if APC.session and APC.animateur:
        all_matos = APC.session.query(APC.animateur).all()
        output = ""
        for m in all_matos:
            output += f"Id: {m.IdAnim} | Nom: {m.Nom} {m.Prenom} | Admin: {m.Admin}\n"
        return f"<pre>{output}</pre>"
    else:
        return f"Session: {APC.session}, Animateur: {APC.animateur}"

def get_animateur():
    if APC.session and APC.animateur:
        all_anim = APC.session.query(APC.animateur).all()
        res=[]
        for a in all_anim:
            res.append(a)
        return res
    
def get_animation():
    if APC.session and APC.Animation:
        Animation = APC.session.query(APC.Animation).filter(APC.Animation.Date.between(date.today(),date.today()+timedelta(days=6))).all()
        output = []
        for m in Animation:
            output.append(m)
        return output
    else:
        return f"Session: {APC.session}, Animation: {APC.Animation}"

def connect(login,mdp,role):
    exist=False
    if APC.session and APC.Client and APC.animateur:
        if role == "Client":
            exist=APC.session.query(APC.Client).filter_by(email=login).first()
            if exist:
                return bcrypt.checkpw(bytes(mdp,'utf-8'),bytes(exist.mdpClient,'utf-8'))
        elif role == "animateur":
            exist=APC.session.query(APC.animateur).filter_by(Mail=login).first()
            if exist:
                return bcrypt.checkpw(bytes(mdp,'utf-8'),bytes(exist.Mdp,'utf-8'))
    return exist

def inscript(nom,prenom,mail,motdepasse,age,tel):
    if(APC.session.query(APC.animateur).filter_by(Mail=mail).first() or APC.session.query(APC.Client).filter_by(email=mail).first()):
        return "Email deja utiliser!"

    mdphash = (bcrypt.hashpw(motdepasse.encode("utf-8"), bcrypt.gensalt(rounds=12))).decode("utf-8")
    new_Client = APC.Client(nom=nom, prenom=prenom, email=mail, mdpClient= mdphash, age=age, telephoneClient=tel)
    try:
        APC.session.add(new_Client)
        APC.session.commit()
        return True
    except Exception as e:
        APC.session.rollback()
        return False

# ---------------------------------------------------------------------------
# Calendrier d'administration : toutes les requêtes SQL restent dans ce fichier
# ---------------------------------------------------------------------------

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
