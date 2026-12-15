from APC import app, session
from APC.bdd import *
from flask import request, render_template, redirect, url_for, session, abort, flash

@app.route("/test")
def debug():
    return animateurs()

@app.route("/")
def index():
    print(get_animation())
    return render_template("index.html", user=session.get("user"), animation_bdd=get_animation())

@app.route("/animateur")
def animateur():
    anim=animateurs()
    return render_template("animateur.html", user=session.get("user"),anim=anim)


@app.route("/connexion", methods=['GET', 'POST'])
def connexion():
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
            
    return render_template("connexion.html", user=session.get("user"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
def admin():
    """ mon_user = session.get("user")
    if mon_user is None:
        abort(403)
    else: """
    anim=animateurs()
    return render_template("admin.html", user=session.get("user"), anim=anim)

@app.route("/inscription")
def inscription():
    return render_template("inscription.html", user=session.get("user"))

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
