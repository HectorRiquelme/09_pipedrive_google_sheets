# Sync Pipedrive - Google Sheets

Servicio de sincronizacion bidireccional entre Pipedrive CRM y Google Sheets.

**Autor:** Hector Riquelme

## Requisitos

- Python 3.11+
- Cuenta Pipedrive con API token
- Proyecto en Google Cloud con OAuth2 configurado y Sheets API habilitada

## Instalacion

```bash
cd 09_pipedrive_google_sheets
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
cp .env.example .env         # Editar con tus credenciales
```

## Configuracion

1. Copiar `.env.example` a `.env` y completar las variables.
2. En Google Cloud Console: crear credenciales OAuth2 tipo "Aplicacion web", agregar `http://localhost:8000/auth/google/callback` como URI de redireccion.
3. En Pipedrive: obtener API token desde Configuracion > Personal > API.
4. Crear una Google Sheet y copiar su ID desde la URL.

## Ejecucion

```bash
uvicorn main:app --reload --port 8000
```

## Endpoints principales

| Ruta | Metodo | Descripcion |
|------|--------|-------------|
| `/auth/google` | GET | Inicia OAuth2 con Google |
| `/auth/google/callback` | GET | Callback OAuth2 |
| `/webhook/pipedrive` | POST | Recibe webhooks de Pipedrive |
| `/api/status` | GET | Estado de sincronizacion |
| `/api/sync/full` | POST | Fuerza sync completa |
| `/admin` | GET | Panel de administracion |
| `/admin/logs` | GET | Logs de sincronizacion |
| `/admin/config` | GET | Configuracion de mapeo |
| `/docs` | GET | Documentacion OpenAPI |

## Webhook Pipedrive

Registrar webhook en Pipedrive apuntando a:
```
https://tu-dominio.com/webhook/pipedrive
```
Eventos: `deal.added`, `deal.updated`.

## Mapeo de campos

Editar `field_mapping.json` o desde el panel `/admin/config`.
