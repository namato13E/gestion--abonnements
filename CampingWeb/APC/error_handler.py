from APC import app, session
from flask import render_template

@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html", title="403 Forbidden", user=session.get('user')), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html", title="404 Not Found", user=session.get('user')), 404
