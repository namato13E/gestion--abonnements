import APC
from APC import app, session, db
from flask import request, render_template, redirect, url_for, session, abort, flash
from APC.models import Client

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

@app.route("/")
def index():
    return render_template("index.html", user=session.get("user"))

@app.route("/animation")
def animation():
    return render_template("animation.html", user=session.get("user"))


@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        firstname = request.form.get('firstname')
        lastname  = request.form.get('lastname')
        role      = request.form.get('role')
        
        if firstname and lastname:
            # Enregistrement des informations utilisateur dans la session
            session['user'] = {
                "firstname": firstname,
                "lastname": lastname,
                "role": role
            }
            return redirect(url_for("admin"))
        else:
            flash("Des champs ne sont pas saisis !", 'error')
            
    return render_template("login.html", user=session.get("user"))

@app.route("/inscription", methods=['GET', 'POST'])
def inscription():
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        email = request.form.get('email')
        motdepasse = request.form.get('motdepasse')
        motdepasse2 = request.form.get('motdepasse2')
        age = request.form.get('age')
        tel = request.form.get('tel')

        if nom and prenom and email and motdepasse and motdepasse2 and age and tel:
            if motdepasse == motdepasse2:

                new_Client = Client(nom=nom, prenom=prenom, email=email, mdpClient=motdepasse, age=age, telephoneClient=tel)
        
                try:
                    db.session.add(new_Client)
                    db.session.commit() # Validation de la transaction
                    flash("Module ajouté avec succès !", "success")
                    return redirect(url_for("list_modules"))
                except Exception as e:
                    db.session.rollback() # Annulation en cas d'erreur
                    flash(f"Erreur lors de l'ajout : {e}", "danger")
                
                session['user'] = {
                                "firstname": prenom,
                                "lastname": nom
                            }
        else:
                    flash("Des champs ne sont pas saisis !", 'error')
    return render_template("inscription.html", user=session.get("user"))

@app.route("/logout")
def logout():
    # Suppression complète des données de la session (Efface le cookie)
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
def admin():
    mon_user = session.get("user")
    if mon_user is None:
        abort(403)
    else:
        return render_template("admin.html", user=session.get("user"))

