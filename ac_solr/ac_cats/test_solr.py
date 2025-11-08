#!/usr/bin/env python3
"""
Test script to verify Solr connectivity and show sample query processing.
"""

import requests
import json

# Test configuration
SOLR_BASE_URL = "http://localhost:8983/solr/products3/select"
TEST_QUERY = "gloves"

def test_solr_connection():
    """Test Solr connection with a sample query."""
    
    print("Testing Solr connection...")
    print(f"URL: {SOLR_BASE_URL}")
    print(f"Test query: '{TEST_QUERY}'")
    print("-" * 60)
    
    params = {
        'q': f'body_text_en_text:{TEST_QUERY}',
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
        
        print("✅ Successfully connected to Solr!")
        print()
        
        # Show response structure
        print("Response structure:")
        print(f"  numFound: {data.get('response', {}).get('numFound', 'N/A')}")
        
        if 'facet_counts' in data and 'facet_fields' in data['facet_counts']:
            facets = data['facet_counts']['facet_fields'].get('category_facet_en_string_mv', [])
            print(f"  Facets returned: {len(facets)}")
            print()
            
            print("Category facets:")
            for i, facet_item in enumerate(facets, 1):
                for facet_value, count in facet_item.items():
                    print(f"  {i}. {facet_value}")
                    print(f"     Count: {count}")
                    
                    # Show parsed values
                    cleaned = facet_value.strip('"').replace('\\"', '')
                    parts = cleaned.split('::', 1)
                    if len(parts) == 2:
                        print(f"     Parsed ID: {parts[0]}")
                        print(f"     Parsed Name: {parts[1]}")
            
            print()
            print("Sample output row would be:")
            if len(facets) >= 1:
                # Parse first facet
                for facet_value, count1 in list(facets[0].items())[0:1]:
                    cleaned = facet_value.strip('"').replace('\\"', '')
                    parts = cleaned.split('::', 1)
                    cat1_id = parts[0] if len(parts) == 2 else cleaned
                    cat1_name = parts[1] if len(parts) == 2 else cleaned
                    
                    print(f"  id: {TEST_QUERY}")
                    print(f"  query: {TEST_QUERY}")
                    print(f"  cat1_s: {cat1_id}:{cat1_name}:{count1}")
                    print(f"  cat1_url_s: {TEST_QUERY}?query={TEST_QUERY}:relevance:category:{cat1_id}")
                    
                    if len(facets) >= 2:
                        for facet_value2, count2 in list(facets[1].items())[0:1]:
                            cleaned2 = facet_value2.strip('"').replace('\\"', '')
                            parts2 = cleaned2.split('::', 1)
                            cat2_id = parts2[0] if len(parts2) == 2 else cleaned2
                            cat2_name = parts2[1] if len(parts2) == 2 else cleaned2
                            
                            percentage = (count2 / count1) * 100
                            if percentage >= 90:
                                print(f"  cat2_s: {cat2_id}:{cat2_name}:{count2}")
                                print(f"  cat2_url_s: {TEST_QUERY}?query={TEST_QUERY}:relevance:category:{cat2_id}")
                                print(f"  (Cat2 is {percentage:.1f}% of Cat1 - INCLUDED)")
                            else:
                                print(f"  cat2_s: (empty)")
                                print(f"  cat2_url_s: (empty)")
                                print(f"  (Cat2 is {percentage:.1f}% of Cat1 - EXCLUDED)")
        else:
            print("  No facets found in response")
        
        return True
        
    except requests.RequestException as e:
        print(f"❌ Error connecting to Solr: {e}")
        print()
        print("Please check:")
        print("  1. Solr is running on port 8983")
        print("  2. The 'products3' collection exists")
        print("  3. The 'body_text_en_text' field exists")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Solr Category Facet Test")
    print("=" * 60)
    print()
    
    if test_solr_connection():
        print()
        print("✅ Test completed successfully!")
        print("You can now run the main script: python3 process_categories.py")
    else:
        print()
        print("❌ Test failed. Please fix the issues above before running the main script.")
