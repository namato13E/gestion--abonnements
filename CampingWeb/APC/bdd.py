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
def get_client():
    if APC.session and APC.Client:
        all_c = APC.session.query(APC.Client).all()
        res=[]
        for c in all_c:
            res.append(c)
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
                return bcrypt.checkpw(bytes(mdp,'utf-8'),bytes(exist.Mdp,'utf-8'))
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

# ------------------------
# Calendrier des activités 
# ------------------------

def get_activities_calendar(client_id=None):

    with db.engine.connect() as conn:

        rows = conn.execute(text("""
            SELECT a.IdAnimation, a.NomAnim, a.Date, a.HeureDebutAnim, a.HeureFinAnim, ta.LibelleTypeAnim,
                GROUP_CONCAT( DISTINCT CONCAT(an.Prenom, ' ', an.Nom) SEPARATOR ', ' ) AS animateurs,
                COUNT(DISTINCT r.id_client) AS inscrits,
                MAX( CASE WHEN r.id_client = :client_id THEN 1 ELSE 0 END ) AS is_registered
                
            FROM Animation a

            LEFT JOIN TypeAnimation ta ON ta.IdTypeAnim = a.IdTypeAnim
            LEFT JOIN animer aa ON aa.IdAnimation = a.IdAnimation
            LEFT JOIN animateur an ON an.IdAnim = aa.IdAnimateur
            LEFT JOIN reserver r ON r.id_animation = a.IdAnimation

            GROUP BY a.IdAnimation, a.NomAnim, a.Date, a.HeureDebutAnim, a.HeureFinAnim, ta.LibelleTypeAnim

            ORDER BY a.Date, a.HeureDebutAnim """), {"client_id": client_id}).mappings().all()

    events = []
    for r in rows:
        date = r["Date"]
        heure_debut = r["HeureDebutAnim"]
        heure_fin = r["HeureFinAnim"]
        date_str = date.isoformat() if hasattr(date, "isoformat") else str(date)
        debut_str = heure_debut.strftime("%H:%M:%S") if hasattr(heure_debut, "strftime") else str(heure_debut)
        fin_str = heure_fin.strftime("%H:%M:%S") if hasattr(heure_fin, "strftime") else str(heure_fin)

        events.append({
            "id": r["IdAnimation"],
            "title": r["NomAnim"],
            "start": f"{date_str}T{debut_str}",
            "end": f"{date_str}T{fin_str}",
            "extendedProps": {
                "type": r["LibelleTypeAnim"] or "Activité",
                "animateur": r["animateurs"] or "Non attribué",
                "registered_count": int(r["inscrits"] or 0),
                "is_registered": bool(r["is_registered"])
            }
        })

    return events

def get_reserve(client_id):
    with db.engine.begin() as conn:
        rows = conn.execute(text("SELECT NomAnim, a.IdAnimation FROM Animation as a INNER JOIN reserver as r ON r.id_animation = a.IdAnimation WHERE r.id_client=:id ORDER BY NomAnim"),{"id":client_id}).mappings().all()
        return [dict(r) for r in rows]

def is_reserved(client_id, animation_id):
    with db.engine.begin() as conn:
        exists=APC.session.query(APC.Animation).where(APC.Animation.IdAnimation == animation_id).first()
        if not exists:return False

        exists = conn.execute(text(""" SELECT 1 FROM reserver WHERE id_client = :client AND id_animation = :animation """), { "client": client_id, "animation": animation_id }).first()
        if exists:return None
    return True

def reserve_activity(client_id, animation_id):
    with db.engine.begin() as conn:
        is_reserved(client_id,animation_id)
        result = conn.execute(text("INSERT IGNORE INTO reserver (id_client, id_animation) VALUES (:client, :animation)"), {"client":client_id,"animation":animation_id})
    return True

def unregister_from_activity(client_id, animation_id):
    with db.engine.begin() as conn:
        result=conn.execute(text("DELETE FROM reserver WHERE id_client=:client AND id_animation=:animation"),
                            {"client":client_id,"animation":animation_id})
    return result.rowcount > 0