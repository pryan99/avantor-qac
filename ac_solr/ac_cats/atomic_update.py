#!/usr/bin/env python3
"""
Script to perform atomic updates on Solr queries collection,
adding category fields from query_cats.csv without modifying existing fields.
"""

import csv
import json
import requests
import sys
from typing import Dict, List

# Configuration
SOLR_UPDATE_URL = "http://localhost:8984/solr/queries/update"
SOLR_SELECT_URL = "http://localhost:8984/solr/queries/select"
INPUT_FILE = "./query_cats.csv"
BATCH_SIZE = 100  # Number of updates to send in one request
COMMIT_FREQUENCY = 100  # Commit after this many documents

def check_document_exists(query_id: str) -> bool:
    """
    Check if a document with the given ID exists in Solr.
    """
    params = {
        'q': f'id:{json.dumps(query_id)}',  # Properly escape the query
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

def create_atomic_update(row: Dict) -> Dict:
    """
    Create an atomic update document for a single row.
    Only includes non-empty field values.
    """
    doc = {
        "id": row['id']  # ID for matching the document
    }
    
    # Add category fields using atomic "set" operation
    # Only add fields that have values
    if row.get('cat1_s'):
        doc['cat1_s'] = {"set": row['cat1_s']}
    
    if row.get('cat1_url_s'):
        doc['cat1_url_s'] = {"set": row['cat1_url_s']}
    
    if row.get('cat1_label_s'):
        doc['cat1_label_s'] = {"set": row['cat1_label_s']}
    
    if row.get('cat2_s'):
        doc['cat2_s'] = {"set": row['cat2_s']}
    
    if row.get('cat2_url_s'):
        doc['cat2_url_s'] = {"set": row['cat2_url_s']}
    
    if row.get('cat2_label_s'):
        doc['cat2_label_s'] = {"set": row['cat2_label_s']}
    
    return doc

def send_batch_update(documents: List[Dict], commit: bool = False) -> bool:
    """
    Send a batch of atomic updates to Solr.
    Returns True if successful, False otherwise.
    """
    if not documents:
        return True
    
    # Prepare the request
    params = {'commit': 'true'} if commit else {}
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.post(
            SOLR_UPDATE_URL,
            params=params,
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

def process_updates():
    """
    Main function to process all updates from the CSV file.
    """
    # Statistics
    total_rows = 0
    successful_updates = 0
    skipped_not_found = []
    skipped_no_cats = []
    failed_updates = []
    
    # Batch processing
    batch = []
    
    print("Reading input file...")
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                total_rows += 1
                query_id = row['id']
                
                # Check if we have any category data to add
                has_cat_data = any([
                    row.get('cat1_s'),
                    row.get('cat1_url_s'),
                    row.get('cat1_label_s'),
                    row.get('cat2_s'),
                    row.get('cat2_url_s'),
                    row.get('cat2_label_s')
                ])
                
                if not has_cat_data:
                    print(f"  Skipping '{query_id}': No category data")
                    skipped_no_cats.append(query_id)
                    continue
                
                # Check if document exists in Solr
                if not check_document_exists(query_id):
                    print(f"  Skipping '{query_id}': Document not found in Solr")
                    skipped_not_found.append(query_id)
                    continue
                
                # Create atomic update document
                update_doc = create_atomic_update(row)
                batch.append(update_doc)
                
                print(f"  Queued update for '{query_id}'")
                
                # Send batch if it's full
                if len(batch) >= BATCH_SIZE:
                    print(f"Sending batch of {len(batch)} updates...")
                    commit = (successful_updates + len(batch)) % COMMIT_FREQUENCY == 0
                    if send_batch_update(batch, commit=commit):
                        successful_updates += len(batch)
                        print(f"  ✅ Batch sent successfully (total: {successful_updates})")
                    else:
                        failed_updates.extend([doc['id'] for doc in batch])
                        print(f"  ❌ Batch failed")
                    batch = []
            
            # Send remaining documents
            if batch:
                print(f"Sending final batch of {len(batch)} updates...")
                if send_batch_update(batch, commit=True):
                    successful_updates += len(batch)
                    print(f"  ✅ Final batch sent successfully")
                else:
                    failed_updates.extend([doc['id'] for doc in batch])
                    print(f"  ❌ Final batch failed")
            
            # Final commit to ensure all updates are persisted
            if successful_updates > 0:
                print("Committing all changes...")
                requests.post(f"{SOLR_UPDATE_URL}?commit=true", timeout=10)
    
    except FileNotFoundError:
        print(f"❌ Error: Input file '{INPUT_FILE}' not found", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading input file: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total rows processed: {total_rows}")
    print(f"✅ Successful updates: {successful_updates}")
    print(f"⏭️  Skipped (not in Solr): {len(skipped_not_found)}")
    print(f"⏭️  Skipped (no cat data): {len(skipped_no_cats)}")
    print(f"❌ Failed updates: {len(failed_updates)}")
    
    if skipped_not_found:
        print(f"\nQueries not found in Solr: {', '.join(skipped_not_found[:10])}")
        if len(skipped_not_found) > 10:
            print(f"  ... and {len(skipped_not_found) - 10} more")
    
    if failed_updates:
        print(f"\nFailed updates: {', '.join(failed_updates[:10])}")
        if len(failed_updates) > 10:
            print(f"  ... and {len(failed_updates) - 10} more")
    
    return successful_updates > 0

if __name__ == "__main__":
    print("=" * 60)
    print("Solr Atomic Update Script")
    print("=" * 60)
    print(f"Solr Update URL: {SOLR_UPDATE_URL}")
    print(f"Input file: {INPUT_FILE}")
    print(f"Batch size: {BATCH_SIZE}")
    print("=" * 60)
    print()
    
    # First, test Solr connectivity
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
        print("Please ensure Solr is running and the queries collection exists.")
        sys.exit(1)
    
    # Process updates
    if process_updates():
        print("\n✅ Update process completed successfully!")
    else:
        print("\n⚠️  Update process completed with issues. Check the summary above.")
