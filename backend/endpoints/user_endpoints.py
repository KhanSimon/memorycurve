# endpoints/user_endpoints.py
from fastapi import HTTPException, Depends, Query, Request
from sqlalchemy.orm import Session

from main import app   # Import de l'app définie dans main.py
from database import get_db
from models import User, Revision

from sqlalchemy.orm import Session as SQLAlchemySession
from pydantic import BaseModel

#google : 
import json
import os 
import datetime
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from fastapi.responses import RedirectResponse
import requests

#register 
from passlib.hash import bcrypt

#stripe : 
import stripe

# Chargement des variables d'environnement
from dotenv import load_dotenv
load_dotenv()  # Charge les variables d'environnement depuis .env

def is_premium_user(user_id: int, session: SQLAlchemySession = Depends(get_db)): #est apellée en double secu dès qu'on effectue une action premium
    """
    Vérifie si l'utilisateur est premium.
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.is_premium:
        raise HTTPException(status_code=403, detail="Premium membership required")
    return user

@app.get("/user/{user_id}")
def get_user_details(user_id: int, session: SQLAlchemySession = Depends(get_db)): #est apellée par le js pour savoir si l'user est premium
    """
    Retourne les détails de l'utilisateur, y compris le statut premium.
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id, "is_premium": user.is_premium}


# Configuration pour l'authentification (login/register)
AUTH_SCOPES = ["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"]
AUTH_REDIRECT_URI = os.getenv("BACKEND_URL", "http://127.0.0.1:8000") + "/auth/google/callback"

# Configuration pour l'accès au calendrier (totalement séparée)
CALENDAR_SCOPES = ["https://www.googleapis.com/auth/calendar"]
CALENDAR_REDIRECT_URI = os.getenv("BACKEND_URL", "http://127.0.0.1:8000") + "/oauth/calendar/callback"

# Client config pour Google OAuth (remplace le besoin de fichier client_secrets.json)
CLIENT_CONFIG = {
    "web": {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": [
            os.getenv("BACKEND_URL", "http://127.0.0.1:8000") + "/oauth/callback",
            os.getenv("BACKEND_URL", "http://127.0.0.1:8000") + "/auth/google/callback",
            os.getenv("BACKEND_URL", "http://127.0.0.1:8000") + "/oauth/calendar/callback"
        ]
    }
}

# IDs client et secret extraits des variables d'environnement
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

# Désactive la vérification HTTPS en mode développement
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

@app.get("/oauth/login")
def login_with_google(user_id: int = Query(None, description="ID de l'utilisateur")):
    """
    Redirige l'utilisateur vers Google pour autoriser l'accès à son agenda.
    """
    if user_id is None:
        raise HTTPException(status_code=400, detail="User ID is required.")

    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
    flow.redirect_uri = CALENDAR_REDIRECT_URI

    #Inclure `user_id` dans `state` pour le récupérer après
    authorization_url, state = flow.authorization_url(prompt="consent", state=str(user_id))

    return {"url": authorization_url}

@app.get("/oauth/callback")
def oauth_callback(request: Request, session: SQLAlchemySession = Depends(get_db) ):
    """
    Gère la redirection après l'authentification OAuth de Google.
    """
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
    flow.redirect_uri = CALENDAR_REDIRECT_URI

    authorization_response = str(request.url)
    print(f"URL complète reçue : {authorization_response}")  # Debugging

    # Récupérer `user_id` depuis `state`
    user_id = request.query_params.get("state")
    if not user_id or not user_id.isdigit():
        raise HTTPException(status_code=400, detail="User ID is missing or invalid.")

    user_id = int(user_id)  # Convertir en entier

    # Échanger le `code` contre un token Google
    flow.fetch_token(authorization_response=authorization_response)
    credentials = flow.credentials

    access_token = credentials.token
    refresh_token = credentials.refresh_token  # Permet d'augmenter le temps durant lequel on ne demande pas à l'user de se connecter à Google

    # Stocker le token en base de données
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé.")

    user.google_token = json.dumps({
        "access_token": access_token,
        "refresh_token": refresh_token if refresh_token else user.google_refresh_token
    })

    session.commit()

    # Rediriger vers la page principale
    return RedirectResponse(url=os.getenv("FRONTEND_URL", "http://localhost:3000") + "/main")


@app.get("/refresh-token")
def refresh_google_token(user_id: int, session: SQLAlchemySession = Depends(get_db)):
    """
    Utilise le refresh_token pour générer un nouveau token d'accès sans redemander OAuth.
    """
    return _refresh_google_token(user_id, session)


def _refresh_google_token(user_id: int, session: SQLAlchemySession):
    """
    Version interne de refresh_google_token pour être appelée directement 
    par d'autres fonctions sans passer par le système de dépendances de FastAPI.
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return {"connected": False, "error": "Utilisateur introuvable."}
    
    if not user.google_token:
        return {"connected": False, "error": "No Google token found."}

    try:
        # Charger les tokens existants
        token_data = json.loads(user.google_token)
        refresh_token = token_data.get("refresh_token")
        
        if not refresh_token:
            return {"connected": False, "error": "No refresh token available."}

        # Rafraîchir le token
        flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
        flow.fetch_token(
            token_uri="https://oauth2.googleapis.com/token",
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            refresh_token=refresh_token
        )

        # Mettre à jour les tokens
        new_access_token = flow.credentials.token

        user.google_token = json.dumps({
            "access_token": new_access_token,
            "refresh_token": refresh_token  # On garde l'ancien refresh_token
        })
        session.commit()

        return {"connected": True, "message": "Token refreshed successfully."}

    except Exception as e:
        return {"connected": False, "error": str(e)}


def get_google_calendar_service(user_id, session: SQLAlchemySession = Depends(get_db)):
    """
    Renvoie un service Google Calendar authentifié pour un utilisateur en récupérant son token OAuth depuis la BDD.
    """
    return _get_google_calendar_service(user_id, session)


def _get_google_calendar_service(user_id, session: SQLAlchemySession):
    """
    Version interne de get_google_calendar_service pour être appelée directement 
    par d'autres fonctions sans passer par le système de dépendances de FastAPI.
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user or not user.google_token:
        raise HTTPException(status_code=401, detail="L'utilisateur doit se connecter via Google OAuth")

    try:
        # Convertir le JSON en objet Credentials
        token_data = json.loads(user.google_token)
        credentials = Credentials(
            token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET
        )

        # Vérifier si le token a expiré et le rafraîchir si nécessaire
        if credentials.expired and credentials.refresh_token:
            refresh_response = _refresh_google_token(user_id, session)
            if not refresh_response.get("connected", False):
                raise HTTPException(status_code=401, detail="Failed to refresh Google token.")

            # Charger à nouveau les credentials après la mise à jour
            token_data = json.loads(user.google_token)
            credentials = Credentials(
                token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token"),
                token_uri="https://oauth2.googleapis.com/token",
                client_id=CLIENT_ID,
                client_secret=CLIENT_SECRET
            )

        service = build("calendar", "v3", credentials=credentials)
        return service

    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Token Google invalide. Veuillez vous reconnecter.")


@app.get("/check-google-token")
def check_google_token(user_id: int, session: SQLAlchemySession = Depends(get_db)):
    """
    Vérifie si un utilisateur a un token Google valide en base de données.
    """
    return _check_google_token(user_id, session)


def _check_google_token(user_id: int, session: SQLAlchemySession):
    """
    Version interne de check_google_token pour être appelée directement 
    par d'autres fonctions sans passer par le système de dépendances de FastAPI.
    Vérifie également si le token a les permissions nécessaires pour le calendrier.
    """
    user = session.query(User).filter(User.id == user_id).first()

    if not user or not user.google_token:
        return {"connected": False}
        
    try:
        # Tester si le token a les permissions pour le calendrier
        service = _get_google_calendar_service(user_id, session)
        # Faire une petite requête pour vérifier les permissions
        service.calendarList().list(maxResults=1).execute()
        return {"connected": True}
    except Exception as e:
        print(f"Token présent mais permissions insuffisantes: {str(e)}")
        return {"connected": False}

@app.get("/debug-google-token")
def debug_google_token(user_id: int, session: SQLAlchemySession = Depends(get_db) ):
    """
    Vérifie si le token Google est bien stocké dans la base de données.
    """
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return {"message": "Utilisateur non trouvé."}
    
    return {"google_token": user.google_token or "Aucun token enregistré"}


# Modèle pour les données reçues
class RegisterRequest(BaseModel):
    email: str
    password: str

@app.post("/register")
def register_user(request: RegisterRequest, session: SQLAlchemySession = Depends(get_db) ):
    email = request.email
    password = request.password

    # Vérifier si le mot de passe a au moins 8 caractères
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Le mot de passe doit contenir au moins 8 caractères")

    # Vérifier si l'utilisateur existe déjà
    existing_user = session.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Hashage du mot de passe et création de l'utilisateur
    hashed_password = bcrypt.hash(password)
    user = User(email=email, password=hashed_password, isMailChecked=True, nbCurves=0)
    session.add(user)
    session.commit()
    current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()
    t1 = current_time - 100000
    t2 = current_time - 80000
    t3 = current_time - 50000
    t4 = current_time - 35000
    t5 = current_time
    
    K=0.8
    C1=3600 * 1.5
    C2=2
    step = 100

    i = 5 - 1
    timer = max((C1*C2**i),0) #on a enlevé -temps_ecoule ici
    print("timer par defaut", timer)

    future_time_points = []
    next_future_time_point = current_time+timer
    future_time_points.append(next_future_time_point)
    for j in range(i+1,i+3): #pour les valeurs de j suivantes : i+1 , i+2
        next_future_time_point = next_future_time_point + (C1*C2**(j))
        future_time_points.append(next_future_time_point)
 

    # Ajouter la révision par défaut pour cet utilisateur
    default_revision = Revision(
        user_id=user.id,
        name="Example Curve",
        time_points=f"[{t1}, {t2}, {t3}, {t4}, {t5}]",  # Stocké sous forme de JSON
        future_time_points = json.dumps(future_time_points),
        K=K,
        C1=C1,
        C2=C2,
        step=step,
        notifications_enabled = False,
        timer = timer,
        synchroGoogleCalendar = False, 
        vue = "linear",
        mail_sended = False,
        nbRevision = 5  # 5 points de temps initiaux = 5 révisions
    )
    session.add(default_revision)
    session.commit()


    print("User registered successfully, with default revision added")

    return {"message": "User registered successfully, with default revision added", "user_id": user.id}


# Modèle pour les données reçues
class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/login")
def login_user(request: LoginRequest, session: SQLAlchemySession = Depends(get_db) ):
    user = session.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not bcrypt.verify(request.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {"message": "Login successful", "user_id": user.id}


@app.get("/user-revisions/{user_id}")#apellée depuis la page d'accueil
def get_user_revisions(user_id: int, session: SQLAlchemySession = Depends(get_db) ):
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    revisions = session.query(Revision).filter(Revision.user_id == user_id).all()
    return {"revisions": [r.__dict__ for r in revisions]}




"""WEBHOOK
L'utilisateur initie un abonnement → Redirection vers Stripe
Stripe confirme l'abonnement → Envoie un webhook à ton serveur
Ton serveur écoute l'événement et met à jour is_premium = True dans la base de données
Lors de l'expiration, Stripe envoie un événement et ton serveur met à jour is_premium = False"""
# Configuration Stripe
WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")  # Secret Stripe
stripe.api_key = os.getenv("STRIPE_API_KEY")  # Clé API Stripe

class PaymentRequest(BaseModel):
    user_id: int
    return_url: str = "/main"  # URL où l'utilisateur était avant le paiement

@app.post("/create-checkout-session")
def create_checkout_session(request: PaymentRequest, session: SQLAlchemySession = Depends(get_db)):
    user = session.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_premium:
        raise HTTPException(status_code=400, detail="User is already a premium member.")

    # On utilise l'URL fournie pour la redirection
    return_url = request.return_url

    # Vérifier si `return_url` a déjà un `?`, sinon l'ajouter correctement
    separator = "&" if "?" in return_url else "?"

    success_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}{return_url}{separator}status=success"
    cancel_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}{return_url}{separator}status=canceled"

    # Utilisation d'un produit préexistant avec son ID de prix
    price_id = "price_1RC4gKBOCpvUliVsAC4WJoOX"  

    stripe_session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        metadata={"user_id": str(user.id)},
        line_items=[{
            'price': price_id,  # Référence directe à l'ID du prix au lieu de créer un produit
            'quantity': 1,
        }],
        mode='subscription',  # Mode abonnement
        success_url=success_url,
        cancel_url=cancel_url,
    )

    return {"url": stripe_session.url}


@app.post("/stripe-webhook")
async def stripe_webhook(request: Request, session: SQLAlchemySession = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, WEBHOOK_SECRET)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Gestion des différents événements d'abonnement
    if event["type"] == "checkout.session.completed":
        # Abonnement créé et payé
        stripe_session = event["data"]["object"]
        user_id = stripe_session.get("metadata", {}).get("user_id")

        if user_id:
            user = session.query(User).filter(User.id == int(user_id)).first()
            if user:
                try:
                    # Stocke l'ID de l'abonnement pour le suivi
                    user.is_premium = True
                    user.stripe_subscription_id = stripe_session.get("subscription")
                    session.commit()
                    print(f"User {user.email} (ID: {user.id}) is now premium with subscription {user.stripe_subscription_id}!")
                except Exception as e:
                    session.rollback()
                    print(f"Error updating user premium status: {e}")
    
    elif event["type"] == "customer.subscription.deleted" or event["type"] == "customer.subscription.updated":
        # Abonnement terminé ou mis à jour
        subscription = event["data"]["object"]
        subscription_id = subscription.get("id")
        
        # Chercher l'utilisateur par son ID d'abonnement
        user = session.query(User).filter(User.stripe_subscription_id == subscription_id).first()
        
        if user:
            try:
                # Vérifier l'état de l'abonnement
                if event["type"] == "customer.subscription.deleted" or subscription.get("status") in ["canceled", "unpaid"]:
                    user.is_premium = False
                    session.commit()
                    print(f"User {user.email} (ID: {user.id}) is no longer premium (subscription ended)!")
            except Exception as e:
                session.rollback()
                print(f"Error updating user premium status: {e}")

    return {"status": "success"}

@app.get("/auth/google")
def auth_with_google():
    """
    Redirige l'utilisateur vers Google pour s'authentifier (login/register).
    Ne demande pas l'accès au calendrier, seulement à l'identité.
    """
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=AUTH_SCOPES)
    flow.redirect_uri = AUTH_REDIRECT_URI

    authorization_url, state = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes="false"  # Important: ne pas inclure les scopes déjà accordés
    )

    return {"url": authorization_url}

@app.get("/auth/google/callback")
async def auth_google_callback(request: Request, session: SQLAlchemySession = Depends(get_db)):
    """
    Gère la redirection après l'authentification Google (login/register).
    Fait un "upsert" : si l'email existe, connexion; sinon, création et connexion.
    """
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=AUTH_SCOPES)
    flow.redirect_uri = AUTH_REDIRECT_URI

    # Récupérer le code d'autorisation de Google
    authorization_response = str(request.url)
    flow.fetch_token(authorization_response=authorization_response)
    credentials = flow.credentials

    # Récupérer les informations du profil Google
    userinfo_response = requests.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {credentials.token}"}
    )
    
    if userinfo_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Impossible de récupérer les informations utilisateur")
    
    userinfo = userinfo_response.json()
    email = userinfo.get("email")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email non trouvé dans les informations Google")
    
    # Vérifier si l'utilisateur existe déjà
    user = session.query(User).filter(User.email == email).first()
    
    # Si l'utilisateur n'existe pas, le créer (register)
    if not user:
        # Générer un mot de passe aléatoire (l'utilisateur se connectera via Google)
        import secrets
        random_password = secrets.token_hex(16)
        hashed_password = bcrypt.hash(random_password)
        
        user = User(
            email=email, 
            password=hashed_password, 
            isMailChecked=True,  # Email vérifié automatiquement via Google
            nbCurves=0
        )
        session.add(user)
        session.commit()
        
        # Ajouter la révision par défaut pour cet utilisateur (comme dans register_user)
        current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()
        t1 = current_time - 100000
        t2 = current_time - 80000
        t3 = current_time - 50000
        t4 = current_time - 35000
        t5 = current_time
        K = 0.8
        C1 = 3600 * 1.5
        C2 = 2
        step = 100

        timer = max((C1*C2**(5-1)), 0)
        
        future_time_points = []
        next_future_time_point = current_time + timer
        future_time_points.append(next_future_time_point)
        for j in range((5-1)+1, (5-1)+3):
            next_future_time_point = next_future_time_point + (C1*C2**(j))
            future_time_points.append(next_future_time_point)
        
        default_revision = Revision(
            user_id=user.id,
            name="Example Curve",
            time_points=f"[{t1}, {t2}, {t3}, {t4}, {t5}]",
            future_time_points=json.dumps(future_time_points),
            K=K,
            C1=C1,
            C2=C2,
            step=step,
            notifications_enabled=False,
            timer=timer,
            synchroGoogleCalendar=False,
            vue="linear",
            mail_sended=False,
            nbRevision = 5  # 5 points de temps initiaux = 5 révisions
        )
        session.add(default_revision)
        
        
        session.commit()
        
        print(f"Nouvel utilisateur créé via Google: {email}")
    
    # Stocker les informations de token (pour l'authentication uniquement, pas pour le calendrier)
    user.google_token = json.dumps({
        "access_token": credentials.token,
        "refresh_token": credentials.refresh_token if credentials.refresh_token else None
    })
    session.commit()
    
    # Rediriger vers la page principale avec l'ID utilisateur
    redirect_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?user_id={user.id}"
    return RedirectResponse(url=redirect_url)

# Nouveau endpoint pour l'autorisation du calendrier (remplace l'ancien /oauth/login)
@app.get("/oauth/calendar")
def authorize_calendar(user_id: int = Query(None, description="ID de l'utilisateur")):
    """
    Redirige l'utilisateur vers Google pour autoriser l'accès à son agenda.
    """
    if user_id is None:
        raise HTTPException(status_code=400, detail="User ID is required.")

    try:
        # Vérifier si l'utilisateur existe
        session = next(get_db())
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
            
        flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
        flow.redirect_uri = CALENDAR_REDIRECT_URI

        # Inclure `user_id` dans `state` pour le récupérer après
        authorization_url, state = flow.authorization_url(
            prompt="consent",  # Toujours demander l'autorisation, même si déjà accordée
            state=str(user_id),
            access_type="offline",  # Permet d'obtenir un refresh_token
            include_granted_scopes="false"  # Important: ne pas inclure les scopes déjà accordés
        )

        return {"url": authorization_url}
    except Exception as e:
        print(f"Erreur lors de la génération de l'URL d'autorisation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authorization URL generation failed: {str(e)}")

# Nouveau callback pour l'autorisation du calendrier (remplace l'ancien /oauth/callback)
@app.get("/oauth/calendar/callback")
def calendar_oauth_callback(request: Request, session: SQLAlchemySession = Depends(get_db)):
    """
    Gère la redirection après l'authentification OAuth pour le calendrier Google.
    """
    try:
        flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
        flow.redirect_uri = CALENDAR_REDIRECT_URI

        authorization_response = str(request.url)
        print(f"URL complète reçue pour le calendrier : {authorization_response}")  # Debugging

        # Récupérer `user_id` depuis `state`
        user_id = request.query_params.get("state")
        if not user_id or not user_id.isdigit():
            print("Erreur: User ID manquant ou invalide")
            # Rediriger l'utilisateur vers la page principale avec un message d'erreur
            return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=error&reason=invalid_state")

        user_id = int(user_id)  # Convertir en entier

        # Échanger le `code` contre un token Google
        try:
            flow.fetch_token(authorization_response=authorization_response)
        except Exception as e:
            print(f"Erreur lors de l'échange du code d'autorisation: {str(e)}")
            # Au lieu de renvoyer une erreur 400, rediriger l'utilisateur vers la page principale
            # avec un message d'erreur qui peut être traité par le frontend
            return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=error&reason=token_exchange&user_id={user_id}")

        credentials = flow.credentials

        access_token = credentials.token
        refresh_token = credentials.refresh_token

        # Stocker le token en base de données
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            print(f"Utilisateur non trouvé: {user_id}")
            return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=error&reason=user_not_found")

        # Mise à jour du token pour le calendrier (séparé du token d'authentification)
        try:
            current_token_data = {}
            if user.google_token:
                current_token_data = json.loads(user.google_token)
            
            user.google_token = json.dumps({
                "access_token": access_token,
                "refresh_token": refresh_token if refresh_token else current_token_data.get("refresh_token")
            })
            session.commit()
        except Exception as e:
            print(f"Erreur lors de la mise à jour du token: {str(e)}")
            session.rollback()
            return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=error&reason=token_update")

        # Rediriger vers la page principale avec un paramètre pour indiquer que l'autorisation du calendrier est terminée
        return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=success&user_id={user_id}")
    
    except Exception as e:
        print(f"Erreur inattendue dans le callback OAuth: {str(e)}")
        return RedirectResponse(url=f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/main?calendar_auth=error&reason=unknown")

@app.get("/renew-calendar-auth")
def renew_calendar_auth(user_id: int = Query(None, description="ID de l'utilisateur")):
    """
    Redirige l'utilisateur vers Google pour renouveler l'autorisation d'accès à son agenda.
    Cette fonction est identique à /oauth/calendar mais avec un message plus explicite.
    """
    if user_id is None:
        raise HTTPException(status_code=400, detail="User ID is required.")

    try:
        # Vérifier si l'utilisateur existe
        session = next(get_db())
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
            
        flow = Flow.from_client_config(CLIENT_CONFIG, scopes=CALENDAR_SCOPES)
        flow.redirect_uri = CALENDAR_REDIRECT_URI

        # Inclure `user_id` dans `state` pour le récupérer après
        authorization_url, state = flow.authorization_url(
            prompt="consent",  # Force à demander l'autorisation, même si déjà accordée
            state=str(user_id),
            access_type="offline",  # Permet d'obtenir un refresh_token
            include_granted_scopes="false"  # Important: ne pas inclure les scopes déjà accordés
        )

        return {"url": authorization_url}
    except Exception as e:
        print(f"Erreur lors de la génération de l'URL de renouvellement: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authorization URL generation failed: {str(e)}")