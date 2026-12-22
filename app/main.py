"""API de modération ByMap IA-01.

Un seul point d'entrée, demandé par le cahier des charges :
    POST /moderate/text   {"text": "..."}
La décision vient entièrement de la cascade (app/cascade.py) : l'API ne fait
que valider la requête, appeler moderate_text() et renvoyer sa réponse.

Lancement :  uvicorn app.main:app --reload
Documentation interactive (Swagger) : http://127.0.0.1:8000/docs
"""

from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.cascade import moderate_text

app = FastAPI(
    title="ByMap · Modération multilingue (IA-01)",
    description="Classe un texte court : acceptable, insult, scam ou spam.",
)


class TextRequest(BaseModel):
    """Corps de la requête : un seul champ obligatoire, de type texte."""

    text: str


class ModerationResponse(BaseModel):
    """Les cinq informations demandées par ByMap."""

    label: Literal["acceptable", "insult", "scam", "spam"]
    score: float
    stage: Literal["rules", "model", "human_review"]
    reason: str
    needs_review: bool


@app.post("/moderate/text", response_model=ModerationResponse)
def moderate(request: TextRequest):
    """Modérer un texte : règles, puis modèle, puis revue humaine si besoin."""
    try:
        return moderate_text(request.text)
    except ValueError as error:
        # Texte vide ou composé uniquement d'espaces : requête invalide.
        raise HTTPException(status_code=422, detail=str(error))
    except FileNotFoundError:
        # Le fichier du modèle manque : le service est temporairement indisponible.
        raise HTTPException(
            status_code=503,
            detail="Modèle indisponible : lancer scripts/train_model.py.",
        )
