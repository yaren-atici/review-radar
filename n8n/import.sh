#!/bin/sh
set -e
# the credential file needs the real password, so it is built here and never saved in the repo
sed "s/__PASSWORD__/$POSTGRES_PASSWORD/" /setup/credentials.template.json > /tmp/credentials.json
n8n import:credentials --input=/tmp/credentials.json
n8n import:workflow --input=/setup/review_radar.json
n8n import:workflow --input=/setup/weekly_note.json
rm /tmp/credentials.json
n8n publish:workflow --id=reviewRadarMain
n8n publish:workflow --id=reviewRadarDigest
