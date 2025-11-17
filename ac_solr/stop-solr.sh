#!/bin/bash

# Solr Docker Stop Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$SCRIPT_DIR/solr-docker"

echo "========================================="
echo "Stopping Solr Docker Container"
echo "========================================="

cd "$DOCKER_DIR"

docker-compose down

echo "✅ Solr stopped successfully!"
echo "========================================="

