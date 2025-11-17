#!/bin/bash

# Solr Docker Runner Script
# This script starts Solr in Docker with local configsets mapped for easy development

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$SCRIPT_DIR/solr-docker"
CORE_NAME="${1:-queries}"  # Default core name is 'queries', can be overridden
SOLR_PORT="${2:-8984}"      # Default port is 8984

echo "========================================="
echo "Starting Solr Docker Container"
echo "========================================="
echo "Core name: $CORE_NAME"
echo "Port: $SOLR_PORT"
echo "Configset: $DOCKER_DIR/configs/queries"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker and try again."
    exit 1
fi

# Navigate to docker directory
cd "$DOCKER_DIR"

# Stop any existing container
echo "🧹 Cleaning up any existing Solr containers..."
docker-compose down 2>/dev/null || true

# Start Solr container
echo "🚀 Starting Solr container..."
docker-compose up -d

# Wait for Solr to be ready
echo "⏳ Waiting for Solr to start..."
MAX_WAIT=60
COUNTER=0
until curl -s "http://localhost:$SOLR_PORT/solr/admin/cores?action=STATUS" > /dev/null 2>&1; do
    sleep 2
    COUNTER=$((COUNTER + 2))
    if [ $COUNTER -ge $MAX_WAIT ]; then
        echo "❌ Error: Solr failed to start within $MAX_WAIT seconds"
        docker-compose logs
        exit 1
    fi
    echo "   ... still waiting ($COUNTER/${MAX_WAIT}s)"
done

echo "✅ Solr is ready!"

# Copy configset to the data directory where Solr expects it
echo "📋 Copying configset to Solr data directory..."
docker exec solr-autocomplete bash -c "mkdir -p /var/solr/data/configsets/queries && cp -r /opt/solr/server/solr/configsets/queries/* /var/solr/data/configsets/queries/"

if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to copy configset"
    exit 1
fi

# Check if core already exists
CORE_EXISTS=$(curl -s "http://localhost:$SOLR_PORT/solr/admin/cores?action=STATUS&core=$CORE_NAME" | grep -o "\"name\":\"$CORE_NAME\"" || echo "")

if [ -n "$CORE_EXISTS" ]; then
    echo "ℹ️  Core '$CORE_NAME' already exists"
else
    echo "📦 Creating core '$CORE_NAME' with configset 'queries'..."
    
    # Create the core using the configset
    curl -s "http://localhost:$SOLR_PORT/solr/admin/cores?action=CREATE&name=$CORE_NAME&configSet=queries" > /dev/null
    
    if [ $? -eq 0 ]; then
        echo "✅ Core '$CORE_NAME' created successfully!"
    else
        echo "❌ Error: Failed to create core '$CORE_NAME'"
        echo "📋 Check logs with: docker logs solr-autocomplete"
        exit 1
    fi
fi

echo ""
echo "========================================="
echo "✨ Solr is running!"
echo "========================================="
echo "Admin UI:     http://localhost:$SOLR_PORT/solr/"
echo "Core UI:      http://localhost:$SOLR_PORT/solr/#/$CORE_NAME"
echo "Query URL:    http://localhost:$SOLR_PORT/solr/$CORE_NAME/select"
echo ""
echo "Configset location (local, live-editable):"
echo "  $DOCKER_DIR/configs/queries/conf/"
echo ""
echo "To stop Solr:"
echo "  cd $DOCKER_DIR && docker-compose down"
echo ""
echo "To view logs:"
echo "  docker logs -f solr-autocomplete"
echo "========================================="

