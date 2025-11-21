#!/bin/bash

# Cleanup Failed Test Cores Script
# Deletes failed Solr test cores created during pytest runs

set -e

SOLR_PORT="${1:-8984}"
SOLR_URL="http://localhost:$SOLR_PORT"

# List of failed test cores to clean up
TEST_CORES=(
    "req_handler_tests_897"
    "req_handler_tests_455"
    "req_handler_tests_467"
)

echo "========================================="
echo "Solr Test Cores Cleanup"
echo "========================================="
echo "Solr URL: $SOLR_URL"
echo "Cores to delete: ${TEST_CORES[@]}"
echo ""

# Check if Solr is running
echo "🔍 Checking if Solr is running..."
if ! curl -s "$SOLR_URL/solr/admin/cores?action=STATUS" > /dev/null 2>&1; then
    echo "❌ Error: Cannot connect to Solr on port $SOLR_PORT"
    echo "   Make sure Solr is running with: ./run-solr.sh"
    exit 1
fi
echo "✅ Solr is running"
echo ""

# Function to check if a core exists
core_exists() {
    local core_name=$1
    local response=$(curl -s "$SOLR_URL/solr/admin/cores?action=STATUS&core=$core_name")
    if echo "$response" | grep -q "\"name\":\"$core_name\""; then
        return 0  # Core exists
    else
        return 1  # Core doesn't exist
    fi
}

# Function to delete a core
delete_core() {
    local core_name=$1
    echo "🗑️  Deleting core: $core_name"
    
    # Delete the core and its data directory
    local response=$(curl -s "$SOLR_URL/solr/admin/cores?action=UNLOAD&core=$core_name&deleteIndex=true&deleteDataDir=true&deleteInstanceDir=true")
    
    if echo "$response" | grep -q '"status":0'; then
        echo "   ✅ Successfully deleted $core_name"
        return 0
    else
        echo "   ⚠️  Failed to delete $core_name"
        echo "   Response: $response" | head -n 3
        return 1
    fi
}

# Statistics
total_cores=${#TEST_CORES[@]}
deleted_count=0
not_found_count=0
failed_count=0

# Process each test core
for core in "${TEST_CORES[@]}"; do
    if core_exists "$core"; then
        if delete_core "$core"; then
            ((deleted_count++))
        else
            ((failed_count++))
        fi
    else
        echo "ℹ️  Core '$core' not found (already deleted or never created)"
        ((not_found_count++))
    fi
    echo ""
done

# Clean up data directories in Docker container if Solr is running in Docker
echo "🧹 Cleaning up data directories in Docker container..."
if docker ps | grep -q "solr-autocomplete"; then
    for core in "${TEST_CORES[@]}"; do
        docker exec solr-autocomplete bash -c "rm -rf /var/solr/data/$core" 2>/dev/null || true
    done
    echo "   ✅ Docker cleanup complete"
else
    echo "   ℹ️  Docker container not running, skipping directory cleanup"
fi
echo ""

# Print summary
echo "========================================="
echo "CLEANUP SUMMARY"
echo "========================================="
echo "Total cores processed: $total_cores"
echo "✅ Successfully deleted: $deleted_count"
echo "ℹ️  Not found: $not_found_count"
echo "❌ Failed to delete: $failed_count"
echo "========================================="

if [ $deleted_count -gt 0 ] || [ $not_found_count -eq $total_cores ]; then
    echo ""
    echo "✨ Cleanup completed successfully!"
    echo "   You can now refresh the Solr Admin UI"
    exit 0
else
    echo ""
    echo "⚠️  Some cores could not be deleted"
    echo "   Check the error messages above"
    echo "   You may need to restart Solr: ./stop-solr.sh && ./run-solr.sh"
    exit 1
fi

