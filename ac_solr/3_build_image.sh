#!/bin/bash

# Configuration
export SOLR_ROOT="/Users/philryan/dev/glassleopard/avantor2/qac-prototype-1/ac_solr"
export SOLR_DIR="$SOLR_ROOT/solr-docker"

# Generate image tag with date
DATE=$(date +%m%d)
VERSION="v1"
IMAGE_NAME="solr-autocomplete:${DATE}${VERSION}"

echo "=== Build Solr Image Script ==="
echo "Building image: $IMAGE_NAME"

cd "$SOLR_DIR"

# Ensure configs are present
if [ ! -d "configs/queries/conf" ]; then
    echo "❌ Config directory not found. Run 1_setup.sh first."
    exit 1
fi

# Build the image with current configs
echo "Building Docker image..."
echo "This will copy $SOLR_DIR/configs/queries into the image"
docker build -t "$IMAGE_NAME" .

# Tag as latest
docker tag "$IMAGE_NAME" "solr-autocomplete:latest"

echo ""
echo "✅ Image built successfully!"
echo ""
echo "Your new image: $IMAGE_NAME"
echo "Also tagged as: solr-autocomplete:latest"
echo ""
echo "To test the image standalone:"
echo "  docker run -d -p 8985:8983 --name test-solr $IMAGE_NAME"
echo ""
echo "To export image:"
echo "  docker save -o solr-autocomplete-${DATE}${VERSION}.tar $IMAGE_NAME"
