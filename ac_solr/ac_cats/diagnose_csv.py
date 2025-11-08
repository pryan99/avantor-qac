#!/usr/bin/env python3
"""
Diagnostic script to check the queries.csv file format and encoding.
"""

import csv
import sys
import os

INPUT_FILE = "../queries.csv"

def diagnose_csv():
    """Diagnose CSV file issues."""
    
    print("CSV File Diagnostic")
    print("=" * 60)
    
    # Check if file exists
    if not os.path.exists(INPUT_FILE):
        print(f"❌ File not found: {INPUT_FILE}")
        return
    
    # Get file size
    file_size = os.path.getsize(INPUT_FILE)
    print(f"✅ File exists: {INPUT_FILE}")
    print(f"   Size: {file_size:,} bytes")
    print()
    
    # Check raw bytes at beginning of file
    print("First 100 bytes (raw):")
    with open(INPUT_FILE, 'rb') as f:
        raw_bytes = f.read(100)
        print(f"   {raw_bytes}")
        
        # Check for BOM
        f.seek(0)
        bom_bytes = f.read(3)
        if bom_bytes == b'\xef\xbb\xbf':
            print("   ⚠️  UTF-8 BOM detected!")
        else:
            print("   ✅ No UTF-8 BOM detected")
    print()
    
    # Try different encodings
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'iso-8859-1']
    
    for encoding in encodings:
        print(f"Testing encoding: {encoding}")
        try:
            with open(INPUT_FILE, 'r', encoding=encoding) as f:
                # Read first line
                first_line = f.readline().strip()
                print(f"   First line: '{first_line}'")
                print(f"   First line repr: {repr(first_line)}")
                
                # Reset and use csv reader
                f.seek(0)
                reader = csv.DictReader(f)
                print(f"   CSV columns: {reader.fieldnames}")
                
                # Read first data row
                first_row = next(reader)
                print(f"   First row keys: {list(first_row.keys())}")
                print(f"   First row data: {first_row}")
                
                # Check if 'query' column exists
                if 'query' in first_row:
                    print(f"   ✅ 'query' column found! Value: '{first_row['query']}'")
                else:
                    print(f"   ❌ 'query' column NOT found")
                
                print(f"   ✅ Successfully read with {encoding}")
                print()
                
                # Show first 5 valid alpha queries
                f.seek(0)
                reader = csv.DictReader(f)
                print(f"   First 5 valid alpha-only queries:")
                valid_count = 0
                for row in reader:
                    if 'query' in row:
                        query = row['query'].strip()
                        if query.replace(" ", "").isalpha():
                            valid_count += 1
                            print(f"      {valid_count}. '{query}' (count: {row.get('count', 'N/A')})")
                            if valid_count >= 5:
                                break
                
                print()
                print(f"   🎯 Recommended encoding: {encoding}")
                return True
                
        except Exception as e:
            print(f"   ❌ Failed with {encoding}: {e}")
            print()
    
    return False

if __name__ == "__main__":
    if diagnose_csv():
        print()
        print("✅ Diagnostic complete! Use the recommended encoding in process_categories.py")
    else:
        print()
        print("❌ Could not read CSV file with any standard encoding")
