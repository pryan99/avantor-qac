# Query Category Augmentation System

## Overview
This system augments search queries with category facets from Solr's products3 collection and updates the queries collection with category information using atomic updates.

## System Architecture
```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  queries.csv    │────>│process_categories│────>│ query_cats.csv  │
│  (input data)   │     │     .py          │     │ (augmented)     │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                               │                           │
                               ▼                           ▼
                        ┌──────────────────┐     ┌──────────────────┐
                        │ Solr products3   │     │ atomic_update.py │
                        │ (port 8983)      │     │                  │
                        │ Gets categories  │     └──────────────────┘
                        └──────────────────┘              │
                                                          ▼
                        ┌──────────────────┐     ┌──────────────────┐
                        │  kill_cats.txt   │────>│  kill_cats.py    │
                        │ (problem queries)│     │ (delete cats)    │
                        └──────────────────┘     └──────────────────┘
                                                          │
                                                          ▼
                                                 ┌──────────────────┐
                                                 │ Solr queries     │
                                                 │ (port 8984)      │
                                                 │ Updated records  │
                                                 └──────────────────┘
```

## Files

| File | Purpose |
|------|---------|
| `process_categories.py` | Main script to fetch category facets from products3 |
| `atomic_update.py` | Applies category fields to queries collection |
| `kill_cats.py` | Removes category fields from specified queries |
| `kill_cats.txt` | List of queries to remove categories from |
| `query_cats.csv` | Generated file with category augmentations |
| `test_solr.py` | Tests Solr connectivity before processing |

## Prerequisites

### System Requirements
- Python 3 with `requests` library: `pip install requests`
- Solr instances:
  - **products3 collection** on port 8983 (source of category data)
  - **queries collection** on port 8984 (target for updates)

### Required Solr Fields
- products3: `body_text_en_text` (searchable), `category_facet_en_string_mv` (facet field)
- queries: Must support dynamic fields `*_s` for string fields

### Input Data
- `../queries.csv` file with format:
  ```csv
  query,count
  acetone,2191
  nitrile gloves,1882
  ```

## Complete Workflow

### Step 1: Test Connectivity
Verify Solr is accessible before processing:
```bash
python3 test_solr.py
```

This confirms:
- Connection to products3 on port 8983
- Field availability
- Sample query execution

### Step 2: Generate Category Data
Process queries to fetch category facets:
```bash
python3 process_categories.py
```

**What it does:**
- Reads `../queries.csv`
- Processes first 20 valid queries (configurable)
- Valid = alphabetic characters only (skips "75816-100", processes "acetone")
- Searches each in products3 collection
- Extracts top 2 category facets
- Outputs `query_cats.csv`

**Configuration** (edit at top of script):
```python
N_QUERIES_TO_PROCESS = 20      # Number of queries to process
CAT2_THRESHOLD_PERCENT = 90    # Minimum % for cat2_url_s inclusion
```

### Step 3: Apply Updates to Solr
Add category fields to queries collection:
```bash
python3 atomic_update.py
```

**What it does:**
- Reads `query_cats.csv`
- Checks each document exists in queries collection (port 8984)
- Performs atomic updates (only adds fields, preserves existing data)
- Batch processing for efficiency
- Reports success/failure statistics

### Step 4: Remove Bad Categories (When Needed)
If category data is incorrect for certain queries:

1. Create/edit `kill_cats.txt`:
   ```
   syringe
   gloves
   pipette
   ```

2. Run deletion:
   ```bash
   python3 kill_cats.py
   ```

**What it does:**
- Removes ALL category fields from listed queries
- Uses atomic updates with `null` values
- Preserves all other fields

## Output Format

### query_cats.csv Structure
```csv
id,query,cat1_s,cat1_url_s,cat1_label_s,cat2_s,cat2_url_s,cat2_label_s
```

| Field | Description | Example |
|-------|-------------|---------|
| `id` | Same as query (for Solr matching) | `gloves` |
| `query` | Search query | `gloves` |
| `cat1_s` | First category: ID:Name:Count | `821290:Glove Boxes and Glove Bags:407` |
| `cat1_url_s` | Navigation URL for cat1 | `gloves?query=gloves:relevance:category:821290` |
| `cat1_label_s` | Category name only | `Glove Boxes and Glove Bags` |
| `cat2_s` | Second category (always if exists) | `14433167:Gloves:384` |
| `cat2_url_s` | URL for cat2 (only if ≥90% of cat1) | `gloves?query=gloves:relevance:category:14433167` |
| `cat2_label_s` | Second category name only | `Gloves` |

### Special Cases

#### Multi-Category Facets
Some facets contain multiple categories:
```
"555475::Syringe Filters", "553470::Filters": 1280
```
→ Only the FIRST category is used: `555475::Syringe Filters`

#### Cat2 Threshold Logic
- `cat2_s` and `cat2_label_s`: ALWAYS populated if second category exists
- `cat2_url_s`: ONLY populated if count ≥ 90% of cat1's count

Example: If cat1=407 hits, cat2=384 hits → 384/407 = 94.3% → cat2_url_s included
Example: If cat1=407 hits, cat2=300 hits → 300/407 = 73.7% → cat2_url_s empty

## Troubleshooting

### CSV Reading Issues
**Problem:** "Error reading input file: 'query'"
**Solution:** File has UTF-8 BOM. Script handles this with `encoding='utf-8-sig'`

### Multi-word Query Errors
**Problem:** Solr errors on queries like "nitrile gloves"
**Solution:** Script wraps queries in parentheses: `body_text_en_text:(nitrile gloves)`

### Documents Not Found
**Problem:** Many queries "not found in Solr" during atomic updates
**Causes:**
- Documents not loaded in queries collection
- Case sensitivity mismatch
- Wrong port (should be 8984)

### No Facets Returned
**Problem:** Queries return no category facets
**Causes:**
- Query doesn't match products in products3
- Field names incorrect
- Solr configuration issue

### Update Failures
**Problem:** Atomic updates fail
**Solutions:**
- Ensure dynamic fields (*_s) enabled in schema
- Check Solr not in read-only mode
- Verify field types match (all are strings)
- Manual commit: `curl "http://localhost:8984/solr/queries/update?commit=true"`

## Re-processing Workflow

After deleting categories with `kill_cats.py`:

1. Regenerate corrected data:
   ```bash
   python3 process_categories.py
   ```

2. Re-apply to Solr:
   ```bash
   python3 atomic_update.py
   ```

## Directory Structure
```
ac_cats/
├── process_categories.py   # Main processing script
├── atomic_update.py        # Solr updater
├── kill_cats.py           # Category remover
├── test_solr.py           # Connectivity tester
├── kill_cats.txt          # Queries to clean (created as needed)
├── query_cats.csv         # Generated augmented data
└── README_CATEGORIES.md   # This file

../queries.csv             # Input data (parent directory)
```

## Performance Notes

- Process ~20 queries: ~30 seconds (depends on Solr response time)
- Atomic updates: ~100 documents/second in batches
- CSV processing: Handles ~750k records efficiently
- Memory usage: Minimal (streaming processing)

## Important Constraints

1. **Atomic updates don't create documents** - Records must exist in queries collection
2. **Alpha-only processing** - Queries with numbers/special chars are skipped
3. **First category only** - Multi-category facets use first category
4. **UTF-8 BOM handling** - Automatically handled for Excel-exported CSVs
5. **Graceful failures** - Missing documents logged but don't stop processing
