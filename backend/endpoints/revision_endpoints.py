from zoneinfo import ZoneInfo
from fastapi import HTTPException, Depends, Query
from sqlalchemy.orm import Session

from main import app   # Import de l'app définie dans main.py
from database import get_db
from models import Revision, User
import numpy as np
import json
import datetime
from sqlalchemy.orm import Session as SQLAlchemySession

from pydantic import BaseModel

from .user_endpoints import get_google_calendar_service, check_google_token, refresh_google_token, is_premium_user, _check_google_token, _refresh_google_token, _get_google_calendar_service
#le "." signigie : import dans le meme dossier 

# Fonction pour calculer la courbe d'Ebbinghaus
def forgetting_curve(t: float, K: float, C1: float, C2: float, i: int) -> float:
    return 100*np.exp(t * np.log(K) / (C1 * (C2 ** (i))))

class AddTimePointRequest(BaseModel):
    user_id: int
    revision_name: str
    new_time_point: int
    


@app.post("/add-time-point")
def add_time_point(request: AddTimePointRequest, session: SQLAlchemySession = Depends(get_db) ):
    """
    Ajoute un nouveau temps à la révision spécifiée par l'utilisateur.
    """
    user_id = request.user_id
    revision_name = request.revision_name
    new_time_point = request.new_time_point

    if not user_id or not revision_name:
        raise HTTPException(status_code=400, detail="User ID and revision name are required.")

    # Récupérer l'utilisateur
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    # Récupérer la révision
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Revision not found.")

    # Vérifier la limite de révisions par courbe pour utilisateurs non premium
    if not user.is_premium and revision.nbRevision >= 5:
        raise HTTPException(status_code=403, detail="Maximum number of revisions reached for this memory curve (5 revisions max). Upgrade to premium for unlimited revisions.")

    # Ajouter le nouveau temps à `time_points`
    try:
        time_points = json.loads(revision.time_points)#lecture de la bdd
        if new_time_point in time_points:
            raise HTTPException(status_code=400, detail="Time point already exists.")

        time_points.append(new_time_point)
        time_points.sort()  # Tri des points de temps
        revision.time_points = json.dumps(time_points)#ecriture dans la bdd

        # Incrémenter le compteur de révisions pour cette courbe
        revision.nbRevision += 1

        #calcul et maj du timer
        ancienTimer = revision.timer
        print("ancien timer", ancienTimer)
        C1, C2  = revision.C1, revision.C2
        temps_ecoule = time_points[-1]-time_points[0]
        i = len(time_points) - 1
        #timer = max((C1*C2**i)-(temps_ecoule),0)#pourquoi temps écoulé ? , essayer de l'enlever : 
        timer = max((C1*C2**i),0)
        revision.timer = timer
        print("nouveau timer : " ,timer)

        #création du tableau future time points
        current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()
        
        future_time_points = []
        next_future_time_point = current_time+timer
        future_time_points.append(next_future_time_point)
        for j in range(i+1,i+3): #pour les valeurs de j suivantes : i+1 , i+2
            print("j",j)
            next_future_time_point = next_future_time_point + (C1*C2**(j))
            future_time_points.append(next_future_time_point)
        print(" time points : ",time_points)
        print("future time points : ",future_time_points)
        revision.future_time_points = json.dumps(future_time_points)
        revision.mail_sended = False
        session.commit()

        #Google :
        if revision.synchroGoogleCalendar:
            try:
                add_event_to_google_calendar(user_id, revision_name, new_time_point, session)
                update_future_events(user_id, revision_name, future_time_points, session)
            except HTTPException as e:
                # Si l'erreur est liée aux permissions Google Calendar
                if "insufficient authentication scopes" in str(e.detail).lower() or "insufficient permission" in str(e.detail).lower():
                    # On enregistre quand même le time point dans notre base de données
                    # mais on informe l'utilisateur qu'il doit réautoriser le calendrier
                    return {
                        "message": "Time point added successfully, but calendar permissions expired.",
                        "time_points": time_points,
                        "needs_calendar_reauth": True
                    }
                else:
                    # Si c'est une autre erreur, on la propage
                    raise e
        

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating time points: {str(e)}")

    return {"message": "Time point added successfully.", "time_points": time_points}



# Modèle pour la requête
class AddMemoryCurveRequest(BaseModel):
    user_id: int
    revision_name: str
    K: float
    C1: float
    C2: float
    step: int
    synchroGoogleCalendar : bool
    

@app.post("/add-memory-curve")
def add_memory_curve(request: AddMemoryCurveRequest, session: SQLAlchemySession = Depends(get_db) ):
    """
    Ajoute une nouvelle courbe à la base de données avec un timepoint actuel.
    """
    user_id = request.user_id
    revision_name = request.revision_name
    K = request.K
    C1 = request.C1
    C2 = request.C2
    #step = request.step #à decommenter si on veut un step dynamique
    step = 100
    synchroGoogleCalendar = request.synchroGoogleCalendar
    
    # Récupérer l'utilisateur
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Vérifier les limitations pour utilisateurs non premium
    if not user.is_premium:
        # Vérifier si l'utilisateur a déjà atteint la limite de 3 courbes de mémoire
        if user.nbCurves >= 3:
            raise HTTPException(status_code=403, detail="Maximum number of memory curves reached for non-premium users (3 curves max). Upgrade to premium for unlimited memory curves.")
        
        # Vérifier si l'email est vérifié
        if not user.isMailChecked:
            raise HTTPException(status_code=403, detail="Please verify your email address before creating a memory curve.")

    # Vérifier si une révision avec le même nom existe déjà pour cet utilisateur
    existing_revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if existing_revision:
        raise HTTPException(status_code=400, detail=f"Revision '{revision_name}' already exists for this user.")

    # Générer le timepoint actuel (timestamp)
    current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()


    # Ajouter la révision à la base de données
    new_revision = Revision(
        user_id=user_id,
        name=revision_name,
        time_points=json.dumps([current_time]),  # Initialiser avec le timepoint actuel
        future_time_points=json.dumps([]),
        K=K,
        C1=C1,
        C2=C2,
        step=step,
        synchroGoogleCalendar = synchroGoogleCalendar,
        vue = "linear",#vue linéaire par défaut
        nbRevision = 1  # Initialiser le compteur de révisions à 1 pour cette courbe
    )

    session.add(new_revision)

    time_points = json.loads(new_revision.time_points)

    #calcul et maj du timer
    timer = new_revision.timer
    print("ancien timer", timer)
    i = 0
    timer = max((C1*C2**i),0)
    new_revision.timer = timer
    print("nouveau timer : " ,timer)

    future_time_points = []
    next_future_time_point = current_time+timer
    future_time_points.append(next_future_time_point)
    for j in range(i+1,i+3): #pour les valeurs de j suivantes : i+1 , i+2
        print("j",j)
        next_future_time_point = next_future_time_point + (C1*C2**(j))
        future_time_points.append(next_future_time_point)
    print(" time points : ",time_points)
    print("future time points : ",future_time_points)
    new_revision.future_time_points = json.dumps(future_time_points)

    # Incrémenter le compteur de courbes de mémoire de l'utilisateur
    user.nbCurves += 1
    
    session.commit()

    #google :
    if synchroGoogleCalendar:
        # Utiliser la version interne qui prend une session de base de données réelle
        user = session.query(User).filter(User.id == user_id).first()
        has_token = user and user.google_token
        
        google_status = _check_google_token(user_id, session)
        if not google_status["connected"]:
            # Si l'utilisateur a un token (connexion Google) mais n'a pas les permissions pour le calendrier
            if has_token:
                return {
                    "message": "Memory curve added successfully, but calendar permissions required.",
                    "revision_id": new_revision.id,
                    "needs_calendar_auth": True
                }
            else:
                # Essayer de rafraîchir le token (si l'utilisateur a déjà autorisé le calendrier mais le token a expiré)
                refresh_response = _refresh_google_token(user_id, session)
                if not refresh_response.get("connected", False):
                    return {
                        "message": "Memory curve added successfully, but calendar permissions required.",
                        "revision_id": new_revision.id,
                        "needs_calendar_auth": True
                    }

        # Ajouter les événements Google après avoir confirmé la connexion
        try:
            #add_event_to_google_calendar(user_id, revision_name, current_time, session) # ne sert à rien car la fonction d'après suppr les evenements existants 
            update_future_events(user_id, revision_name, future_time_points, session)
        except Exception as e:
            print(f"Failed to add Google Calendar event: {str(e)}")
            # Si on a une erreur d'autorisation, indiquer qu'il faut réautoriser
            if "insufficient authentication scopes" in str(e).lower() or "insufficient permission" in str(e).lower():
                return {
                    "message": "Memory curve added successfully, but calendar permissions required.",
                    "revision_id": new_revision.id,
                    "needs_calendar_auth": True
                }

    return {"message": "Memory curve added successfully.", "revision_id": new_revision.id}







def add_event_to_google_calendar(user_id: str, revision_name: str, timestamp: int, session: SQLAlchemySession = None):
    """
    Ajoute un événement pour une révision dans le calendrier Google de l'utilisateur. 
    Le temps passé en argument est en UTC.
    Le temps est ici converti en fonction du fuseau horaire de l'utilisateur.
    """
    try:
        service = _get_google_calendar_service(user_id, session)  # Rafraîchit le token si besoin

        # Récupérer le fuseau horaire de l'utilisateur depuis Google Calendar
        calendar = service.calendars().get(calendarId='primary').execute()
        user_timezone = calendar.get('timeZone', 'UTC')

        # Convertir le timestamp UTC en datetime localisé dans le fuseau horaire de l'utilisateur
        dt_utc = datetime.datetime.fromtimestamp(timestamp, tz=datetime.UTC)
        dt_local = dt_utc.astimezone(ZoneInfo(user_timezone))

        # Créer l'événement avec le datetime local (pas de "Z", timeZone utilisé correctement)
        event = {
            'summary': f'Revision: {revision_name}',
            'start': {
                'dateTime': dt_local.isoformat(),
                'timeZone': user_timezone
            },
            'end': {
                'dateTime': (dt_local + datetime.timedelta(minutes=30)).isoformat(),
                'timeZone': user_timezone
            },
        }

        created_event = service.events().insert(calendarId="primary", body=event).execute()
        return created_event.get("id")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding event to Google Calendar: {str(e)}")
    

def delete_event_from_google_calendar(user_id: str, event_id: str, session: SQLAlchemySession = None):
    """
    Supprime un événement du calendrier Google de l'utilisateur.
    """
    service = _get_google_calendar_service(user_id, session)

    try:
        service.events().delete(calendarId="primary", eventId=event_id).execute()
        return {"message": "Événement supprimé du calendrier."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur suppression événement: {str(e)}")


def update_future_events(user_id: str, revision_name: str, future_time_points: list, session: SQLAlchemySession = None):
    """
    Supprime les anciens événements des futures révisions et ajoute les nouveaux.
    """
    service = _get_google_calendar_service(user_id, session)

    # Supprimer tous les anciens événements de futures révisions
    try:
        events = service.events().list(calendarId="primary", q=revision_name).execute()
        for event in events.get('items', []):
            service.events().delete(calendarId="primary", eventId=event['id']).execute()
    except Exception as e:
        print(f"Erreur suppression futures révisions: {str(e)}")

    # Ajouter les nouvelles futures révisions
    event_ids = []
    for timestamp in future_time_points:
        print("timestamp : ",timestamp)
        print("date en format YY MM DD HH MM SS : ",datetime.datetime.fromtimestamp(timestamp))
        event_id = add_event_to_google_calendar(user_id, revision_name, timestamp, session)
        event_ids.append(event_id)

    return event_ids
def newArange(a, b, step):
    """
    Fonction pour générer une séquence de nombres avec un pas donné.
    """
    num = int(round((b - a) / step)) + 1
    if num < 0:
        return np.arange(a, b + step, step).tolist()
    return np.linspace(a, b, num).tolist()

@app.get("/get-memory-curve")
def get_memory_curve(
    revision: str = Query(None, description="Nom de la révision (optionnel)"),
    user_id: int = Query(None, description="ID de l'utilisateur"),  # Récupérer l'utilisateur
    session: SQLAlchemySession = Depends(get_db) 
):
    """
    Calcul et retourne les courbes de révision pour la révision demandée.
    """
    if not revision or not user_id:
        raise HTTPException(status_code=400, detail="Revision name and user ID are required.")

    # Récupérer la révision de l'utilisateur depuis la base de données
    db_revision = session.query(Revision).filter(
        Revision.name == revision,
        Revision.user_id == user_id
    ).first()

    if not db_revision:
        raise HTTPException(status_code=404, detail=f"Revision '{revision}' not found for user {user_id}.")

    # Convertir `time_points` de JSON à liste Python
    try:
        time_points = json.loads(db_revision.time_points)
        future_time_points = json.loads(db_revision.future_time_points)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid time_points format in the database.")
    
    C1 = db_revision.C1
    C2 = db_revision.C2
    K = db_revision.K
    vue = db_revision.vue

    # Générer les courbes
    results = []
    current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()

    time_points.append(current_time) 
    for i in range(len(time_points) - 1):
        tNormal = newArange(time_points[i] - time_points[0], time_points[i + 1] - time_points[0], db_revision.step )#temps tel qu'il est affiché sur l'axe des x (en sec)
        tOffset = (np.array(tNormal) - (time_points[i] - time_points[0])).tolist() #temps qui commence toujours à zero puis incrémente +step
        data = []#tableau de paires x, y 
        
        for tnormal, toffset in zip(tNormal, tOffset):
            paireData = {
                "x": tnormal, 
                "y": forgetting_curve(toffset, K, C1, C2, i), 
            }
            data.append(paireData)
        curve = {
            "revision": i,
            "name": f"Revision {i}",
            "data": data,
            "futurecurves": False,
            "pointilles": False,
        }
        results.append(curve)
    
    nbFuturePoints = 1
    future_time_points.insert(0, current_time)
    offset_i = len(time_points)-2
    newStep = db_revision.step * 10 #nouveau step moins gourmant en temps de calcul
    
    print(future_time_points)
    for i in range(len(future_time_points)-nbFuturePoints):
        tNormal = newArange(future_time_points[i] - time_points[0], future_time_points[i + 1] - time_points[0] , newStep )#temps tel qu'il est affiché sur l'axe des x (en sec)
        print("taille tNormal",len(tNormal))
        if i == 0 :
            tOffset = newArange(current_time - time_points[-2], future_time_points[1] - time_points[-2] , newStep)
            print("taille tOffset avec i = 0 : ",len(tOffset))
        else : 
            tOffset = (np.array(tNormal) - (future_time_points[i] - time_points[0])).tolist() #temps qui commence toujours à zero puis incrémente +step
            print("taille tOffset",len(tOffset))
        data = []#tableau de paires x, y 
        data2 = []

        
        for tnormal, toffset in zip(tNormal, tOffset):
            paireData = {
                "x": tnormal, 
                #"y": forgetting_curve(toffset, db_revision.K, db_revision.C1, db_revision.C2, i+offset_i),
                "y": K * 100 if tnormal == tNormal[-1] else -1,#on affiche y seulement si c'est le dernier point du tableau, on le met à -1 sinon pour ne pas l'afficher
            }
            paireData2 = {
                "x": tnormal, 
                "y": forgetting_curve(toffset,K, C1, C2, i+offset_i),
            }
            data.append(paireData)
            data2.append(paireData2)
        curve = {
            "revision": i,
            "name": f"Future revision {i}",
            "data": data,
            "futurecurves": True,
            "pointilles": False,
        }
        curve2 = {
            "revision": i,
            "name": f"Future revision {i}",
            "data": data2,
            "futurecurves": True,
            "pointilles": True,
        }
        results.append(curve)
        results.append(curve2)


   
    """ AUTRE METHODE POUR OBTENIR LE TIMER : 
    #temps écoulé entre la première révision et le current time : 
    temps_ecoule = time_points[-1]-time_points[0] #a decommenter si on ecrit (ajout d'une revision) , l'existance de cette ligne de code  a du sens car le mode debuggage existe
    #temps_ecoule = current_time-time_points[0] #à decommenter si on lit seuelement
    timer = max((C1*C2**i)-(temps_ecoule),0) #C1*C2**i car c'est la valeur de t tel que K = f(t)
    print("temps restant dynamique : ", timer)"""

    timerBdd = db_revision.timer #on récupère le temps restant statique dans la bdd (temps restant lors du submit de la last revision)
    print(timerBdd)
    timerBddDynam = max(- current_time + timerBdd + time_points[-2], 0) #on le rend dynamique : temps restant à l'instant t 
    print("temps restant dynmaique  BDD", timerBddDynam)

    # Calculer jours, heures, minutes, secondes côté backend
    timer_days = timerBddDynam // 86400
    rest_seconds_after_days = timerBddDynam % 86400
    timer_hours = rest_seconds_after_days // 3600
    rest_seconds_after_hours = rest_seconds_after_days % 3600
    timer_minutes = rest_seconds_after_hours // 60

    displayFutureCurves = (timerBddDynam > 0)
    
    if (displayFutureCurves):
        extremeTimePointsDuration = future_time_points[-nbFuturePoints]-time_points[0] + 20000 #on rajoute 2000 pour pouvoir visualiser le point rouge (sans qu'il ne soit tronqué)
    #20000 n'est pas dynamique, problèmatique
    else :
        extremeTimePointsDuration = time_points[-1]-time_points[0]
    print(extremeTimePointsDuration)

    return {
        "extremeDuration": extremeTimePointsDuration,
        "curves": results,
        "timer": {
            "days": int(timer_days),
            "hours": int(timer_hours),
            "minutes": int(timer_minutes),
        },
        "displayFutureCurves": displayFutureCurves,
        "vue": vue,
    }



@app.get("/get-vue")
def get_vue(user_id: str, revision_name: str, session: SQLAlchemySession = Depends(get_db)):
    """
    Récupère la vue actuelle enregistrée pour une révision spécifique.
    """
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Curve not found.")

    return {"vue": revision.vue}


class VueRequest(BaseModel):
    vueType: str
    user_id: str
    revision_name: str
@app.post("/vue")
def setVue(request: VueRequest,session: SQLAlchemySession = Depends(get_db)):
    vueType = request.vueType
    user_id = request.user_id
    revision_name = request.revision_name
    # Vérifier si la révision existe pour l'utilisateur
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Curve not found.")

    # Ajouter un champ `vue` dans la table `Revision` si ce n'est pas fait
    revision.vue = vueType
    session.commit()
    return {"message": f"Vue set to {vueType} successfully"}


@app.post("/add-revision")#apellée depuis la page d'accueil
def add_revision(user_id: int, name: str, time_points: str, K: float, C1: float, C2: float, step: int, session: SQLAlchemySession = Depends(get_db) ):
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Vérifier les limitations pour utilisateurs non premium
    if not user.is_premium:
        # Vérifier si l'utilisateur a déjà atteint la limite de 3 courbes de mémoire
        if user.nbCurves >= 3:
            raise HTTPException(status_code=403, detail="Maximum number of memory curves reached for non-premium users (3 curves max). Upgrade to premium for unlimited memory curves.")
        
        # Vérifier si l'email est vérifié
        if not user.isMailChecked:
            raise HTTPException(status_code=403, detail="Please verify your email address before creating a memory curve.")
    
    revision = Revision(
        user_id=user_id, 
        name=name, 
        time_points=time_points, 
        K=K, 
        C1=C1, 
        C2=C2, 
        step=step,
        nbRevision=1  # Initialiser le compteur de révisions à 1 pour cette courbe
    )
    session.add(revision)
    
    # Incrémenter le compteur de courbes de mémoire de l'utilisateur
    user.nbCurves += 1
    
    session.commit()
    return {"message": "Revision added successfully"}



class UpdateNotificationsRequest(BaseModel):
    user_id: int
    revision_name: str
    enabled: bool

@app.put("/revision-notifications") #seuelement pour les users premiums
def update_notifications(request: UpdateNotificationsRequest,session: SQLAlchemySession = Depends(get_db)):

    user = is_premium_user(request.user_id, session) #appel à is_premium_user, peut déclencher une exception
    user_id = request.user_id
    revision_name = request.revision_name
    enabled = request.enabled
    

    # Vérifier si la révision existe pour l'utilisateur
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Curve not found.")

    # Mettre à jour le champ notifications_enabled
    #print("user id :", user_id, "revision name : ", revision_name,"statut premium : ",user.is_premium, " boolean : " ,enabled )
    revision.notifications_enabled = enabled
    session.commit()
    return {"message": f"Notifications {'enabled' if enabled else 'disabled'} successfully"}


@app.get("/revision-notifications")
def get_notification_status(
    user_id: int = Query(..., description="ID de l'utilisateur"),
    revision_name: str = Query(..., description="Nom de la révision"),
    session: SQLAlchemySession = Depends(get_db)
):
    # Vérifier si la révision existe pour l'utilisateur
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()
    
    if not revision:
        raise HTTPException(status_code=404, detail="Revision not found")
    
    return {"notifications_enabled": revision.notifications_enabled}

 

class DeleteCurveRequest(BaseModel):
  user_id: int
  revision_name: str

@app.delete("/delete-curve")
def delete_curve(request: DeleteCurveRequest, session: SQLAlchemySession = Depends(get_db) ):
    """
    Supprime une courbe de la base de données.
    """
    user_id = request.user_id
    revision_name = request.revision_name

    # Vérifier si la révision existe pour l'utilisateur
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Curve not found.")

    # Récupérer l'utilisateur pour mettre à jour le compteur de courbes
    user = session.query(User).filter(User.id == user_id).first()
    if user and user.nbCurves > 0:
        user.nbCurves -= 1

    # Supprimer la révision
    session.delete(revision)
    session.commit()
    #google :
    if revision.synchroGoogleCalendar : 
        update_future_events(user_id, revision_name, [], session)

    return {"message": "Curve deleted successfully."}


class DeleteLastRevisionRequest(BaseModel):
  user_id: int
  revision_name: str

@app.delete("/delete-last-revision")
def delete_last_revision(request: DeleteLastRevisionRequest, session: SQLAlchemySession = Depends(get_db) ):
    """
    Supprime une courbe de la base de données.
    """
    user_id = request.user_id
    revision_name = request.revision_name

    # Vérifier si la révision existe pour l'utilisateur
    revision = session.query(Revision).filter(
        Revision.user_id == user_id,
        Revision.name == revision_name
    ).first()

    if not revision:
        raise HTTPException(status_code=404, detail="Curve not found.")

    try:
        time_points = json.loads(revision.time_points)
        if len(time_points) <= 1:
            raise HTTPException(status_code=400, detail="Cannot delete the only time point in the curve.")
            
        time_points.pop()
        revision.time_points = json.dumps(time_points)
        
        # Décrémenter le compteur de révisions pour cette courbe
        if revision.nbRevision > 0:
            revision.nbRevision -= 1

        #calcul et maj du timer
        timer = revision.timer
        print("ancien timer", timer)
        C1, C2  = revision.C1, revision.C2
        temps_ecoule = time_points[-1]-time_points[0]
        i = max(len(time_points) - 1, 0)
        timer = max((C1*C2**i),0)
        revision.timer = timer
        print("nouveau timer : " ,timer)

        #création du tableau future time points
        future_time_points = []
        next_future_time_point = time_points[-1]+timer
        future_time_points.append(next_future_time_point)
        for j in range(i+1,i+3): #pour les valeurs de j suivantes : i+1 , i+2
            print("j",j)
            next_future_time_point = next_future_time_point + (C1*C2**(j))
            future_time_points.append(next_future_time_point)
        print(" time points : ",time_points)
        print("future time points : ",future_time_points)
        revision.future_time_points = json.dumps(future_time_points)
        revision.mail_sended = False

        session.commit()

        #google :
        if revision.synchroGoogleCalendar : 
            try:
                #delete_event_from_google_calendar(user_id, time_point_to_delete)#probleme : comment savoir quel revisision supp ? sol : numéroter les revisions dans le calendar
                update_future_events(user_id, revision_name, future_time_points, session)
            except HTTPException as e:
                # Si l'erreur est liée aux permissions Google Calendar
                if "insufficient authentication scopes" in str(e.detail).lower() or "insufficient permission" in str(e.detail).lower():
                    # On enregistre quand même la suppression dans notre BDD
                    # mais on informe l'utilisateur qu'il doit réautoriser le calendrier
                    return {
                        "message": "Time point deleted successfully, but calendar permissions expired.",
                        "needs_calendar_reauth": True
                    }
                else:
                    # Si c'est une autre erreur, on la propage
                    raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating time points: {str(e)}")

    return {"message": "Time point deleted successfully."}

