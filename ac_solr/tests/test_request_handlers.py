"""
Test suite for Solr request handlers.
"""
import requests
import pytest


class TestSelectHandler:
    """Tests for the default /select request handler."""
    
    def test_count_all_documents(self, solr_select_url, expected_doc_count):
        """
        Test that the select handler returns the correct number of documents.
        This uses the default select handler with q=*:* to match all docs.
        """
        # Query all documents
        response = requests.get(solr_select_url, params={
            "q": "*:*",
            "rows": 0  # We only care about the count, not the actual docs
        })
        
        # Assert request was successful
        assert response.status_code == 200, f"Request failed: {response.text}"
        
        # Parse JSON response
        data = response.json()
        
        # Check response structure
        assert "response" in data, "Response missing 'response' field"
        assert "numFound" in data["response"], "Response missing 'numFound' field"
        
        # Verify document count
        actual_count = data["response"]["numFound"]
        assert actual_count == expected_doc_count, \
            f"Expected {expected_doc_count} documents, found {actual_count}"
        
        print(f"✅ Count test passed: {actual_count} documents found")
    
    def test_query_by_field(self, solr_select_url):
        """
        Test querying documents by the query field.
        """
        # Search for a specific query
        response = requests.get(solr_select_url, params={
            "q": "query:costume",
            "rows": 10
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Should find at least one document
        assert data["response"]["numFound"] >= 1, \
            "Should find at least one document with 'costume' query"
        
        # Verify the returned document has the query field
        docs = data["response"]["docs"]
        assert len(docs) > 0, "No documents returned"
        assert "query" in docs[0], "Document missing 'query' field"
        
        print(f"✅ Field query test passed: Found {data['response']['numFound']} matching documents")
    
    def test_search_with_wildcards(self, solr_select_url):
        """
        Test wildcard search in the query field.
        """
        # Search for queries starting with "costume"
        response = requests.get(solr_select_url, params={
            "q": "query:costume*",
            "rows": 100
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Should find multiple documents
        assert data["response"]["numFound"] >= 5, \
            "Should find at least 5 documents matching 'costume*'"
        
        # Verify all returned documents have query field starting with "costume"
        docs = data["response"]["docs"]
        for doc in docs:
            assert "query" in doc
            query_field = doc["query"]
            # Handle multi-valued field (list)
            if isinstance(query_field, list):
                query_value = query_field[0] if query_field else ""
            else:
                query_value = query_field
            
            assert query_value.startswith("costume") or query_value.startswith("costco"), \
                f"Document query '{query_value}' doesn't start with 'costume' or 'costco'"
        
        print(f"✅ Wildcard test passed: Found {data['response']['numFound']} matching documents")
    
    def test_query_s_field(self, solr_select_url):
        """
        Test querying documents by the 's' field (duplicate of query field).
        """
        # Search using the 's' field
        response = requests.get(solr_select_url, params={
            "q": "s:costume",
            "rows": 10
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Should find at least one document
        assert data["response"]["numFound"] >= 1, \
            "Should find at least one document with 's' field containing 'costume'"
        
        # Verify the returned document has both query and s fields with same value
        docs = data["response"]["docs"]
        assert len(docs) > 0, "No documents returned"
        assert "s" in docs[0], "Document missing 's' field"
        assert "query" in docs[0], "Document missing 'query' field"
        
        print(f"✅ Field 's' query test passed: Found {data['response']['numFound']} matching documents")
    
    def test_response_format(self, solr_select_url):
        """
        Test that the response has the expected JSON structure.
        """
        response = requests.get(solr_select_url, params={
            "q": "*:*",
            "rows": 1
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Check top-level structure
        assert "responseHeader" in data
        assert "response" in data
        
        # Check responseHeader structure
        assert "status" in data["responseHeader"]
        assert data["responseHeader"]["status"] == 0
        assert "QTime" in data["responseHeader"]
        
        # Check response structure
        assert "numFound" in data["response"]
        assert "start" in data["response"]
        assert "docs" in data["response"]
        assert isinstance(data["response"]["docs"], list)
        
        print(f"✅ Response format test passed")


class TestUpdateHandler:
    """Tests for the /update request handler."""
    
    def test_add_document(self, solr_collection):
        """
        Test adding a new document to the collection.
        """
        update_url = f"{solr_collection['base_url']}/update"
        select_url = f"{solr_collection['base_url']}/select"
        
        # Add a new document
        new_doc = {
            "id": "test_doc_1",
            "query": "test query for pytest",
            "s": "test query for pytest"
        }
        
        response = requests.post(
            f"{update_url}?commit=true",
            json=[new_doc],
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        
        # Verify the document was added
        response = requests.get(select_url, params={
            "q": "id:test_doc_1"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["response"]["numFound"] == 1
        
        # Handle both single value and multi-valued fields
        doc = data["response"]["docs"][0]
        query_field = doc["query"]
        if isinstance(query_field, list):
            assert "test query for pytest" in query_field
        else:
            assert query_field == "test query for pytest"
        
        print(f"✅ Add document test passed")

