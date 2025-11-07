#!/bin/bash

# Configuration
export SOLR_ROOT="/Users/philryan/dev/glassleopard/avantor2/qac-prototype-1/ac_solr"
export SOLR_DIR="$SOLR_ROOT/solr-docker"
export COLLECTION_NAME="queries"

echo "=== Solr Docker Setup Script (Idempotent) ==="
echo "Root directory: $SOLR_ROOT"

# Create directory structure
echo "Creating/verifying directory structure..."
mkdir -p "$SOLR_DIR/configs/$COLLECTION_NAME/conf"
mkdir -p "$SOLR_DIR/solr-data"

# Check for docker-compose.yml
if [ ! -f "$SOLR_DIR/docker-compose.yml" ]; then
    echo "❌ docker-compose.yml not found in $SOLR_DIR"
    echo "Please create it first with the provided template"
    exit 1
fi

# Check for Dockerfile
if [ ! -f "$SOLR_DIR/Dockerfile" ]; then
    echo "❌ Dockerfile not found in $SOLR_DIR"
    echo "Please create it first with the provided template"
    exit 1
fi

cd "$SOLR_DIR"

# Stop and remove existing container if it exists
echo "Cleaning up any existing containers..."
docker-compose down 2>/dev/null

# Clean up the data directory if you want fresh start each time
# Comment out these lines if you want to preserve data between runs
echo "Clean data directory? (y/n)"
read -r CLEAN_DATA
if [ "$CLEAN_DATA" = "y" ]; then
    echo "Cleaning data directory..."
    sudo rm -rf "$SOLR_DIR/solr-data/*" 2>/dev/null
    rm -rf "$SOLR_DIR/solr-data/*" 2>/dev/null
fi

# Start Solr fresh
echo "Starting Solr container..."
docker-compose up -d

# Wait for Solr to be ready
echo "Waiting for Solr to start..."
for i in {1..30}; do
    if docker exec solr-autocomplete curl -s "http://localhost:8983/solr/admin/cores" > /dev/null 2>&1; then
        echo "Solr is ready!"
        break
    fi
    echo -n "."
    sleep 1
done
echo ""

# Check if collection already exists
echo "Checking if collection '$COLLECTION_NAME' exists..."
COLLECTIONS=$(docker exec solr-autocomplete curl -s "http://localhost:8983/solr/admin/collections?action=LIST" | grep -o "\"$COLLECTION_NAME\"" || true)

if [ -z "$COLLECTIONS" ]; then
    echo "Creating collection '$COLLECTION_NAME'..."
    docker exec solr-autocomplete solr create_collection \
        -c $COLLECTION_NAME \
        -d _default \
        -shards 1 \
        -replicationFactor 1
    
    # Copy the default configs to our external directory for editing
    echo "Copying default configs for editing..."
    docker exec solr-autocomplete bash -c \
        "cp -r /var/solr/data/$COLLECTION_NAME/conf/* /opt/solr/server/solr/configsets/$COLLECTION_NAME/conf/" || {
            echo "Note: Config copy failed, but configs may already exist"
        }
else
    echo "Collection '$COLLECTION_NAME' already exists"
    
    # Reload the collection to pick up any config changes
    echo "Reloading collection to pick up any config changes..."
    docker exec solr-autocomplete curl -s \
        "http://localhost:8983/solr/admin/collections?action=RELOAD&name=$COLLECTION_NAME"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Solr Admin UI: http://localhost:8984/solr"
echo "Config location: $SOLR_DIR/configs/$COLLECTION_NAME/conf/"
echo ""
echo "To reload collection after config changes:"
echo "  docker exec solr-autocomplete curl 'http://localhost:8984/solr/admin/collections?action=RELOAD&name=$COLLECTION_NAME'"
echo ""
echo "Next steps:"
echo "1. Edit your schema.xml and solrconfig.xml in the configs directory"
echo "2. Run ./2_load_csv.sh to load your data"
echo "3. Run ./3_build_image.sh to create a deployable image"
