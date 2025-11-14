#!/bin/bash

# 0_normalize_queries.sh
# Normalizes queries: trim, lowercase, collapse spaces, sum counts, sort by count desc
# Outputs consolidated queries report for verification

INPUT_FILE="unnormalized_queries.csv"
OUTPUT_FILE="queries.csv"
CONSOLIDATED_FILE="consolidated_queries.csv"

echo "=== Query Normalization Script ==="
echo "Input: $INPUT_FILE"
echo "Output: $OUTPUT_FILE"
echo "Consolidation Report: $CONSOLIDATED_FILE"

# Check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo "❌ Input file not found: $INPUT_FILE"
    exit 1
fi

# Use Python for robust CSV handling
python3 << 'PYTHON_SCRIPT'
import csv
import re
from collections import defaultdict

INPUT_FILE = "unnormalized_queries.csv"
OUTPUT_FILE = "queries.csv"
CONSOLIDATED_FILE = "consolidated_queries.csv"

# Data structures
query_counts = defaultdict(int)
query_originals = defaultdict(list)  # normalized_query -> [(line_num, original_query, count)]
skipped_queries = []  # (line_num, original_query, reason)
revised_queries = set()  # Track queries that were normalized (changed)

# Read input CSV
line_number = 1  # Header is line 1
with open(INPUT_FILE, 'r', encoding='utf-8-sig') as infile:
    reader = csv.DictReader(infile)
    line_number += 1  # First data row is line 2
    
    for row in reader:
        # Get query and count
        original_query = row.get('query', '')
        count_str = row.get('count', '0').strip()
        
        # Parse count (handle potential errors)
        try:
            count = int(count_str)
        except ValueError:
            skipped_queries.append((line_number, original_query, f"Invalid count '{count_str}'"))
            line_number += 1
            continue
        
        # Normalize query:
        # 1. Strip leading/trailing whitespace
        # 2. Lowercase
        # 3. Collapse multiple spaces to single space
        trimmed_query = original_query.strip()
        normalized_query = trimmed_query.lower()
        normalized_query = re.sub(r'\s+', ' ', normalized_query)
        
        # Skip if normalized query is empty
        if not normalized_query:
            skipped_queries.append((line_number, original_query, "Empty after normalization"))
            line_number += 1
            continue
        
        # Track if this query was revised (normalized differently from original)
        if normalized_query != original_query:
            revised_queries.add(normalized_query)
        
        # Store original for consolidation tracking
        query_originals[normalized_query].append((line_number, original_query, count))
        
        # Aggregate counts
        query_counts[normalized_query] += count
        
        line_number += 1

# Sort by count descending, track final line numbers
sorted_queries = sorted(query_counts.items(), key=lambda x: x[1], reverse=True)
final_line_numbers = {}  # normalized_query -> final line number in output
for idx, (query, count) in enumerate(sorted_queries, start=2):  # Start at 2 (after header)
    final_line_numbers[query] = idx

# Write consolidated queries report (only multi-way consolidations)
consolidated_count = 0
with open(CONSOLIDATED_FILE, 'w', encoding='utf-8', newline='') as outfile:
    writer = csv.writer(outfile, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(['normalized_query', 'final_line_number', 'normalized_total_count', 
                     'original_line_number', 'original_query', 'original_count'])
    
    for normalized_query, originals in sorted(query_originals.items()):
        # Only include if 2+ originals were consolidated
        if len(originals) > 1:
            final_line = final_line_numbers[normalized_query]
            total_count = query_counts[normalized_query]
            
            for orig_line, orig_query, orig_count in originals:
                writer.writerow([normalized_query, final_line, total_count, 
                               orig_line, orig_query, orig_count])
                consolidated_count += 1

# Write output CSV
with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as outfile:
    writer = csv.writer(outfile, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(['query', 'count'])
    
    for query, count in sorted_queries:
        writer.writerow([query, count])

# Calculate statistics
total_input = line_number - 2  # Subtract header and the +1 after last row
total_revised = len(revised_queries)
total_unique = len(query_counts)

# Count how many queries were part of consolidations
queries_in_consolidations = sum(1 for originals in query_originals.values() if len(originals) > 1)

print(f"✅ Processing complete!")
print(f"\n=== STATISTICS ===")
print(f"Total input queries: {total_input}")
print(f"Total revised queries: {total_revised}")
print(f"Total consolidated queries: {consolidated_count}")
print(f"Final query count: {total_unique}")

if skipped_queries:
    print(f"\n⚠️  Skipped {len(skipped_queries)} queries:")
    for line_num, orig_query, reason in skipped_queries:
        print(f"  Line {line_num}: '{orig_query}' - {reason}")

print(f"\n✅ Output written to: {OUTPUT_FILE}")
print(f"✅ Consolidation report: {CONSOLIDATED_FILE}")

# Show top 10 for verification
print("\n=== TOP 10 QUERIES ===")
for i, (query, count) in enumerate(sorted_queries[:10], 1):
    print(f"  {i}. {query}: {count}")

# Show some consolidation examples
print("\n=== CONSOLIDATION EXAMPLES ===")
consolidation_examples = [(q, o) for q, o in query_originals.items() if len(o) > 1]
if consolidation_examples:
    for i, (norm_q, originals) in enumerate(sorted(consolidation_examples, 
                                                    key=lambda x: len(x[1]), 
                                                    reverse=True)[:5], 1):
        print(f"{i}. '{norm_q}' consolidated from {len(originals)} variants:")
        for orig_line, orig_query, orig_count in originals[:3]:  # Show first 3
            print(f"     Line {orig_line}: '{orig_query}' ({orig_count})")
        if len(originals) > 3:
            print(f"     ... and {len(originals) - 3} more")
else:
    print("  No consolidations found")

PYTHON_SCRIPT

echo ""
echo "✅ Normalization complete!"
