import APC
from APC import app, session

@app.route("/test")
def debug_animateurs():
    if APC.session and APC.animateur:
        all_matos = APC.session.query(APC.animateur).all()
        output = ""
        for m in all_matos:
            output += f"Id: {m.IdAnim} | Nom: {m.Nom} {m.Prenom} | Admin: {m.Admin}\n"
        return f"<pre>{output}</pre>"
    else:
        return f"Session: {APC.session}, Animateur: {APC.animateur}"