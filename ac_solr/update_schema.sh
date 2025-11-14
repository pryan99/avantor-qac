#!/bin/bash
echo "Copying schema to container..."
docker cp solr-docker/configs/queries/conf/managed-schema.xml solr-autocomplete:/var/solr/data/queries/conf/
echo "Reloading core..."
curl 'http://localhost:8984/solr/admin/cores?action=RELOAD&core=queries'
echo "✅ Schema updated!"
