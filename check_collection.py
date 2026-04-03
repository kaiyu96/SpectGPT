import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient

load_dotenv()
url = os.getenv('QDRANT_URL')
api_key = os.getenv('QDRANT_API_KEY')

try:
    client = QdrantClient(url=url, api_key=api_key)
    collections = client.get_collections()
    print("✅ Qdrant connection successful!")
    print(f"All collections: {[c.name for c in collections.collections]}")
    
    # Check specifically for woollahra-reg
    if 'woollahra-reg' in [c.name for c in collections.collections]:
        print("✅ woollahra-reg collection exists!")
        
        # Get collection info
        collection_info = client.get_collection('woollahra-reg')
        print(f"Vector count: {collection_info.vectors_count}")
        
        # Check if it has any points
        try:
            points_count = client.count('woollahra-reg')
            print(f"Points count: {points_count.count}")
        except Exception as e:
            print(f"Error counting points: {e}")
        
    else:
        print("❌ woollahra-reg collection does NOT exist!")
        
except Exception as e:
    print(f"❌ Error: {e}") 