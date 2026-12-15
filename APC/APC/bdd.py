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
