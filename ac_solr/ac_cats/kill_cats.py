#!/usr/bin/env python3
"""
Script to delete category fields from specific queries in Solr.
Reads a list of queries from kill_cats.txt and removes all category fields.
"""

import json
import requests
import sys
from typing import List

# Configuration
SOLR_UPDATE_URL = "http://localhost:8984/solr/queries/update"
SOLR_SELECT_URL = "http://localhost:8984/solr/queries/select"
INPUT_FILE = "./kill_cats.txt"
BATCH_SIZE = 50  # Number of deletions to send in one request

# Fields to delete
CATEGORY_FIELDS = [
    'cat1_s',
    'cat1_url_s',
    'cat1_label_s',
    'cat2_s',
    'cat2_url_s',
    'cat2_label_s'
]

def check_document_exists(query_id: str) -> bool:
    """
    Check if a document with the given ID exists in Solr.
    """
    params = {
        'q': f'id:{json.dumps(query_id)}',
        'rows': 0,
        'wt': 'json'
    }
    
    try:
        response = requests.get(SOLR_SELECT_URL, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        return data['response']['numFound'] > 0
    except Exception:
        return False

def get_current_fields(query_id: str) -> List[str]:
    """
    Get list of category fields that currently exist for this document.
    """
    params = {
        'q': f'id:{json.dumps(query_id)}',
        'fl': ','.join(['id'] + CATEGORY_FIELDS),
        'wt': 'json'
    }
    
    try:
        response = requests.get(SOLR_SELECT_URL, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        if data['response']['numFound'] == 0:
            return []
        
        doc = data['response']['docs'][0]
        # Return list of category fields that exist in this document
        existing_fields = []
        for field in CATEGORY_FIELDS:
            if field in doc:
                existing_fields.append(field)
        return existing_fields
        
    except Exception:
        return []

def create_deletion_update(query_id: str, fields_to_delete: List[str]) -> dict:
    """
    Create an atomic update document to delete specific fields.
    Setting a field to null removes it from the document.
    """
    doc = {"id": query_id}
    
    # Set each field to null to delete it
    for field in fields_to_delete:
        doc[field] = {"set": None}
    
    return doc

def send_batch_update(documents: List[dict]) -> bool:
    """
    Send a batch of atomic updates to Solr.
    """
    if not documents:
        return True
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.post(
            SOLR_UPDATE_URL,
            params={'commit': 'true'},
            headers=headers,
            data=json.dumps(documents),
            timeout=30
        )
        response.raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"❌ Error sending batch update: {e}", file=sys.stderr)
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Response: {e.response.text[:500]}", file=sys.stderr)
        return False

def process_deletions():
    """
    Main function to process all deletions from the kill list.
    """
    # Statistics
    total_queries = 0
    successful_deletions = 0
    not_found = []
    no_cats_to_delete = []
    failed_deletions = []
    
    # Read kill list
    print("Reading kill list...")
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            queries_to_kill = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ Error: File '{INPUT_FILE}' not found", file=sys.stderr)
        print(f"Please create '{INPUT_FILE}' with one query per line")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading file: {e}", file=sys.stderr)
        sys.exit(1)
    
    if not queries_to_kill:
        print("⚠️  No queries found in kill list")
        return False
    
    print(f"Found {len(queries_to_kill)} queries to process")
    print()
    
    # Process each query
    batch = []
    
    for query_id in queries_to_kill:
        total_queries += 1
        print(f"Processing '{query_id}'...")
        
        # Check if document exists
        if not check_document_exists(query_id):
            print(f"  ⏭️  Skipped: Document not found in Solr")
            not_found.append(query_id)
            continue
        
        # Get current category fields
        existing_fields = get_current_fields(query_id)
        
        if not existing_fields:
            print(f"  ⏭️  Skipped: No category fields to delete")
            no_cats_to_delete.append(query_id)
            continue
        
        print(f"  Found fields to delete: {', '.join(existing_fields)}")
        
        # Create deletion update
        update_doc = create_deletion_update(query_id, existing_fields)
        batch.append(update_doc)
        
        # Send batch if it's full
        if len(batch) >= BATCH_SIZE:
            print(f"\nSending batch of {len(batch)} deletions...")
            if send_batch_update(batch):
                successful_deletions += len(batch)
                print(f"  ✅ Batch sent successfully")
            else:
                failed_deletions.extend([doc['id'] for doc in batch])
                print(f"  ❌ Batch failed")
            batch = []
            print()
    
    # Send remaining documents
    if batch:
        print(f"\nSending final batch of {len(batch)} deletions...")
        if send_batch_update(batch):
            successful_deletions += len(batch)
            print(f"  ✅ Final batch sent successfully")
        else:
            failed_deletions.extend([doc['id'] for doc in batch])
            print(f"  ❌ Final batch failed")
    
    # Final commit
    if successful_deletions > 0:
        print("\nCommitting all changes...")
        requests.post(f"{SOLR_UPDATE_URL}?commit=true", timeout=10)
    
    # Print summary
    print("\n" + "=" * 60)
    print("DELETION SUMMARY")
    print("=" * 60)
    print(f"Total queries processed: {total_queries}")
    print(f"✅ Successful deletions: {successful_deletions}")
    print(f"⏭️  Not found in Solr: {len(not_found)}")
    print(f"⏭️  No category fields: {len(no_cats_to_delete)}")
    print(f"❌ Failed deletions: {len(failed_deletions)}")
    
    if not_found:
        print(f"\nQueries not found: {', '.join(not_found[:10])}")
        if len(not_found) > 10:
            print(f"  ... and {len(not_found) - 10} more")
    
    if failed_deletions:
        print(f"\nFailed deletions: {', '.join(failed_deletions[:10])}")
        if len(failed_deletions) > 10:
            print(f"  ... and {len(failed_deletions) - 10} more")
    
    return successful_deletions > 0

if __name__ == "__main__":
    print("=" * 60)
    print("Category Field Deletion Script")
    print("=" * 60)
    print(f"Solr URL: {SOLR_UPDATE_URL}")
    print(f"Kill list: {INPUT_FILE}")
    print(f"Fields to delete: {', '.join(CATEGORY_FIELDS)}")
    print("=" * 60)
    print()
    
    # Test Solr connectivity
    print("Testing Solr connection...")
    try:
        response = requests.get(f"{SOLR_SELECT_URL}?q=*:*&rows=0&wt=json", timeout=5)
        response.raise_for_status()
        data = response.json()
        doc_count = data['response']['numFound']
        print(f"✅ Connected to Solr. Documents in collection: {doc_count}")
        print()
    except Exception as e:
        print(f"❌ Cannot connect to Solr on port 8984: {e}")
        sys.exit(1)
    
    # Process deletions
    if process_deletions():
        print("\n✅ Deletion process completed successfully!")
    else:
        print("\n⚠️  Deletion process completed. Check summary above.")
