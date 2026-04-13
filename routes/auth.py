"""Rutas de autenticacion OAuth2 con Google."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow

from config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI, GOOGLE_SCOPES
from services.google_sheets import GoogleSheetsService

router = APIRouter(prefix="/auth", tags=["Autenticacion"])


def _create_flow() -> Flow:
    client_config = {
        "web": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [GOOGLE_REDIRECT_URI],
        }
    }
    flow = Flow.from_client_config(client_config, scopes=GOOGLE_SCOPES)
    flow.redirect_uri = GOOGLE_REDIRECT_URI
    return flow


@router.get("/google")
async def auth_google():
    """Inicia flujo OAuth2 con Google."""
    flow = _create_flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return RedirectResponse(url=auth_url)


@router.get("/google/callback")
async def auth_google_callback(request: Request):
    """Recibe el code de Google y almacena tokens."""
    code = request.query_params.get("code")
    if not code:
        return {"error": "No se recibio codigo de autorizacion"}

    flow = _create_flow()
    flow.fetch_token(code=code)
    credentials = flow.credentials

    sheets_service = GoogleSheetsService()
    await sheets_service.save_tokens(credentials)

    return RedirectResponse(url="/admin")
