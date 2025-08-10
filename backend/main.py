# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from database import init_db
import os
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# On crée l'application
app = FastAPI()

@app.on_event("startup")
def on_startup():
    init_db()

# On configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- On importe nos fichiers de endpoints ---
#  L'ordre n'a pas tellement d'importance, l'essentiel est de faire l'import
#  pour que le décorateur @app.get(...) soit exécuté et enregistre les routes.
import endpoints.user_endpoints
import endpoints.revision_endpoints
import endpoints.mailing

# Montage des fichiers statiques
static_dir = os.path.join(os.path.dirname(__file__), "static")
logger.info(f"Static directory path: {static_dir}")

if os.path.exists(static_dir):
    logger.info(f"Static directory exists. Contents: {os.listdir(static_dir)}")
    # Montage des fichiers statiques pour les ressources JS/CSS
    app.mount("/static", StaticFiles(directory=os.path.join(static_dir, "static")), name="static")
    # Montage des fichiers statiques pour les autres ressources (images, etc.)
    app.mount("/assets", StaticFiles(directory=static_dir), name="assets")
else:
    logger.warning(f"Static directory does not exist at {static_dir}")

# Route catch-all pour servir index.html pour toutes les routes non-API
@app.get("/{path:path}")
async def serve_react_app(path: str):
    # Ne pas interférer avec les routes API et les fichiers statiques
    if path.startswith("api/") or path.startswith("static/") or path.startswith("assets/"):
        return {"message": "API endpoint or static file"}
    
    if os.path.exists(static_dir):
        # Si le fichier existe dans le dossier static, le servir directement
        file_path = os.path.join(static_dir, path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        
        # Sinon, servir index.html
        index_path = os.path.join(static_dir, "index.html")
        logger.info(f"Serving index.html for path {path} from: {index_path}")
        return FileResponse(index_path)
    return {"message": "Static directory not found"}

# Pour run : 
#  pour lancer le back end -> dans un terminal, dans le même repertoire que main.py  : uvicorn main:app --reload
#  pour lancer le front -> dans un autre terminal, dans le même repertoire que App.js  : npm run start