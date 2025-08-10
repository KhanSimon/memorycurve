#Code pour envoyer un mail pour notifier de reviser. Ce code devrait run constament. Pas que quand l'app se run
from __future__ import print_function
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import datetime, json, os
from main import app
from models import Revision
from database import SessionLocal

import brevo_python
from brevo_python.rest import ApiException
from pprint import pprint

# Chargement des variables d'environnement
from dotenv import load_dotenv
load_dotenv()  # Charge les variables d'environnement depuis .env

# Configuration Brevo
APIKEY = os.getenv("BREVO_API_KEY")
MAIL_FROM = os.getenv("BREVO_MAIL_FROM")
NAME = os.getenv("BREVO_NAME")


async def send_notification_email(to_email: str, revision_name: str):
    """Envoie un email de notification de révision."""
    # Configure API key authorization: api-key
    configuration = brevo_python.Configuration()
    configuration.api_key['api-key'] = APIKEY

    # create an instance of the API class
    api_instance = brevo_python.TransactionalEmailsApi(brevo_python.ApiClient(configuration))
    subject = "Time for your next revision!"
    sender = {"name":NAME,"email":MAIL_FROM}
    replyTo = {"name":NAME,"email":MAIL_FROM}
    html_content = f"<html><body><h1>Titre de la revision: {revision_name} </h1></body></html>" 
    to = [{"email": to_email}]
    params = {"parameter":"My param value","subject":"New Subject"}


    send_smtp_email = brevo_python.SendSmtpEmail(to=to,  reply_to=replyTo,
                                                html_content=html_content, sender=sender, subject=subject) # SendSmtpEmail | Values to send a transactional email
    try:
        # Send a transactional email
        api_response = api_instance.send_transac_email(send_smtp_email)
        pprint(api_response)
    except ApiException as e:
        print("Exception when calling TransactionalEmailsApi->send_transac_email: %s\n" % e)




async def check_timers():
    print("check_timers lancé")
    # On créé une session manuellement, 
    db = SessionLocal()
    try:
        current_time = datetime.datetime.now(datetime.timezone.utc).timestamp()
        # On récupére les révisions via la session 
        revisions = db.query(Revision).filter(Revision.notifications_enabled == True and Revision.mail_sended == False).all()

        for revision in revisions:
            try:
                time_points = json.loads(revision.time_points)
                timer = revision.timer
                # Condition : Si (timer + dernier point de temps) < maintenant => on envoie un mail
                if (timer + time_points[-1]) < current_time: 
                    user = revision.user
                    await send_notification_email(user.email, revision.name)

                    # Couper la notification jusqu'à la prochaine révision :
                    revision.mail_sended = True
                    db.commit()
                    

                    
            except (TypeError, ValueError) as e:
                print(f"Error processing revision {revision.name}: {e}")
    finally:
        # 3) Ne pas oublier de fermer la session 
        db.close()

scheduler = AsyncIOScheduler()
# On planifie la fonction asynchrone check_timers toutes les X minutes
scheduler.add_job(check_timers, "interval", minutes=10)  # ou minutes=5, etc.

@app.on_event("startup")
async def on_startup():
    """Au démarrage de l'app, démarrer le scheduler."""
    scheduler.start()
    print("AsyncIOScheduler started!")

@app.on_event("shutdown")
async def on_shutdown():
    """À l'arrêt de l'app, arrêter proprement le scheduler."""
    scheduler.shutdown()
    print("Scheduler shut down!")