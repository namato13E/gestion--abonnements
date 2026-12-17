from APC import app, session
from APC.bdd import *
from flask import request, render_template, redirect, url_for, session, abort, flash, jsonify

@app.route("/test")
def debug():
    return debug_animateurs()

@app.route("/")
def index():
    return render_template("index.html", user=session.get("user"), animation_bdd=get_animation())

@app.route("/animateur")
def animateur():
    return render_template("animateur.html", user=session.get("user"), anim=get_animateur())

@app.route("/connexion", methods=['GET', 'POST'])
def connexion():
    if request.method == 'POST':
        nom=""
        mail = request.form.get('email')
        mdp  = request.form.get('mdp')
        for anim in get_animateur():
            if mail==anim.Mail:
                role='animateur'
                nom=anim.Nom
                prenom=anim.Prenom
                id=anim.IdAnim
                break
        if nom=="":
            for client in get_client():
                if mail==client.email:
                    role="Client"
                    nom=client.nom
                    prenom=client.prenom
                    id=client.id
                    break
        if connect(mail,mdp,role):
            session['user'] = {
                "firstname": nom,
                "lastname": prenom,
                "role": role,
                "id":id
            }
            if role=='animateur':
                return redirect(url_for("admin"))
            else:
                return render_template("index.html", user=session.get("user"))

    return render_template("connexion.html", user=session.get("user"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
def admin():
    if "user" not in session or session.get("user").get('role')!='animateur':
        return redirect(url_for("index"))
    else:
        anim=get_animateur()
        return render_template("admin.html", user=session.get("user"), anim=anim)

@app.route("/inscription", methods=['GET', 'POST'])
def inscription():
    mesg = ""
    if request.method == 'POST':
        nom = request.form.get('nom')
        prenom = request.form.get('prenom')
        email = request.form.get('email')
        motdepasse = request.form.get('motdepasse')
        motdepasse2 = request.form.get('motdepasse2')
        age = request.form.get('age')
        tel = request.form.get('tel')
        if nom and prenom and email and motdepasse and age:
            if motdepasse == motdepasse2:
                mesg=inscript(nom,prenom,email,motdepasse,age,tel)
                if(mesg==True):
                    session['user'] = {
                        "firstname": prenom,
                        "lastname": nom,
                        "role":"Client"
                    }
                return redirect(url_for("index"))
            else:
                mesg = "Les deux mots de passe ne sont identique."
        else:
            mesg = "Veuillez remplir tous les champs obligatoires."
                
    return render_template("inscription.html", user=session.get("user"),msg=mesg)

# ============================================================
# API CALENDRIER PUBLIC
# ============================================================

@app.get('/api/animations')
def api_animations():
    try:
        if is_client():
            return jsonify(get_activities_calendar(session.get("user")["id"])), 200
        return jsonify(get_activities_calendar(None)), 200

    except Exception as e:
        app.logger.exception("Erreur chargement calendrier activités")
        return jsonify({"error": str(e)}), 500

@app.post('/api/animations/<int:animation_id>/inscription')
def api_reserve(animation_id):
    if not is_client():
        return jsonify(error="Connecte-toi avec un compte client pour t'inscrire."), 401

    try:
        if is_reserved(session.get("user")['id'], animation_id) is False:
            return jsonify(error="Cette activité n'existe pas."), 404
        if is_reserved(session.get("user")['id'], animation_id) is None:
            return jsonify(error="Vous avez déjà réserver une place à cette animation."), 404
        reserve_activity(session.get("user")["id"],animation_id)
        return jsonify(message="Reservation enregistrée.")
    except Exception as e:
        return jsonify(error=f"Impossible de t'inscrire à cette activité. {e}"), 500

@app.route('/api/reservations')
def api_reservations():
    if not is_client():
        return jsonify(error="Connecte-toi avec un compte client pour t'inscrire."), 401

    try:
        if not get_reserve(session.get("user")['id']):
            return jsonify(error="Vous n'avez aucunes reservations."), 404
        return jsonify(get_reserve(session.get("user")['id']))
    except Exception as e:
        return jsonify(error=f"Impossible de lire vos reservations. {e}"), 500

@app.delete('/api/animations/<int:animation_id>/inscription')
def api_unregister_activity(animation_id):
    user = session.get('user') or {}
    if not is_client():
        return jsonify(error="Connecte-toi avec un compte client."), 401

    try:
        if not unregister_from_activity(user['id'],animation_id):
            return jsonify(error="Vous n'avez pas réserver de place pour cette activité."), 404
        return jsonify(message="Désinscription effectuée !")

    except Exception:
        app.logger.exception("Désinscription activité")
        return jsonify(error="Impossible de te désinscrire."), 500

def is_client():
    user = session.get('user') or {}
    if user.get('role') != 'Client':
        return False
    return True