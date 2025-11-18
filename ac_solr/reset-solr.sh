#!/bin/bash

# Solr Reset Script
# Stops Docker container and cleans up Solr data directories for a fresh start

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$SCRIPT_DIR/solr-docker"
SOLR_DATA_DIR="$DOCKER_DIR/solr-data/data"

echo "========================================="
echo "Solr Reset Script"
echo "========================================="
echo "This will:"
echo "  1. Stop the Solr Docker container"
echo "  2. Remove Solr data directories"
echo "  3. Preserve configuration files"
echo ""
echo "Data directory: $SOLR_DATA_DIR"
echo "========================================="
echo ""

# Stop the Docker container
echo "🛑 Stopping Solr Docker container..."
cd "$DOCKER_DIR"
docker-compose down 2>/dev/null || echo "   ℹ️  Container was not running"
echo "   ✅ Container stopped"
echo ""

# Clean up Solr data directories
if [ -d "$SOLR_DATA_DIR" ]; then
    echo "🧹 Cleaning up Solr data directories..."
    
    # Remove core data directories (but keep the data directory structure)
    if [ -d "$SOLR_DATA_DIR/queries" ]; then
        echo "   Removing queries core data..."
        rm -rf "$SOLR_DATA_DIR/queries"
    fi
    
    # Remove failed test cores
    for test_core in "$SOLR_DATA_DIR"/req_handler_tests_*; do
        if [ -d "$test_core" ]; then
            core_name=$(basename "$test_core")
            echo "   Removing failed test core: $core_name"
            rm -rf "$test_core"
        fi
    done
    
    # Remove configsets data (will be rebuilt from mounted configs)
    if [ -d "$SOLR_DATA_DIR/configsets" ]; then
        echo "   Removing configsets data..."
        rm -rf "$SOLR_DATA_DIR/configsets"
    fi
    
    echo "   ✅ Data directories cleaned"
else
    echo "ℹ️  Data directory not found (will be created on startup)"
fi
echo ""

# Clean up logs (optional)
LOGS_DIR="$DOCKER_DIR/solr-data/logs"
if [ -d "$LOGS_DIR" ]; then
    echo "🗑️  Cleaning up old logs..."
    rm -f "$LOGS_DIR"/*.log*
    echo "   ✅ Logs cleaned"
    echo ""
fi

echo "========================================="
echo "✨ Solr Reset Complete!"
echo "========================================="
echo "The Solr container has been stopped and"
echo "all data directories have been removed."
echo ""
echo "To start Solr fresh, run:"
echo "  ./run-solr.sh"
echo ""
echo "Docker will rebuild the data directories"
echo "and you'll have a clean installation."
echo "========================================="

