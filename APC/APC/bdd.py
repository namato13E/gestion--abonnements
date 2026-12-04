import APC
from APC import app, session

def animateurs():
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