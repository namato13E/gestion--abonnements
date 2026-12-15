from APC import db

class Emplacement(db.Model):
    __tablename__ = 'emplacement'
    
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50), unique=True, nullable=False)
    type_hebergement = db.Column(db.String(50), nullable=False)
    prix_par_nuit = db.Column(db.Float, nullable=False)
    reservations = db.relationship('Reservation', backref='emplacement', lazy=True)


class Reservation(db.Model):
    __tablename__ = 'reservation'
    
    id = db.Column(db.Integer, primary_key=True)
    date_debut=db.Column(db.Date, nullable=False)
    date_fin=db.Column(db.Date, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    emplacement_id = db.Column(db.Integer, db.ForeignKey('emplacement.id'), nullable=False)

class Client(db.Model):
    __tablename__ = 'Client'
    
    id = db.Column(db.Integer, primary_key=True)
    nom=db.Column(db.String(50), nullable=False)
    prenom=db.Column(db.String(50), nullable=False)
    email=db.Column(db.String(50), nullable=False)
    age=db.Column(db.Date, nullable=False)
    telephoneClient=db.Column(db.String(15), nullable=False)
    Mdp=db.Column(db.String(100), nullable=False)

class Animateur(db.Model):
    __tablename__ = 'animateur'
    
    idAnim = db.Column(db.Integer, primary_key=True)
    Nom=db.Column(db.String(20), nullable=False)
    Prenom=db.Column(db.String(20), nullable=False)
    Mail=db.Column(db.String(30), nullable=False)
    Tel=db.Column(db.String(13), nullable=False)
    CodePostal=db.Column(db.String(6), nullable=False)
    Ville=db.Column(db.String(40), nullable=False)
    Adresse=db.Column(db.String(50), nullable=False)
    Identifiant=db.Column(db.String(40), nullable=False)
    Mdp=db.Column(db.String(100), nullable=False)
    Admin=db.Column(db.Boolean, nullable=False)
    Role=db.Column(db.String(50), nullable=False)
    Bio=db.Column(db.String(150), nullable=False)
    Img=db.Column(db.String(250), nullable=False)