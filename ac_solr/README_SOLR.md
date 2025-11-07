# Solr Autocomplete Docker Setup

## Directory Structure
```
/Users/philryan/dev/glassleopard/avantor2/qac-prototype-1/
├── ac_solr/                        # Solr autocomplete backend
│   ├── 1_setup.sh                  # Initial setup script
│   ├── 2_load_csv.sh               # CSV loader script (handles special chars, quotes, adds id)
│   ├── 3_build_image.sh            # Image builder script
│   ├── update_schema.sh            # Schema update helper script
│   ├── queries.csv                 # Query data (~750k queries with counts)
│   ├── README_SOLR.md              # Solr documentation (this file)
│   ├── .gitignore                  # Excludes solr-data/, temp files
│   └── solr-docker/
│       ├── docker-compose.yml      # Docker composition for Solr
│       ├── Dockerfile              # Solr image definition
│       ├── configs/
│       │   └── queries/
│       │       └── conf/
│       │           ├── managed-schema.xml     # Custom schema with ac fields
│       │           ├── solrconfig.xml         # Solr configuration
│       │           ├── stopwords.txt          # Stop words for analysis
│       │           └── lang/                  # Language-specific configs
│       └── solr-data/              # Persistent data (excluded from git)
│           └── queries/            # Core data directory
│               ├── data/           # Index files
│               └── conf/           # Runtime configs
├── ac_frontend/                    # Frontend application
│   └── [frontend files]
└── README.md                       # Main project README
```

## Prerequisites
- Docker
- Python 3 (for CSV processing in load script)
- ~2GB free disk space

## Files to Create

### docker-compose.yml
Save in `solr-docker/docker-compose.yml`:
```yaml
version: '3.8'

services:
  solr:
    image: solr:9.9
    container_name: solr-autocomplete
    ports:
      - "8984:8983"
    volumes:
      - ./solr-data:/var/solr
    environment:
      - SOLR_HEAP=2g
    command: solr-foreground
```

### Dockerfile
Save in `solr-docker/Dockerfile`:
```dockerfile
FROM solr:9.9

USER root

# Create empty data directory with proper permissions
RUN mkdir -p /var/solr/data && \
    chown -R solr:solr /var/solr/data && \
    chmod 775 /var/solr/data

# Copy configs to where the core actually reads them (once stable)
COPY configs/queries/conf /var/solr/data/queries/conf

RUN chown -R solr:solr /var/solr/data/queries

USER solr
WORKDIR /opt/solr
CMD ["solr-foreground"]
```

### update_schema.sh helper
Save in project root:
```bash
#!/bin/bash
echo "Copying schema to container..."
docker cp solr-docker/configs/queries/conf/managed-schema.xml solr-autocomplete:/var/solr/data/queries/conf/
echo "Reloading core..."
curl 'http://localhost:8984/solr/admin/cores?action=RELOAD&core=queries'
echo "✅ Schema updated!"
```

## Quick Commands

### Starting and Stopping
```bash
cd /Users/philryan/dev/glassleopard/avantor2/qac-prototype-1/ac_solr/solr-docker

# Start Solr
docker-compose up -d

# Stop Solr (keeps data)
docker-compose stop

# Start again (after stop)
docker-compose start

# Stop and remove container (keeps data files)
docker-compose down

# Stop and remove EVERYTHING (including volumes)
docker-compose down -v

# View logs
docker-compose logs -f
```

### Editing Configuration
```bash
# Edit your schema
vim solr-docker/configs/queries/conf/managed-schema.xml

# Update in container and reload (using helper script)
./update_schema.sh

# Or manually:
docker cp solr-docker/configs/queries/conf/managed-schema.xml solr-autocomplete:/var/solr/data/queries/conf/
curl 'http://localhost:8984/solr/admin/cores?action=RELOAD&core=queries'
```

### Loading Data
```bash
# Load CSV - automatically handles:
# - BOM removal
# - Special characters (¬Æ, ¬∞, etc.)
# - Embedded quotes in queries (8"x8", etc.)
# - Adding id column that duplicates query
# - ~750k records
./2_load_csv.sh

# Clear all data
curl -X POST "http://localhost:8984/solr/queries/update?commit=true" \
  -H "Content-Type: text/xml" \
  -d "<delete><query>*:*</query></delete>"
```

### Testing Queries
```bash
# Check if Solr is running
curl http://localhost:8984/solr/admin/cores

# Count documents (should be ~750k)
curl "http://localhost:8984/solr/queries/select?q=*:*&rows=0"

# Search all (pretty printed)
curl "http://localhost:8984/solr/queries/select?q=*:*&wt=json&indent=true"

# Search specific field
curl "http://localhost:8984/solr/queries/select?q=query:gloves"

# Search for entries with quotes
curl "http://localhost:8984/solr/queries/select?q=query:*8%5C%22*"

# Test autocomplete
curl "http://localhost:8984/solr/queries/select?q=query_ac:nitri&fl=query,count"

# Test shingles (phrase matching)
curl "http://localhost:8984/solr/queries/select?q=query_shingle:nitrile+gloves"
```

### Building and Managing Images
```bash
# Build image with current configs (once stable)
./3_build_image.sh

# Manual build
cd solr-docker
docker build -t solr-autocomplete:1105v1 .

# List your images
docker images | grep solr-autocomplete

# Run standalone (without docker-compose)
docker run -d -p 8985:8983 --name test-solr solr-autocomplete:latest

# Save image to file
docker save -o solr-autocomplete-backup.tar solr-autocomplete:latest

# Load image from file
docker load -i solr-autocomplete-backup.tar
```

### Container Management
```bash
# See running containers
docker ps

# See all containers (including stopped)
docker ps -a

# Get into the container
docker exec -it solr-autocomplete bash

# Run Solr commands inside container
docker exec solr-autocomplete solr status

# Check container logs
docker logs solr-autocomplete
docker logs -f solr-autocomplete  # Follow logs

# Remove stopped container
docker rm solr-autocomplete
```

### Troubleshooting
```bash
# Check what's using port 8984
lsof -i :8984

# Check Solr health
curl http://localhost:8984/solr/admin/info/system

# Check core status
curl "http://localhost:8984/solr/admin/cores?action=STATUS&core=queries"

# List all cores
curl "http://localhost:8984/solr/admin/cores?action=STATUS"

# Check actual config location in container
docker exec solr-autocomplete ls -la /var/solr/data/queries/conf/

# Fix permission issues
docker exec -u root solr-autocomplete chown -R solr:solr /var/solr

# Complete fresh start
cd solr-docker
docker-compose down
sudo rm -rf solr-data/*
docker-compose up -d
cd ..
./1_setup.sh  # Re-run setup
```

## Workflow

### Initial Setup
1. Create `docker-compose.yml` and `Dockerfile` in `solr-docker/`
2. Run `./1_setup.sh` - Creates containers and directories
3. Edit `solr-docker/configs/queries/conf/managed-schema.xml`
4. Run `./update_schema.sh` to apply changes
5. Run `./2_load_csv.sh` - Loads all ~750k records
6. Test queries in browser

### Making Config Changes
1. Edit configs in `solr-docker/configs/queries/conf/`
2. Run `./update_schema.sh`
3. Verify in Admin UI under Files tab
4. Reload data if field mappings changed

### Creating Stable Image (once stable)
1. Finalize and test your configs
2. Ensure configs are in place: `./update_schema.sh`
3. Run `./3_build_image.sh` - Bakes configs into image
4. Image is tagged with date: `solr-autocomplete:MMDDv1`

## Schema Configuration

### Fields
```xml
<!-- Core fields -->
<field name="id" type="string" indexed="true" stored="true" required="true"/>
<field name="query" type="text_general" indexed="true" stored="true"/>
<field name="count" type="plong" docValues="true" indexed="true" stored="true"/>

<!-- Dynamic fields for search strategies -->
<dynamicField name="*_s" type="string" indexed="true" stored="true"/>
<dynamicField name="*_shingle" type="shingle" indexed="true" stored="true"/>
<dynamicField name="*_ac" type="ac" indexed="true" stored="true"/>

<!-- Copy fields for different search types -->
<copyField source="query" dest="query_s"/>      <!-- Exact match -->
<copyField source="query" dest="query_ac"/>      <!-- Autocomplete -->
<copyField source="query" dest="query_shingle"/> <!-- Phrase matching -->
```

### Custom Field Types
The schema includes custom analyzers for:
- **ac** (autocomplete): EdgeNGram for search-as-you-type
- **shingle**: Multi-word phrase matching
- **text_general**: Standard text analysis

## CSV Data Format
Original CSV (`queries.csv`):
```csv
query,count
acetone,2191
nitrile gloves,1882
"foo bar 8""x8"" bat",1500
"VWR¬Æ AVS TITRINORM Buffer Solutions, 20 ¬∞C",34
```

The load script:
1. Removes BOM character if present
2. Adds an `id` column duplicating `query`
3. Preserves all quotes and special characters
4. Handles ~750k records

## URLs
- Solr Admin UI: http://localhost:8984/solr
- Query Interface: http://localhost:8984/solr/#/queries/query
- Core Overview: http://localhost:8984/solr/#/queries
- Schema Browser: http://localhost:8984/solr/#/queries/schema
- Files (view configs): http://localhost:8984/solr/#/queries/files?file=managed-schema.xml

## Port Mapping
- **8984**: Port on your Mac (browser, curl from Mac terminal)
- **8983**: Port inside container (docker exec commands use this)

## Config Location Note
In standalone mode, Solr reads configs from `/var/solr/data/queries/conf/` inside the container. The `update_schema.sh` script handles copying your local edits to the correct location.

## Important Notes
- Container name: `solr-autocomplete`
- Core/Collection name: `queries`
- Solr version: 9.9
- Running in standalone mode (not SolrCloud)
- The `id` field duplicates the `query` value (for deduplication)
- Duplicate queries will overwrite previous entries (intended behavior)
- Data includes special characters and embedded quotes that are preserved

## Quick Status Check
```bash
# Is it running?
docker ps | grep solr-autocomplete

# How many documents? (should be ~750k)
curl -s "http://localhost:8984/solr/queries/select?q=*:*&rows=0" | grep numFound

# Recent errors?
docker logs --tail 50 solr-autocomplete | grep ERROR

# Verify schema is updated (check for your custom fields)
curl "http://localhost:8984/solr/queries/schema/fields" | grep query_ac

# Sample query with special characters
curl "http://localhost:8984/solr/queries/select?q=query:VWR*&rows=5"
```

## Performance Tuning
With ~750k documents, consider:
- Increasing heap if needed: Edit `SOLR_HEAP` in docker-compose.yml
- Monitor memory usage: `docker stats solr-autocomplete`
- Optimize after large loads: `curl "http://localhost:8984/solr/queries/update?optimize=true"`
