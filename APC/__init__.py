from flask import Flask
from flask_sqlalchemy import SQLAlchemy
app = Flask(__name__)
app.config['SECRET_KEY'] = 'ma_cle_secrete_camping'

app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://Himation:Camping.Annee_2027@172.17.0.18/apCamping"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import Session

session = None
base = automap_base()

animateur=None
Animation=None
Client=None
TypeAnimation=None

def setup_database():
    global session
    global Client
    global animateur
    global Animation
    global TypeAnimation
    
    with app.app_context():
        session = Session(db.engine)
        
        base.prepare(autoload_with=db.engine)
        
        print("\n--- LISTE DES CLASSES DISPONIBLES ---")
        for class_name in base.classes.keys():
            print(f"- {class_name}")
        print("-------------------------------------\n\n")
        
        Client=base.classes.Client
        TypeAnimation=base.classes.TypeAnimation
        animateur=base.classes.animateur
        Animation=base.classes.Animation


from APC import routes, error_handler