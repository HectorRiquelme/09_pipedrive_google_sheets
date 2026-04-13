# Prompt 3 - Sync bidireccional Pipedrive + Google Sheets para PYME

**Stack:** Python, FastAPI, Pipedrive API, Google Sheets API, SQLite

---

Crea un servicio de sincronizacion bidireccional real entre Pipedrive CRM y Google Sheets. Python + FastAPI. Usa Pipedrive API v1 (https://developers.pipedrive.com) y Google Sheets API v4. Implementa: 1) OAuth2 para Google Sheets, API token para Pipedrive, 2) webhook de Pipedrive (deal.updated, deal.added) que actualiza la sheet, 3) polling de Google Sheets cada 5 minutos para detectar cambios manuales, 4) sync bidireccional con campo "last_modified" para resolver conflictos, 5) mapeo de campos configurables (deal name, value CLP, stage, owner, custom fields). SQLite para log de sync. README: crear cuenta Pipedrive sandbox (gratis), crear proyecto Google Cloud, habilitar Sheets API, obtener credenciales OAuth.

---

**IMPORTANTE:** No incluyas referencias a Claude, Claude Code, Anthropic ni ningun asistente IA en commits, README, package.json, comentarios de codigo ni en ningun archivo del proyecto. El unico autor debe ser "Hector Riquelme" con el email y usuario de GitHub "HectorRiquelme".
