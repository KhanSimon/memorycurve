# Environnement Sécurisé pour Memory Curve Backend

Ce projet utilise désormais des variables d'environnement pour stocker toutes les informations sensibles au lieu de les coder en dur dans les fichiers source.

## Configuration

1. Toutes les informations sensibles sont stockées dans le fichier `.env` à la racine du dossier backend.
2. Ce fichier ne doit jamais être commité dans Git (il est déjà ajouté à `.gitignore`).
3. Les variables d'environnement sont chargées automatiquement à l'exécution grâce à `python-dotenv`.

## Variables d'environnement configurées

- **Google OAuth** : `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
- **Stripe** : `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET`
- **Brevo (Email)** : `BREVO_API_KEY`, `BREVO_MAIL_FROM`, `BREVO_NAME`

## Modifications importantes

### Élimination de la dépendance au fichier `config/cle.json`

Avant, l'application utilisait directement le fichier `config/cle.json` pour l'authentification Google OAuth via la méthode `Flow.from_client_secrets_file()`. Ce fichier contient des informations sensibles qui ne devraient pas être versionnées.

Nous avons :
1. Remplacé tous les appels à `Flow.from_client_secrets_file()` par `Flow.from_client_config()`
2. Créé un dictionnaire `CLIENT_CONFIG` dans le code qui reprend la structure du fichier JSON original
3. Ce dictionnaire utilise les variables d'environnement pour les valeurs sensibles
4. Ajouté `config/cle.json` au `.gitignore`

Le fichier `config/cle.json` peut être conservé localement comme référence, mais il n'est plus nécessaire au fonctionnement de l'application.

## Comment activer l'environnement avec les variables d'environnement

Deux méthodes sont disponibles :

### Méthode 1 : Activation standard avec chargement automatique

```bash
source .venv/bin/activate.custom
```

Cette commande active l'environnement virtuel et charge automatiquement les variables d'environnement.

### Méthode 2 : Activation standard puis chargement manuel

```bash
source .venv/bin/activate
python -c "from dotenv import load_dotenv; load_dotenv()"
```

## Pour les nouveaux développeurs

Si vous êtes un nouveau développeur travaillant sur le projet, vous devrez :

1. Créer votre propre fichier `.env` à la racine du dossier backend
2. Demander les valeurs des variables sensibles à l'administrateur du projet
3. Suivre la structure suivante pour votre fichier `.env` :

```
# Google OAuth Configuration
GOOGLE_CLIENT_ID="your-google-client-id"
GOOGLE_CLIENT_SECRET="your-google-client-secret"

# Stripe Configuration
STRIPE_API_KEY="your-stripe-api-key"
STRIPE_WEBHOOK_SECRET="your-stripe-webhook-secret"

# Brevo Configuration
BREVO_API_KEY="your-brevo-api-key"
BREVO_MAIL_FROM="support@memorycurve.fr"
BREVO_NAME="Memory Curve"
```

## Sécurité

- Ne partagez jamais vos clés API ou secrets.
- Ne commettez jamais le fichier `.env` dans Git.
- Si une clé est compromise, changez-la immédiatement.

## Mise à jour du fichier pyproject.toml

Le fichier `pyproject.toml` a été mis à jour pour inclure `python-dotenv` comme dépendance. Si vous mettez à jour votre environnement, exécutez :

```bash
uv add --frozen python-dotenv
``` 