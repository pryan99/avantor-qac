"""
Pytest configuration and fixtures for Solr request handler tests.
"""
import pytest
import requests
import random
import time
import subprocess


SOLR_BASE_URL = "http://localhost:8984/solr"


@pytest.fixture(scope="session")
def collection_name():
    """Generate a unique collection name for this test session."""
    random_num = random.randint(100, 999)
    return f"req_handler_tests_{random_num}"


@pytest.fixture(scope="session")
def solr_collection(collection_name):
    """
    Create a test collection, index test data, and clean up after tests.
    """
    # Check if Solr is running
    try:
        response = requests.get(f"{SOLR_BASE_URL}/admin/cores?action=STATUS")
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        pytest.fail(f"Solr is not running on {SOLR_BASE_URL}. Start it with ./run-solr.sh\nError: {e}")
    
    # Ensure configset is available in Solr data directory
    print(f"\n📋 Ensuring configset is available...")
    try:
        subprocess.run(
            ["docker", "exec", "solr-autocomplete", "bash", "-c",
             "mkdir -p /var/solr/data/configsets/queries && cp -r /opt/solr/server/solr/configsets/queries/* /var/solr/data/configsets/queries/"],
            check=True,
            capture_output=True
        )
    except subprocess.CalledProcessError as e:
        pytest.fail(f"Failed to copy configset to Solr container: {e.stderr.decode()}")
    
    # Create collection using the 'queries' configset
    print(f"🔧 Creating collection: {collection_name}")
    create_url = f"{SOLR_BASE_URL}/admin/cores"
    params = {
        "action": "CREATE",
        "name": collection_name,
        "configSet": "queries"
    }
    
    response = requests.get(create_url, params=params)
    if response.status_code != 200:
        pytest.fail(f"Failed to create collection: {response.text}")
    
    # Wait a moment for collection to be ready
    time.sleep(1)
    
    # Index test data based on core-api-response.json
    test_docs = [
        {
            "id": "1",
            "query": "costume"
        },
        {
            "id": "2",
            "query": "costume for dogs"
        },
        {
            "id": "3",
            "query": "costumes for boys"
        },
        {
            "id": "4",
            "query": "costco hot dog"
        },
        {
            "id": "5",
            "query": "costume adult"
        },
        {
            "id": "6",
            "query": "costumes kids"
        },
        {
            "id": "7",
            "query": "costume toddler"
        }
    ]
    
    print(f"📝 Indexing {len(test_docs)} test documents...")
    update_url = f"{SOLR_BASE_URL}/{collection_name}/update?commit=true"
    response = requests.post(
        update_url,
        json=test_docs,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code != 200:
        # Clean up collection before failing
        requests.get(f"{SOLR_BASE_URL}/admin/cores", params={"action": "UNLOAD", "core": collection_name, "deleteInstanceDir": "true"})
        pytest.fail(f"Failed to index documents: {response.text}")
    
    print(f"✅ Collection {collection_name} ready with {len(test_docs)} documents")
    
    # Yield to tests
    yield {
        "name": collection_name,
        "base_url": f"{SOLR_BASE_URL}/{collection_name}",
        "doc_count": len(test_docs)
    }
    
    # Cleanup: Delete collection after all tests
    print(f"\n🧹 Cleaning up collection: {collection_name}")
    unload_url = f"{SOLR_BASE_URL}/admin/cores"
    params = {
        "action": "UNLOAD",
        "core": collection_name,
        "deleteInstanceDir": "true"
    }
    requests.get(unload_url, params=params)
    print(f"✅ Collection {collection_name} deleted")


@pytest.fixture
def solr_select_url(solr_collection):
    """Get the select handler URL for the test collection."""
    return f"{solr_collection['base_url']}/select"


@pytest.fixture
def expected_doc_count(solr_collection):
    """Get the expected document count."""
    return solr_collection["doc_count"]

