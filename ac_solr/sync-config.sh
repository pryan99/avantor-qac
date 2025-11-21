#!/bin/bash

# Solr Config Sync Script
# Syncs local config changes to the running Solr container and reloads the core

set -e

CORE_NAME="${1:-queries}"
SOLR_PORT="${2:-8984}"

echo "🔄 Syncing configset changes to Solr container..."

# Check if container is running
if ! docker ps | grep -q solr-autocomplete; then
    echo "❌ Error: Solr container is not running. Start it with ./run-solr.sh"
    exit 1
fi

# Copy configset from mounted location to Solr data directory
docker exec solr-autocomplete bash -c "cp -r /opt/solr/server/solr/configsets/queries/* /var/solr/data/configsets/queries/"

if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to copy configset"
    exit 1
fi

echo "✅ Configset copied"

# Reload the core
echo "🔄 Reloading core '$CORE_NAME'..."
RESPONSE=$(curl -s "http://localhost:$SOLR_PORT/solr/admin/cores?action=RELOAD&core=$CORE_NAME")

if echo "$RESPONSE" | grep -q '"status":0'; then
    echo "✅ Core '$CORE_NAME' reloaded successfully!"
else
    echo "❌ Error: Failed to reload core"
    echo "$RESPONSE"
    exit 1
fi

echo ""
echo "🎉 Config synced and core reloaded!"
echo "Your changes are now active in Solr."

