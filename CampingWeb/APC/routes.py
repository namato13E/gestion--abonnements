from APC import app, session
from APC.bdd import *
from flask import request, render_template, redirect, url_for, session, abort, flash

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
        role="Client"
        mail = request.form.get('email')
        mdp  = request.form.get('mdp')
        for anim in get_animateur():
            if mail==anim.Mail:
                role='animateur'
                break

        if connect(mail,mdp,role):
            session['user'] = {
                "firstname": mail,
                "lastname": mdp,
                "role": role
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
                    mesg=""
            else:
                mesg = "Les deux mots de passe ne sont identique."
        else:
            mesg = "Veuillez remplir tous les champs obligatoires."
                
    return render_template("inscription.html", user=session.get("user"),msg=mesg)