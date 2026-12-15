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
        nom=""
        mail = request.form.get('email')
        mdp  = request.form.get('mdp')
        for anim in get_animateur():
            if mail==anim.Mail:
                role='animateur'
                nom=anim.Nom
                prenom=anim.Prenom
                break
        if nom=="":
            for client in get_client():
                if mail==client.email:
                    role="Client"
                    nom=client.nom
                    prenom=client.prenom
                    break
        if connect(mail,mdp,role):
            session['user'] = {
                "firstname": nom,
                "lastname": prenom,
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


# ---------------------------------------------------------------------------
# API du calendrier d'administration
# Les routes gèrent HTTP/validation ; les accès SQL sont dans APC/bdd.py.
# ---------------------------------------------------------------------------
from datetime import datetime
from urllib.parse import unquote
from flask import jsonify


def _parse_calendar_date(value):
    if not value:
        raise ValueError("Les dates de début et de fin sont obligatoires.")
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        raise ValueError("Format de date invalide.")


def _validate_calendar_slot(start, end, exclude_id=None):
    if end <= start:
        raise ValueError("La date de fin doit être après la date de début.")
    if start.hour < 9 or end.hour > 19 or (end.hour == 19 and end.minute > 0):
        raise ValueError("Les rendez-vous doivent être compris entre 9h et 19h.")
    if calendar_slot_conflicts(start, end, exclude_id):
        raise ValueError("Ce créneau chevauche déjà un autre rendez-vous.")


@app.route('/api/admin/calendar/clients')
def admin_calendar_clients():
    try:
        return jsonify(get_calendar_clients())
    except Exception:
        app.logger.exception("Erreur chargement clients calendrier")
        return jsonify(error="Impossible de charger les clients. Vérifie la connexion à la base et la table Client."), 500


@app.route('/api/admin/calendar/events', methods=['GET', 'POST'])
def admin_calendar_events():
    try:
        if request.method == 'GET':
            return jsonify(get_calendar_events())

        data = request.get_json(silent=True) or {}
        title = (data.get('title') or '').strip()
        if not title:
            return jsonify(error="Le nom du rendez-vous est obligatoire."), 400
        start = _parse_calendar_date(data.get('start'))
        end = _parse_calendar_date(data.get('end'))
        client_id = data.get('client_id')
        if not client_id:
            return jsonify(error="Veuillez sélectionner un client."), 400
        if not calendar_client_exists(client_id):
            return jsonify(error="Le client sélectionné n'existe pas."), 400
        _validate_calendar_slot(start, end)
        create_calendar_event(title, start, end, client_id)
        return jsonify(message="Rendez-vous ajouté."), 201
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        app.logger.exception("Erreur calendrier événements")
        return jsonify(error="Erreur serveur lors de l'enregistrement du rendez-vous."), 500


@app.route('/api/admin/calendar/events/<int:event_id>', methods=['PUT', 'DELETE'])
def admin_calendar_event_detail(event_id):
    try:
        if request.method == 'DELETE':
            if not delete_calendar_event(event_id):
                return jsonify(error="Rendez-vous introuvable."), 404
            return jsonify(message="Rendez-vous supprimé.")

        data = request.get_json(silent=True) or {}
        current = get_calendar_event(event_id)
        if not current:
            return jsonify(error="Rendez-vous introuvable."), 404
        title = (data.get('title') or current['title']).strip()
        start = _parse_calendar_date(data.get('start')) if data.get('start') else current['start_date']
        end = _parse_calendar_date(data.get('end')) if data.get('end') else current['end_date']
        client_id = data.get('client_id') or current['id_client']
        if not title:
            return jsonify(error="Le nom du rendez-vous est obligatoire."), 400
        if not calendar_client_exists(client_id):
            return jsonify(error="Le client sélectionné n'existe pas."), 400
        _validate_calendar_slot(start, end, event_id)
        update_calendar_event(event_id, title, start, end, client_id)
        return jsonify(message="Rendez-vous modifié.")
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        app.logger.exception("Erreur modification événement")
        return jsonify(error="Erreur serveur lors de la modification du rendez-vous."), 500


@app.route('/api/admin/calendar/presets', methods=['GET', 'POST'])
def admin_calendar_presets():
    try:
        if request.method == 'GET':
            return jsonify(get_calendar_presets())
        title = ((request.get_json(silent=True) or {}).get('title') or '').strip()
        if not title:
            return jsonify(error="Le nom du preset est obligatoire."), 400
        create_calendar_preset(title)
        return jsonify(message="Preset ajouté."), 201
    except Exception as exc:
        app.logger.exception("Erreur presets calendrier")
        if 'Duplicate' in str(exc) or 'duplicate' in str(exc).lower():
            return jsonify(error="Ce preset existe déjà."), 400
        return jsonify(error="Impossible d'enregistrer ce preset."), 500


@app.route('/api/admin/calendar/presets/<path:title>', methods=['DELETE'])
def admin_calendar_preset_detail(title):
    try:
        if not delete_calendar_preset(unquote(title)):
            return jsonify(error="Preset introuvable."), 404
        return jsonify(message="Preset supprimé.")
    except Exception:
        app.logger.exception("Erreur suppression preset")
        return jsonify(error="Impossible de supprimer ce preset."), 500
