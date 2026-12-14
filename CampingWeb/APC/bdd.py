import APC
from datetime import date, timedelta
from sqlalchemy import select
import bcrypt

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

