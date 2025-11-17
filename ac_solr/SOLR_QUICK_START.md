# Solr Quick Start Guide

This directory contains scripts to easily run Solr in Docker with local configset mapping.

## Quick Start

### Start Solr (with automatic core creation)
```bash
./run-solr.sh
```

This will:
- Start Solr on port `8984`
- Create a core named `queries`
- Map `./solr-docker/configs/queries` as the configset (live-editable)

### Custom Core Name
```bash
./run-solr.sh my-core-name
```

### Stop Solr
```bash
./stop-solr.sh
```

### Sync Config Changes (after editing schema/config)
```bash
./sync-config.sh
```

## Features

✅ **Local Configset Mapping**: Edit schema and config files in `./solr-docker/configs/queries/conf/` and reload the core to see changes  
✅ **Persistent Data**: Solr data persists in `./solr-docker/solr-data/`  
✅ **Auto Core Creation**: Core is created automatically if it doesn't exist  
✅ **Health Check**: Script waits for Solr to be ready before creating core  

## Access Points

- **Admin UI**: http://localhost:8984/solr/
- **Core UI**: http://localhost:8984/solr/#/queries
- **Query Endpoint**: http://localhost:8984/solr/queries/select

## Directory Structure

```
ac_solr/
├── run-solr.sh              # Start script
├── stop-solr.sh             # Stop script
├── sync-config.sh           # Sync config changes
└── solr-docker/
    ├── docker-compose.yml   # Docker composition
    ├── Dockerfile           # Custom Solr image (optional)
    ├── configs/
    │   └── queries/         # Configset (mapped to container)
    │       └── conf/
    │           ├── managed-schema.xml
    │           ├── solrconfig.xml
    │           ├── synonyms.txt
    │           └── ...
    └── solr-data/           # Persistent data (created on first run)
```

## Editing Configuration

The configset files are mounted from your local directory, making them easy to edit:

1. **Edit locally**: Modify files in `./solr-docker/configs/queries/conf/`
   - `managed-schema.xml` - Field definitions and types
   - `solrconfig.xml` - Solr behavior and handlers
   - `synonyms.txt` - Synonym mappings
   - `stopwords.txt` - Stop words

2. **Sync and reload**: Run the sync script
   ```bash
   ./sync-config.sh
   ```
   
   This automatically:
   - Copies your changes to the Solr container
   - Reloads the core
   - Makes changes active immediately!

### Manual Sync (if needed)
```bash
# Copy config
docker exec solr-autocomplete bash -c "cp -r /opt/solr/server/solr/configsets/queries/* /var/solr/data/configsets/queries/"

# Reload core
curl "http://localhost:8984/solr/admin/cores?action=RELOAD&core=queries"
```

## Common Operations

### Query the core
```bash
curl "http://localhost:8984/solr/queries/select?q=*:*"
```

### Add a document
```bash
curl -X POST "http://localhost:8984/solr/queries/update?commit=true" \
  -H "Content-Type: application/json" \
  -d '[{"id":"1","title":"Test Document"}]'
```

### View logs
```bash
docker logs -f solr-autocomplete
```

### Delete all data (reset core)
```bash
curl "http://localhost:8984/solr/queries/update?commit=true" \
  -H "Content-Type: application/json" \
  -d '{"delete":{"query":"*:*"}}'
```

## Troubleshooting

**Port already in use?**
```bash
# Stop existing Solr
./stop-solr.sh
# Or change the port in docker-compose.yml
```

**Core not showing up?**
```bash
# Check Solr status
curl "http://localhost:8984/solr/admin/cores?action=STATUS"

# View container logs
docker logs solr-autocomplete
```

**Need to rebuild?**
```bash
cd solr-docker
docker-compose down
docker-compose build
cd ..
./run-solr.sh
```

