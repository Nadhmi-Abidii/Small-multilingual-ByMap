# Image du service de modération ByMap (IA-01).
# Construction : docker build -t bymap-moderation .
# Lancement    : docker run -d --name bymap-api -p 127.0.0.1:8001:8000 bymap-moderation

# Python 3.12 (même version mineure que l'environnement de développement),
# variante « slim » : Debian minimal, image plus légère.
FROM python:3.12-slim-bookworm

# Pas de fichiers .pyc, logs affichés immédiatement, lecture/écriture en UTF-8.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

# Tesseract OCR et ses langues arabe, française et anglaise (paquets Debian).
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-ara \
        tesseract-ocr-fra \
        tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dépendances Python d'abord : cette couche reste en cache tant que
# requirements.txt ne change pas, même si le code change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code, données et résultats (les exclusions sont dans .dockerignore).
COPY . .

# Le modèle n'est pas copié : il est reconstruit ici avec le script de
# l'étape 3, les mêmes données (data/train.csv) et les mêmes paramètres.
RUN python scripts/train_model.py

# Le serveur ne tourne pas en administrateur (root).
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# 0.0.0.0 : accepter les connexions venant de l'extérieur du conteneur.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
