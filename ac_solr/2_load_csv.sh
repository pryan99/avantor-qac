#!/bin/bash

# Configuration
export SOLR_ROOT="/Users/philryan/dev/glassleopard/avantor2/qac-prototype-1/ac_solr"
export CSV_FILE="$SOLR_ROOT/queries.csv"
export COLLECTION_NAME="queries"
export EXPECTED_ROWS=670000

echo "=== CSV Loading Script ==="

# Check if CSV exists
if [ ! -f "$CSV_FILE" ]; then
    echo "❌ CSV file not found: $CSV_FILE"
    exit 1
fi

# Check if Solr is running
if ! docker ps | grep -q solr-autocomplete; then
    echo "❌ Solr container is not running. Run 1_setup.sh first."
    exit 1
fi

# Clear existing data (optional)
echo "Clear existing data first? (y/n)"
read -r CLEAR_DATA
if [ "$CLEAR_DATA" = "y" ]; then
    curl -X POST \
        "http://localhost:8984/solr/$COLLECTION_NAME/update?commit=true" \
        -H "Content-Type: text/xml" \
        -d "<delete><query>*:*</query></delete>"
    echo "Existing data cleared"
fi

# Prepare CSV with proper quote handling
echo "Preparing CSV file..."
TEMP_WITH_ID="$SOLR_ROOT/queries_with_id.csv"

# Use Python for robust CSV handling that preserves quotes
python3 << 'PYTHON_SCRIPT' > "$TEMP_WITH_ID"
import csv
import sys
import os

input_file = os.environ['CSV_FILE']

# Read CSV with proper quote handling
with open(input_file, 'r', encoding='utf-8-sig') as infile:  # utf-8-sig removes BOM
    reader = csv.reader(infile)
    header = next(reader)
    
    # Write new CSV with id column
    writer = csv.writer(sys.stdout, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(['id'] + header)
    
    for row in reader:
        if len(row) >= 2:  # Ensure we have at least query and count
            # Use the query value AS-IS for the id (preserving all characters)
            # The CSV writer will handle proper quoting
            id_value = row[0]  # First column is query
            writer.writerow([id_value] + row)
PYTHON_SCRIPT

# Check the result
LINE_COUNT=$(wc -l < "$TEMP_WITH_ID")
echo "Prepared CSV has $LINE_COUNT lines"

# Show a problematic line if it exists
echo "Checking around line 6617 (where error occurred):"
sed -n '6615,6620p' "$TEMP_WITH_ID"

# Copy to container
echo "Copying CSV file to container..."
docker cp "$TEMP_WITH_ID" solr-autocomplete:/tmp/queries_ready.csv

# Load using curl with proper CSV parameters
echo "Loading CSV into Solr..."
docker exec solr-autocomplete curl -X POST \
    "http://localhost:8983/solr/$COLLECTION_NAME/update?commit=true" \
    -H "Content-Type: application/csv; charset=utf-8" \
    -H "Content-Disposition: form-data; name=file" \
    --data-binary @/tmp/queries_ready.csv

echo ""
echo "Checking results..."

# Get actual count
COUNT=$(curl -s "http://localhost:8984/solr/$COLLECTION_NAME/select?q=*:*&rows=0" | grep -o '"numFound":[0-9]*' | cut -d: -f2)
echo "Total docs loaded: $COUNT"

# Clean up
rm -f "$TEMP_WITH_ID"

# Check for sample with quotes
echo ""
echo "Checking for entries with quotes:"
curl -s "http://localhost:8984/solr/$COLLECTION_NAME/select?q=query:*8%5C%22*&rows=2&wt=json&indent=true" | jq '.response.docs'

# Calculate threshold (90% of expected)
THRESHOLD=$((EXPECTED_ROWS * 90 / 100))

# If count is significantly lower than expected
if [ "$COUNT" -lt "$THRESHOLD" ]; then
    echo ""
    echo "⚠️ Warning: Only loaded $COUNT docs out of ~$EXPECTED_ROWS expected"
    echo "This might be due to special characters in the CSV."
    echo ""
    echo "Try alternative: Load without id column first, then update:"
    echo "1. docker cp $CSV_FILE solr-autocomplete:/tmp/queries_orig.csv"
    echo "2. docker exec solr-autocomplete curl -X POST 'http://localhost:8983/solr/$COLLECTION_NAME/update?commit=true' -H 'Content-Type: application/csv' --data-binary @/tmp/queries_orig.csv"
fi
