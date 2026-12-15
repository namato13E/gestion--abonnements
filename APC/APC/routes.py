from datetime import datetime
from APC.bdd import *
from APC.models import Client, Animateur
from sqlalchemy import select
from flask import (
    request, render_template, redirect, url_for,
    session, flash, jsonify, abort
)
from APC import app, bdd
import bcrypt


def _password_matches(stored, supplied):
    """Vérifie un mot de passe BCrypt ou Werkzeug."""

    if not stored:
        return False

    # Hashes BCrypt (jBCrypt et Python)
    if stored.startswith(('$2a$', '$2b$', '$2y$')):
        try:
            return bcrypt.checkpw(
                supplied.encode('utf-8'),
                stored.encode('utf-8')
            )
        except (ValueError, TypeError):
            return False

    return False


@app.route('/')
def index():
    return render_template(
        'index.html',
        user=session.get('user')
    )


@app.route('/animateur')
def animateur():
    return render_template(
        'animateur.html',
        user=session.get('user'),
        anim=bdd.animateurs()
    )


@app.route("/connexion", methods=['GET', 'POST'])
def connexion():
    if request.method == 'POST':
        email = request.form.get('email')
        mdp  = request.form.get('mdp')
        
        if email and mdp:
            try:
                stmt = select(Client).where(Client.email == email)
                user = db.session.execute(stmt).scalar_one_or_none()
                if not user:
                    stmt = select(Animateur).where(Animateur.Mail == email)
                    user = db.session.execute(stmt).scalar_one_or_none()
                mdph = mdp.encode("utf-8")
                # 2. Vérifier si l'utilisateur existe ET si le mot de passe est correct
                if user and bcrypt.checkpw(mdph, user.Mdp.encode("utf-8")):
                    # Authentification réussie
                    stmt = select(Client.nom).where(Client.email == email)
                    prenom = db.session.execute(stmt).scalar_one_or_none()

                    stmt = select(Client.prenom).where(Client.email == email)
                    nom = db.session.execute(stmt).scalar_one_or_none()
                    
                    session['user'] = {
                        "firstname": prenom,
                        "lastname": nom,
                    }
                    return redirect(url_for("index"))
            except Exception as e:
                    db.session.rollback() # Annulation en cas d'erreur
                    flash(f"Erreur lors de la connexion : {e}", "danger")
                    print(e)
            # Enregistrement des informations utilisateur dans la session
            
        else:
            flash("Des champs ne sont pas saisis !", 'error')
            
    return render_template("connexion.html", user=session.get("user"))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route("/admin")
def admin():
    mon_user = session.get("user")
    if mon_user is None:
        abort(403)
    else:
        anim = bdd.animateurs()
        return render_template("admin.html", user=session.get("user"), anim=anim)

@app.route('/inscription', methods=['GET', 'POST'])
def inscription():

    if request.method == 'POST':

        nom = (request.form.get('nom') or '').strip()
        prenom = (request.form.get('prenom') or '').strip()
        email = (request.form.get('email') or '').strip().lower()

        motdepasse = request.form.get('motdepasse') or ''
        motdepasse2 = request.form.get('motdepasse2') or ''

        age = request.form.get('age')
        tel = (request.form.get('tel') or '').strip()

        # Vérification des champs
        if not all([nom, prenom, email, motdepasse, motdepasse2, age, tel]):
            flash("Tous les champs doivent être remplis.", "error")

            return render_template(
                'inscription.html',
                user=session.get('user')
            )

        # Vérification des mots de passe
        if motdepasse != motdepasse2:
            flash("Les mots de passe ne correspondent pas.", "error")

            return render_template(
                'inscription.html',
                user=session.get('user')
            )

        try:
            # Vérification de l'adresse email
            if bdd.client_email_exists(email):
                flash("Cette adresse email possède déjà un compte.", "error")

                return render_template(
                    'inscription.html',
                    user=session.get('user')
                )

            # Hashage BCrypt compatible jBCrypt
            mdp_hash = bcrypt.hashpw(
                motdepasse.encode('utf-8'),
                bcrypt.gensalt(rounds=12)
            ).decode('utf-8')

            # Enregistrement dans la BDD
            bdd.create_client_account(
                nom,prenom,email,mdp_hash,age,tel)

            flash(
                "Compte créé. Tu peux maintenant te connecter.",
                "success"
            )
            return redirect(url_for('connexion'))

        except Exception:
            app.logger.exception("Erreur création compte client")
            flash(
                "Impossible de créer le compte. Vérifie les informations saisies.",
                "error"
            )

    return render_template(
        'inscription.html',
        user=session.get('user')
    )


# ============================================================
# API CALENDRIER PUBLIC
# ============================================================

@app.get('/api/animations')
def api_animations():

    user = session.get('user') or {}

    client_id = (
        user.get('id')
        if user.get('role') == 'client'
        else None
    )

    try:
        return jsonify(
            bdd.get_activities_calendar(client_id)
        )

    except Exception:
        app.logger.exception("Chargement calendrier activités")

        return jsonify(
            error="Impossible de charger les activités."
        ), 500


# ============================================================
# INSCRIPTION À UNE ACTIVITÉ
# ============================================================

@app.post('/api/animations/<int:animation_id>/inscription')
def api_register_activity(animation_id):
    user = session.get('user') or {}
    if user.get('role') != 'client':
        return jsonify(
            error="Connecte-toi avec un compte client pour t'inscrire."
        ), 401

    try:
        if not bdd.register_for_activity(user['id'], animation_id):
            return jsonify(
                error="Cette activité n'existe pas."
            ), 404

        return jsonify(
            message="Inscription enregistrée."
        )

    except Exception:
        app.logger.exception("Inscription activité")

        return jsonify(
            error="Impossible de t'inscrire à cette activité."
        ), 500


# ============================================================
# DÉSINSCRIPTION D'UNE ACTIVITÉ
# ============================================================

@app.delete('/api/animations/<int:animation_id>/inscription')
def api_unregister_activity(animation_id):
    user = session.get('user') or {}

    if user.get('role') != 'client':
        return jsonify(
            error="Connecte-toi avec un compte client."
        ), 401

    try:
        bdd.unregister_from_activity(
            user['id'],
            animation_id
        )

        return jsonify(
            message="Désinscription effectuée."
        )

    except Exception:
        app.logger.exception("Désinscription activité")

        return jsonify(
            error="Impossible de te désinscrire."
        ), 500


# ============================================================
# API ADMIN : DÉTAILS D'UNE ACTIVITÉ
# ============================================================

@app.get('/api/admin/animations/<int:animation_id>')
def api_admin_activity_details(animation_id):
    try:
        details = bdd.get_activity_admin_details(animation_id)

        if not details:
            return jsonify(
                error="Activité introuvable."
            ), 404

        return jsonify(details)

    except Exception:
        app.logger.exception("Détails activité admin")

        return jsonify(
            error="Impossible de charger les inscriptions."
        ), 500


# ============================================================
# API ADMIN : LISTE DES ANIMATEURS
# ============================================================

@app.get('/api/admin/animateurs')
def api_admin_animators():
    try:
        return jsonify(
            bdd.get_all_animators()
        )

    except Exception:
        app.logger.exception("Liste animateurs")

        return jsonify(
            error="Impossible de charger les animateurs."
        ), 500


# ============================================================
# API ADMIN : MODIFICATION DE L'ANIMATEUR
# ============================================================

@app.put('/api/admin/animations/<int:animation_id>/animateur')

def api_assign_animator(animation_id):
    data = request.get_json(silent=True) or {}

    try:
        animator_id = int(data.get('animator_id'))

        result = bdd.assign_activity_animator(
            animation_id,
            animator_id
        )

        if result is False:
            return jsonify(
                error="Activité introuvable."
            ), 404

        if result is None:
            return jsonify(
                error="Animateur introuvable."
            ), 404

        return jsonify(
            message="Animateur affecté à l'activité."
        )

    except (TypeError, ValueError):
        return jsonify(
            error="Sélectionne un animateur valide."
        ), 400

    except Exception:
        app.logger.exception("Affectation animateur")

        return jsonify(
            error="Impossible de modifier l'animateur."
        ), 500


# API d'administration du calendrier partagé Animation
@app.get("/api/admin/types-activite")
def api_admin_activity_types():
    try: return jsonify(bdd.get_activity_types())
    except Exception:
        app.logger.exception("Types activités")
        return jsonify(error="Impossible de charger les types d'activités."),500

@app.post("/api/admin/animations")
def api_admin_create_activity():
    data=request.get_json(silent=True) or {}
    try:
        title=(data.get("title") or "").strip(); date_value=data.get("date"); start=data.get("start"); end=data.get("end"); type_id=int(data.get("type_id"))
        if not title or len(title)>150 or not date_value or not start or not end or end<=start: return jsonify(error="Vérifie le nom, la date et les horaires."),400
        aid=bdd.create_activity(title,date_value,start,end,type_id)
        return jsonify(message="Activité créée.",id=aid),201
    except (ValueError,TypeError): return jsonify(error="Type ou horaires invalides."),400
    except Exception:
        app.logger.exception("Création activité")
        return jsonify(error="Création impossible. Vérifie le type d'activité et la structure de la base."),500

@app.put("/api/admin/animations/<int:animation_id>")
def api_admin_update_activity(animation_id):
    data=request.get_json(silent=True) or {}
    try:
        details=bdd.get_activity_admin_details(animation_id)
        if not details:return jsonify(error="Activité introuvable."),404
        a=details["activity"]; title=(data.get("title") or a["NomAnim"]).strip(); date_value=data.get("date") or a["Date"]
        start=data.get("start") or a["HeureDebutAnim"]; end=data.get("end") or a["HeureFinAnim"]; type_id=int(data.get("type_id") or a.get("IdTypeAnim") or 0)
        if not title or len(title)>150 or end<=start or not type_id:return jsonify(error="Informations invalides."),400
        if not bdd.update_activity(animation_id,title,date_value,start,end,type_id):return jsonify(error="Activité introuvable."),404
        return jsonify(message="Activité modifiée.")
    except (ValueError,TypeError):return jsonify(error="Vérifie les informations saisies."),400
    except Exception:
        app.logger.exception("Modification activité")
        return jsonify(error="Modification impossible."),500

@app.delete("/api/admin/animations/<int:animation_id>")
def api_admin_delete_activity(animation_id):
    try:
        if not bdd.delete_activity(animation_id):return jsonify(error="Activité introuvable."),404
        return jsonify(message="Activité et inscriptions supprimées.")
    except Exception:
        app.logger.exception("Suppression activité")
        return jsonify(error="Suppression impossible."),500

@app.put("/api/admin/animations/<int:animation_id>/animateurs")
def api_admin_set_activity_animators(animation_id):
    data=request.get_json(silent=True) or {}
    try:
        ids=[int(x) for x in (data.get("animator_ids") or [])]
        if len(ids)!=len(set(ids)):return jsonify(error="Animateur en double."),400
        if not bdd.set_activity_animators(animation_id,ids):return jsonify(error="Activité introuvable."),404
        return jsonify(message="Animateurs mis à jour.")
    except (ValueError,TypeError):return jsonify(error="Sélection invalide."),400
    except Exception:
        app.logger.exception("Affectation animateurs")
        return jsonify(error="Impossible de modifier les animateurs."),500

