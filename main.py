from flask import Flask, render_template, request, url_for, redirect, session
from bson.objectid import ObjectId
import bcrypt

# pour la BDD
import pymongo
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask("Clair Obscur")

## Connexion a la bdd
mongo = os.getenv("MONGO_URI")
client = pymongo.MongoClient(mongo)
db = client['db']


## Cookie session utilisateur 
app.secret_key = os.urandom(24)


#################
## PAGES FRONT ##
#################

@app.route('/')
def index():
    return render_template('index.html')


#Route pour tester la connexion de la bdd
@app.route('/test')
def test():
  db_test = db["test"]
  test = db_test.find({})
  return render_template('test.html', test=test)

#####################
## UTILISATEURS #####
#####################



# Route pour enregistrer un nouvel utilisateur
@app.route('/register', methods=['POST', 'GET'])
def register():
    # Si on essaye de soumettre un formulaire
    if request.method == 'POST':
        # Je vérifie qu'un utilisateur du meme nom n'existe pas
        db_utils = db["utilisateurs"] 
        # Si l'utilisateur existe déjà on demande de re-remplir le formulaire 
        if (db_utils.find_one({'nom': request.form['utilisateur']})):
            return render_template('register.html', erreur="Le nom d'utilisateur existe déjà")
        # Sinon on crée l'utilisateur 
        else:
            # Je vérifie que le mdp est le même que la confirmation de mdp
            if (request.form['mot_de_passe'] == request.form['verif_mot_de_passe']):
                # On crypte le mot de passe 
                mdp_encrypte = bcrypt.hashpw(request.form['mot_de_passe'].encode('utf-8'), bcrypt.gensalt())
                # J'ajoute l'utilisateur dans ma bdd 
                db_utils.insert_one({
                    'nom' : request.form['utilisateur'],
                    'mdp' : mdp_encrypte,
                    'role' : 'abonné',  # ajouter le rôle ici
                    'favoris': []          # ← AJOUTE ÇA
                })
                # On le connecte
                session['util'] = request.form['utilisateur']
                # On retourne sur la page d'accueil 
                return redirect(url_for('index'))
            else:
                return render_template('register.html', erreur="Les mots de passe ne sont pas identiques")
    else: 
        return render_template('register.html')
    

# Route de deconnexion 
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for("index"))

# Route de login (Si l'on a déjà un compte)
@app.route('/login', methods=['POST', 'GET'])
def login():
    # Si on essaye de se connecter
    if request.method == 'POST':
        # On appelle la table utilisateur de la bdd
        db_utils = db["utilisateurs"]
        util = db_utils.find_one({'nom': request.form['utilisateur']})
        # Si l'utilisateur existe
        if util:
            # On vérifie si le mot de passe est bon
            if bcrypt.checkpw(request.form['mot_de_passe'].encode('utf_8'),util['mdp']):
                session['util'] = request.form['utilisateur']
                session['role'] = util['role']
                return redirect(url_for("index"))
            # Sinon on envoie un message d'erreur mot de passe incorrect
            else:
                return render_template('login.html', erreur="Le mot de passe est incorrect")
        # Sinon l'utilisateur n'existe pas
        else:
            return render_template('login.html', erreur="L'utilisateur n'existe pas")
    else:
        return render_template('login.html')
    


#####################
## ANNONCES        ##
#####################

# Afficher une annonce par son ID
@app.route('/annonce/<id>')
def annonce(id):
    db_annonces = db["annonces"]
    # On cherche l'annonce avec l'ObjectId MongoDB
    une_annonce = db_annonces.find_one({'_id': ObjectId(id)})
    
    # On vérifie si l'utilisateur a cette annonce en favori
    est_en_favori = False
    if session.get('util'):
        db_utils = db["utilisateurs"]
        utilisateur = db_utils.find_one({'nom': session['util']})
        # On cherche l'id dans la liste de favoris de l'utilisateur
        # .get() évite une erreur si le champ "favoris" n'existe pas encore
        favoris = utilisateur.get('favoris', [])
        est_en_favori = any(str(f) == id for f in favoris)

    return render_template('annonce.html', annonce=une_annonce, est_en_favori=est_en_favori)


# Ajouter ou retirer un favori
@app.route('/favori/<id>', methods=['POST'])
def toggle_favori(id):
    # Cette route nécessite d'être connecté
    if not session.get('util'):
        return redirect(url_for('login'))

    db_utils = db["utilisateurs"]
    utilisateur = db_utils.find_one({'nom': session['util']})
    favoris = utilisateur.get('favoris', [])

    if any(str(f) == id for f in favoris):
        # L'annonce EST déjà en favori → on la retire ($pull = supprimer d'un tableau)
        db_utils.update_one(
            {'nom': session['util']},
            {'$pull': {'favoris': ObjectId(id)}}
        )
    else:
        # L'annonce N'EST PAS en favori → on l'ajoute ($push = ajouter dans un tableau)
        db_utils.update_one(
            {'nom': session['util']},
            {'$push': {'favoris': ObjectId(id)}}
        )

    # On revient sur la page de l'annonce
    return redirect(url_for('annonce', id=id))   



# Page des favoris de l'utilisateur connecté
@app.route('/mes-favoris')
def mes_favoris():
    if not session.get('util'):
        return redirect(url_for('login'))
    
    db_utils = db["utilisateurs"]
    db_annonces = db["annonces"]
    
    utilisateur = db_utils.find_one({'nom': session['util']})
    ids_favoris = utilisateur.get('favoris', [])
    
    # On récupère toutes les annonces dont l'_id est dans la liste de favoris
    # $in = "dont l'id est dans cette liste"
    annonces_favorites = list(db_annonces.find({'_id': {'$in': ids_favoris}}))
    
    return render_template('mes_favoris.html', annonces=annonces_favorites)


# Page qui liste toutes les annonces
@app.route('/annonces')
def annonces():
    db_annonces = db["annonces"]
    # On récupère TOUTES les annonces (find sans filtre = tout)
    toutes_les_annonces = list(db_annonces.find({}))
    return render_template('annonces.html', annonces=toutes_les_annonces)

####################
## ADMINISTRATION ##
####################

# route de la page d'accueil 
@app.route('/admin')
def admin():
    if 'util' in session and session['role'] == 'admin': 
        return render_template('admin/back_accueil.html')
    else:
        return 'Accès refusé. Vous devez être connecté en tant qu\'administrateur.'

##################################
## Route admin des utilisateurs ##
##################################

@app.route('/admin/utilisateurs')
def admin_utilisateurs():
      db_utils = db["utilisateurs"]
      utils = db_utils.find({})
      return render_template('admin/back_utilisateurs.html', utils=utils)


# route d'un utilisateur 
@app.route('/utilisateurs/<id_post>')
def utilisateurs(id_post):
    db_utils = db["utilisateurs"]
    utils = db_utils.find_one({"_id": ObjectId(id_post)})
    return render_template("utilisateurs.html", utils=utils )

# Route pour modifier un utilisateur 
@app.route('/update_utilisateur/<id_post>', methods=['POST', 'GET'])
def update_utilisateur(id_post):
    db_utils = db["utilisateurs"]
    utils = db_utils.find_one({"_id": ObjectId(id_post)})
    # si l'on est en méthode GET 
    if request.method == 'GET':
        return render_template('/admin/back_update_utilisateur.html', utils=utils)
    # Sinon on est en POST, et on effectue les modifications
    else:
        nom = request.form['nom']
        role = request.form['role']
        db_utils.update_one({"_id" : ObjectId(id_post)},
                            {"$set":{
                             "nom" : nom,
                             "role" : role
                             }})
        return redirect(url_for("admin_utilisateurs"))
    
# Route pour supprimer un utilisateur 
@app.route('/delete_utilisateur/<id_post>')
def delete_utilisateur(id_post):
    db_utils = db["utilisateurs"]
    utils = db_utils.delete_one({"_id": ObjectId(id_post)})
    return redirect(url_for("admin_utilisateurs", utils=utils, message="L'utilisateur est bien supprimé"))





app.run(host='0.0.0.0', port=85)