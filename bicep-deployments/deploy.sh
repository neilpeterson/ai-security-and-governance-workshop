#!/usr/bin/env bash
# Deploy the mock estate and the agent's services, upload the ticket API and load the data.
#
#   ./deploy.sh <your-public-ip> [resource-group] [location]
#
# Set SEED_RESET=true to replace data that is already loaded. APP_SERVICE_SKU,
# REGIONAL_NAME_SUFFIX, AI, AI_LOCATION, AI_PUBLIC_ACCESS and MODEL_CAPACITY are optional: see workshop/run/1-deploy-azure.md.
set -euo pipefail

IP="${1:?Usage: ./deploy.sh <your-public-ip> [resource-group] [location]}"
RG="${2:-rg-ai-mock-source-msft-lab}"
LOCATION="${3:-westus3}"
AI="${AI:-true}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

output() {
  az deployment group show --resource-group "$RG" --name northwind-estate \
    --query "properties.outputs.$1.value" --output tsv
}

# Your ID and name, read from the Azure sign-in you already have.
claim() {
  az account get-access-token --query accessToken --output tsv | "$PYTHON" -c '
import base64, json, sys
body = sys.stdin.read().split(".")[1]
print(json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))[sys.argv[1]])' "$1"
}

PYTHON="$(command -v python3.14 || command -v python3.13 || command -v python3.12 || command -v python3.11)" ||
  { echo "Python 3.11 or later is needed." >&2; exit 1; }

echo "Subscription: $(az account show --query name --output tsv)"
echo "1/3 Azure resources"
[[ "$(az group exists --name "$RG")" == "true" ]] || az group create --name "$RG" --location "$LOCATION" --output none
az deployment group create --resource-group "$RG" --name northwind-estate --output none \
  --template-file "$ROOT/bicep-deployments/main.bicep" \
  --parameters clientIp="$IP" location="$LOCATION" \
    appServiceSku="${APP_SERVICE_SKU:-B1}" regionalNameSuffix="${REGIONAL_NAME_SUFFIX:-}" \
    adminObjectId="$(claim oid)" adminName="$(claim upn)" \
    deployAi="$AI" aiLocation="${AI_LOCATION:-swedencentral}" \
    aiPublicNetworkAccess="${AI_PUBLIC_ACCESS:-Enabled}" modelCapacity="${MODEL_CAPACITY:-50}" || {
  [[ "$AI" != "true" ]] ||
    echo "If Foundry, a model or search failed, add AI=false to deploy only what stages 1 and 2 need." >&2
  exit 1
}

echo "2/3 Data"
VENV="$ROOT/seed-data/.venv"
[[ -x "$VENV/bin/python" ]] || "$PYTHON" -m venv "$VENV"
"$VENV/bin/pip" install --quiet --requirement "$ROOT/seed-data/requirements.txt"
SQL_SERVER="$(output sqlServer)" SQL_DATABASE="$(output sqlDatabase)" FILES_ENDPOINT="$(output filesEndpoint)" \
TICKET_API_IDENTITY_NAME="$(output apiIdentityName)" TICKET_API_CLIENT_ID="$(output apiIdentityClientId)" \
  "$VENV/bin/python" -u "$ROOT/seed-data/load.py"

echo "3/3 Ticket API"
ZIP="$(mktemp -d)/api.zip"
(cd "$ROOT/mock-ticketing-src" && zip -qr "$ZIP" app requirements.txt -x '*__pycache__*')
APP="$(output apiName)"
# Azure can report a new app as missing for a short while.
for _ in {1..12}; do az webapp show --resource-group "$RG" --name "$APP" --output none 2>/dev/null && break; sleep 5; done
az webapp deploy --resource-group "$RG" --name "$APP" --src-path "$ZIP" --type zip --output none

echo "Done. Ticket API: $(output apiUrl)/docs"
