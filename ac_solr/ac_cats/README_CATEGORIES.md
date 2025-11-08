# Query Category Augmentation Scripts

## Overview
These scripts augment search queries with category facets from the Solr products3 collection.

## Files
- `process_categories.py` - Main script to process queries and add category facets
- `test_solr.py` - Test script to verify Solr connectivity
- `query_cats.csv` - Output file with augmented queries (generated)

## Setup
1. Create the `ac_cats` directory under `ac_solr`:
   ```bash
   mkdir -p /path/to/ac_solr/ac_cats
   cd /path/to/ac_solr/ac_cats
   ```

2. Place the scripts in the `ac_cats` directory

3. Ensure `queries.csv` exists in the parent directory (`../queries.csv`)

## Requirements
- Python 3 with `requests` library:
  ```bash
  pip install requests
  ```
- Solr running on localhost:8983 with products3 collection
- Field `body_text_en_text` must exist in products3
- Field `category_facet_en_string_mv` must exist for faceting

## Configuration
Edit these variables at the top of `process_categories.py`:
```python
N_QUERIES_TO_PROCESS = 20      # Number of valid queries to process
CAT2_THRESHOLD_PERCENT = 90    # Minimum % of cat1 count for cat2 inclusion
```

## Usage

### 1. Test Solr Connection
First, verify Solr is accessible:
```bash
python3 test_solr.py
```

This will:
- Test connection to Solr
- Run a sample query for "gloves"
- Show the facet response structure
- Display what the output would look like

### 2. Process Queries
Run the main script:
```bash
python3 process_categories.py
```

This will:
- Read `../queries.csv`
- Process the first 20 valid queries (alpha-only, no numbers)
- Search each query in Solr products3 collection
- Extract top 2 category facets
- Write results to `./query_cats.csv`

## Output Format
The `query_cats.csv` file contains:
```csv
id,query,cat1_s,cat1_url_s,cat2_s,cat2_url_s
```

Where:
- `id` - Same as query (for Solr atomic updates)
- `query` - The search query
- `cat1_s` - First category in format: `categoryId:categoryName:count`
- `cat1_url_s` - URL snippet for cat1: `query?query=query:relevance:category:categoryId`
- `cat2_s` - Second category (only if count >= 90% of cat1)
- `cat2_url_s` - URL snippet for cat2

## Valid vs Invalid Queries
- **Valid**: Alpha-only queries like "acetone", "gloves", "ethanol"
- **Invalid**: Queries with numbers/special chars like "75816-100", "25384-342"

## Example Output Row
For query "gloves" with facets:
- Cat1: "821290::Glove Boxes and Glove Bags" (407 hits)
- Cat2: "14433167::Gloves" (384 hits)

Since 384/407 = 94.3% (>= 90%), both categories are included:
```csv
gloves,gloves,821290:Glove Boxes and Glove Bags:407,gloves?query=gloves:relevance:category:821290,14433167:Gloves:384,gloves?query=gloves:relevance:category:14433167
```

## Troubleshooting

### No facets returned
- Check if the query exists in the products3 collection
- Verify the field names are correct
- Check Solr logs for errors

### Connection errors
- Ensure Solr is running: `curl http://localhost:8983/solr/admin/cores`
- Check if products3 collection exists
- Verify no firewall blocking port 8983

### Invalid queries being processed
- The script only processes queries with alphabetic characters and spaces
- Numbers, hyphens, and special characters invalidate a query

## Next Steps
After generating `query_cats.csv`, you can use atomic updates to add these category fields to another Solr collection.
