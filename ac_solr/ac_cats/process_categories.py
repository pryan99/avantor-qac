#!/usr/bin/env python3
"""
Script to augment queries with category facets from Solr products3 collection.
Processes first N valid (alpha-only) queries and adds top category facets.
"""

import csv
import json
import re
import requests
from typing import Dict, List, Optional, Tuple
import sys

# Configuration
SOLR_BASE_URL = "http://localhost:8983/solr/products3/select"
INPUT_FILE = "../queries.csv"
OUTPUT_FILE = "./query_cats.csv"
N_QUERIES_TO_PROCESS = 20
CAT2_THRESHOLD_PERCENT = 60  # Cat2 must be at least this % of Cat1 count to be included

def is_valid_query(query: str) -> bool:
    """
    Check if query contains only alphabetic characters and spaces.
    Returns True if valid (alpha only), False otherwise.
    """
    # Remove spaces and check if remaining is all alphabetic
    query_no_spaces = query.replace(" ", "")
    return query_no_spaces.isalpha() if query_no_spaces else False

def parse_facet_value(facet_str: str) -> Tuple[str, str]:
    """
    Parse facet value like '"821290::Glove Boxes and Glove Bags"'
    Or multi-category like '"555475::Syringe Filters", "553470::Filters"'
    Returns tuple of (category_id, category_name) for the FIRST category only
    """
    # Strip outer quotes and escaped quotes
    cleaned = facet_str.strip('"').replace('\\"', '')
    
    # Check if this is a multi-category value (contains comma separator)
    if '", "' in cleaned or '", ' in cleaned or ', "' in cleaned:
        # Split on comma and take only the first category
        first_category = cleaned.split(',')[0].strip().strip('"')
        cleaned = first_category
    
    # Split on :: separator
    parts = cleaned.split('::', 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return cleaned, cleaned  # Fallback if no separator

def search_solr(query: str) -> List[Dict]:
    """
    Search Solr for the query and return category facets.
    Returns list of facet dictionaries with parsed values.
    """
    # Wrap query in parentheses to handle multi-word queries properly
    params = {
        'q': f'body_text_en_text:({query})',
        'q.op': 'OR',
        'rows': 0,
        'facet': 'true',
        'facet.field': 'category_facet_en_string_mv',
        'facet.limit': 2,
        'json.nl': 'arrmap',
        'wt': 'json'
    }
    
    try:
        response = requests.get(SOLR_BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Extract facets
        facets = []
        if 'facet_counts' in data and 'facet_fields' in data['facet_counts']:
            category_facets = data['facet_counts']['facet_fields'].get('category_facet_en_string_mv', [])
            
            for facet_item in category_facets:
                # Each item is a dict with one key-value pair
                for facet_value, count in facet_item.items():
                    cat_id, cat_name = parse_facet_value(facet_value)
                    facets.append({
                        'id': cat_id,
                        'name': cat_name,
                        'count': count,
                        'raw': facet_value
                    })
        
        return facets
        
    except requests.RequestException as e:
        print(f"Error searching Solr for query '{query}': {e}", file=sys.stderr)
        return []
    except (KeyError, json.JSONDecodeError) as e:
        print(f"Error parsing Solr response for query '{query}': {e}", file=sys.stderr)
        return []

def process_queries():
    """
    Main processing function to read queries, search Solr, and write results.
    """
    valid_queries_processed = 0
    results = []
    
    # Read input file
    try:
        # Use utf-8-sig to handle BOM if present
        with open(INPUT_FILE, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            # Debug: Show what columns we found
            print(f"CSV columns found: {reader.fieldnames}")
            
            for row in reader:
                # Check if we've processed enough valid queries
                if valid_queries_processed >= N_QUERIES_TO_PROCESS:
                    break
                
                # Check if 'query' column exists
                if 'query' not in row:
                    print(f"Error: 'query' column not found. Available columns: {list(row.keys())}")
                    print(f"First row data: {row}")
                    sys.exit(1)
                
                query = row['query'].strip()
                
                # Skip invalid queries
                if not is_valid_query(query):
                    print(f"Skipping invalid query: '{query}'")
                    continue
                
                print(f"Processing query {valid_queries_processed + 1}/{N_QUERIES_TO_PROCESS}: '{query}'")
                
                # Search Solr
                facets = search_solr(query)
                
                # Prepare output row
                output_row = {
                    'id': query,
                    'query': query,
                    'cat1_s': '',
                    'cat1_url_s': '',
                    'cat1_label_s': '',
                    'cat2_s': '',
                    'cat2_url_s': '',
                    'cat2_label_s': ''
                }
                
                # Add cat1 if available
                if len(facets) >= 1:
                    cat1 = facets[0]
                    output_row['cat1_s'] = f"{cat1['id']}:{cat1['name']}:{cat1['count']}"
                    output_row['cat1_url_s'] = f"{query}?query={query}:relevance:category:{cat1['id']}"
                    output_row['cat1_label_s'] = cat1['name']  # Just the category name
                
                # Add cat2 if available
                if len(facets) >= 2:
                    cat1 = facets[0]
                    cat2 = facets[1]
                    
                    # Always include cat2_s and cat2_label_s if cat2 exists
                    output_row['cat2_s'] = f"{cat2['id']}:{cat2['name']}:{cat2['count']}"
                    output_row['cat2_label_s'] = cat2['name']  # Just the category name
                    
                    # Only include cat2_url_s if it meets threshold
                    if cat1['count'] > 0:
                        cat2_percent = (cat2['count'] / cat1['count']) * 100
                        if cat2_percent >= CAT2_THRESHOLD_PERCENT:
                            output_row['cat2_url_s'] = f"{query}?query={query}:relevance:category:{cat2['id']}"
                            print(f"  Cat2: {cat2_percent:.1f}% of Cat1 - URL included")
                        else:
                            # cat2_s is populated but cat2_url_s remains empty
                            print(f"  Cat2: {cat2_percent:.1f}% of Cat1 - URL excluded (below {CAT2_THRESHOLD_PERCENT}% threshold)")
                
                results.append(output_row)
                valid_queries_processed += 1
                
    except FileNotFoundError:
        print(f"Error: Input file '{INPUT_FILE}' not found", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading input file: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Write output file
    if results:
        try:
            with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
                fieldnames = ['id', 'query', 'cat1_s', 'cat1_url_s', 'cat1_label_s', 'cat2_s', 'cat2_url_s', 'cat2_label_s']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
            
            print(f"\n✅ Successfully processed {valid_queries_processed} queries")
            print(f"📄 Results written to: {OUTPUT_FILE}")
            
        except Exception as e:
            print(f"Error writing output file: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("No valid queries found to process", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    print("=" * 60)
    print("Query Category Augmentation Script")
    print("=" * 60)
    print(f"Configuration:")
    print(f"  Solr URL: {SOLR_BASE_URL}")
    print(f"  Input file: {INPUT_FILE}")
    print(f"  Output file: {OUTPUT_FILE}")
    print(f"  Queries to process: {N_QUERIES_TO_PROCESS}")
    print(f"  Cat2 threshold: {CAT2_THRESHOLD_PERCENT}%")
    print("=" * 60)
    print()
    
    process_queries()
