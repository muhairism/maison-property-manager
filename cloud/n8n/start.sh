#!/bin/sh
set -eu
export N8N_PORT="${PORT:-8080}"
export N8N_LISTEN_ADDRESS=0.0.0.0
mkdir -p "$N8N_USER_FOLDER"
n8n import:workflow --input=/opt/maison/workflow.json
n8n publish:workflow --id=MaisonCloudAssistant
exec n8n start
