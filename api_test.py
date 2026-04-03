import requests
import json


def test_fastapi_query(query_text):
    url = "http://127.0.0.1:5000/query"  # FastAPI endpoint
    headers = {"Content-Type": "application/json"}
    data = {"query": query_text}

    response = requests.post(url, headers=headers, data=json.dumps(data))

    if response.status_code == 200:
        result = response.json()
        print("API Response (FastAPI):")
        print("Response:", result["response"])
        
        # Check if docs are in the response
        if "docs" in result and len(result["docs"]) > 0:
            print(f"\nRetrieved {len(result['docs'])} documents:")
            
            # Print information about each document
            for i, doc in enumerate(result["docs"]):
                print(f"\nDocument {i+1}:")
                print(f"  Filename: {doc.get('filename', 'N/A')}")
                print(f"  Page: {doc.get('page_number', 'N/A')}")
                print(f"  Score: {doc.get('score', 'N/A')}")
                
                # Verify base64 image is present
                if "image" in doc and doc["image"]:
                    print(f"  Image: Base64 data present ({len(doc['image'])} characters)")
                else:
                    print("  Image: No image data found")
        else:
            print("No documents retrieved")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


# Test the API
test_query = "Please explain the various types of building regulations in Woollahra, including zoning, setbacks, and height limits."

# Test the FastAPI endpoint
print("Testing FastAPI endpoint...")
test_fastapi_query(test_query)
