from APC import app
from APC import app, session, db
from flask import request, render_template, redirect, url_for, session, abort, flash
from APC.models import Client
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash # Bibliothèque standard pour le hachage
import bcrypt

@app.route("/")
def index():
    return render_template("index.html", user=session.get("user"))

@app.route("/animateur")
def animateur():
    return render_template("animateur.html", user=session.get("user"))


@app.route("/connexion", methods=['GET', 'POST'])
def connexion():
    if request.method == 'POST':
        email = request.form.get('email')
        mdp  = request.form.get('mdp')
        
        if email and mdp:
            try:
                stmt = select(Client).where(Client.email == email)
                user = db.session.execute(stmt).scalar_one_or_none()
                print(mdp)
                mdph = mdp.encode("utf-8")
                # 2. Vérifier si l'utilisateur existe ET si le mot de passe est correct
                if user and bcrypt.checkpw(mdph, user.mdpClient.encode("utf-8")):
                    # Authentification réussie
                    stmt = select(Client.nom).where(Client.email == email)
                    prenom = db.session.execute(stmt).scalar_one_or_none()

                    stmt = select(Client.prenom).where(Client.email == email)
                    nom = db.session.execute(stmt).scalar_one_or_none()
                    
                    session['user'] = {
                        "firstname": prenom,
                        "lastname": nom,
                    }
                    return redirect(url_for("admin"))
            except Exception as e:
                    db.session.rollback() # Annulation en cas d'erreur
                    flash(f"Erreur lors de la connexion : {e}", "danger")
                    print(e)
            # Enregistrement des informations utilisateur dans la session
            

            
        else:
            flash("Des champs ne sont pas saisis !", 'error')
            
    return render_template("connexion.html", user=session.get("user"))

@app.route("/logout")
def logout():
    # Suppression complète des données de la session (Efface le cookie)
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
def admin():
    """ mon_user = session.get("user")
    if mon_user is None:
        abort(403)
    else: """
    return render_template("admin.html", user=session.get("user"))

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
        print(motdepasse)
        if nom and prenom and email and motdepasse and motdepasse2 and age and tel:
            if motdepasse == motdepasse2:
                stmt = select(Client).where(Client.email == email)
                user = db.session.execute(stmt).scalar_one_or_none()
                if (user is None):
                    mdphash = bcrypt.hashpw(motdepasse.encode("utf-8"), bcrypt.gensalt(rounds=12))
                    flash(mdphash, 'error')
                    mdp_hash = mdphash.decode("utf-8")
                    new_Client = Client(nom=nom, prenom=prenom, email=email, mdpClient= mdp_hash, age=age, telephoneClient=tel)
                    try:
                        db.session.add(new_Client)
                        db.session.commit() # Validation de la transaction
                        flash("Module ajouté avec succès !", "success")
                        return redirect(url_for("index"))
                    except Exception as e:
                        db.session.rollback() # Annulation en cas d'erreur
                        flash(f"Erreur lors de l'ajout : {e}", "danger")
                        
                    
                    session['user'] = {
                                    "firstname": prenom,
                                    "lastname": nom,
                                }
                else:
                     flash("Adresse email déjà renseignée.", 'error')
        else:
                    flash("Des champs ne sont pas saisis !", 'error')
    return render_template("inscription.html", user=session.get("user"))
