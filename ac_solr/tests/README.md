# Solr Request Handler Tests

Pytest suite for testing Solr request handlers with a temporary test collection.

## Setup

1. **Ensure Solr is running**:
   ```bash
   cd ..
   ./run-solr.sh
   ```

2. **Install test dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running Tests

### Run all tests
```bash
pytest -v
```

### Run specific test file
```bash
pytest test_request_handlers.py -v
```

### Run specific test class
```bash
pytest test_request_handlers.py::TestSelectHandler -v
```

### Run specific test
```bash
pytest test_request_handlers.py::TestSelectHandler::test_count_all_documents -v
```

### Run with output capture disabled (see print statements)
```bash
pytest -v -s
```

## How It Works

### Test Collection Setup

The `conftest.py` fixture automatically:
1. Verifies Solr is running
2. Copies the `queries` configset to Solr's data directory (if needed)
3. Creates a temporary collection named `req_handler_tests_<NNN>` (random 3-digit number)
4. Uses the existing `queries` configset
5. Indexes test data from `core-api-response.json` examples:
   - 7 documents with query strings
   - Fields: `id`, `query`, `s` (duplicate of query)
6. Runs all tests against this collection
7. Automatically deletes the collection after tests complete

### Test Data

Based on `core-api-response.json`:
```json
[
  {"id": "1", "query": "costume", "s": "costume"},
  {"id": "2", "query": "costume for dogs", "s": "costume for dogs"},
  {"id": "3", "query": "costumes for boys", "s": "costumes for boys"},
  {"id": "4", "query": "costco hot dog", "s": "costco hot dog"},
  {"id": "5", "query": "costume adult", "s": "costume adult"},
  {"id": "6", "query": "costumes kids", "s": "costumes kids"},
  {"id": "7", "query": "costume toddler", "s": "costume toddler"}
]
```

**Fields:**
- `id` - Unique document identifier
- `query` - The search query string
- `s` - Duplicate of query field (for testing multiple field searches)

## Test Coverage

### TestSelectHandler
- ✅ `test_count_all_documents` - Count all docs using `q=*:*`
- ✅ `test_query_by_field` - Query specific field
- ✅ `test_search_with_wildcards` - Wildcard searches
- ✅ `test_query_s_field` - Query the 's' field (duplicate of query)
- ✅ `test_response_format` - Validate JSON structure

### TestUpdateHandler
- ✅ `test_add_document` - Add and verify documents

## Adding More Tests

Simply add new test methods to the existing classes or create new test classes:

```python
class TestMyNewHandler:
    def test_my_feature(self, solr_select_url):
        response = requests.get(solr_select_url, params={"q": "..."})
        assert response.status_code == 200
        # ... more assertions
```

## Fixtures Available

- `collection_name` - The generated collection name
- `solr_collection` - Full collection info (name, base_url, doc_count)
- `solr_select_url` - Direct URL to the /select handler
- `expected_doc_count` - Number of documents indexed (7)

## Cleanup

The test collection is automatically deleted after tests complete. If tests are interrupted, you can manually clean up:

```bash
curl "http://localhost:8984/solr/admin/cores?action=UNLOAD&core=req_handler_tests_XXX&deleteInstanceDir=true"
```

Replace `XXX` with the actual number from the collection name.

