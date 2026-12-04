from APC import app, db, setup_database
import APC.routes

if __name__ == '__main__':
    setup_database()
    app.run(debug=True, port=8080)