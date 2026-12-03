import APC
from datetime import date, timedelta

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
        Animation = APC.session.query(APC.Animation).all()
        
        

        output = []
        for m in Animation:
            output.append(m)
        return output
    else:
        return f"Session: {APC.session}, Animation: {APC.Animation}"