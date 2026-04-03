import os
import asyncio
import torch
from dotenv import load_dotenv
from transformers import AutoProcessor
from colpali_engine.models.paligemma_colbert_architecture import ColPali
from qdrant_client import QdrantClient
from retriever import QdrantRetriever

# Load environment variables
load_dotenv()
qdrant_api_key = os.getenv("QDRANT_API_KEY")
qdrant_url = os.getenv("QDRANT_URL")

def initialize_components():
    """Initialize all required components"""
    print("Initializing components...")
    
    # Initialize Qdrant client
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
    
    # Initialize ColPali model and processor
    processor = AutoProcessor.from_pretrained("vidore/colpali")
    model = ColPali.from_pretrained(
        "vidore/colpali-v1.2",
        torch_dtype=torch.float32,
        device_map="cuda" if torch.cuda.is_available() else "cpu"
    ).eval()
    
    # Initialize retriever
    retriever = QdrantRetriever(qdrant_client=qdrant_client, colpali_model=model, colpali_processor=processor)
    
    print("✅ All components initialized successfully!")
    return retriever

async def test_query():
    """Test the query functionality"""
    try:
        print("Starting query test...")
        
        # Initialize retriever
        retriever = initialize_components()
        
        # Test with a simple query
        test_query = "What are the setback requirements?"
        print(f"Testing query: '{test_query}'")
        
        # Execute search
        results = await retriever.search(test_query, "woollahra-reg", top_k=3)
        
        print(f"✅ Query successful! Found {len(results.points)} results")
        
        # Print results
        for i, point in enumerate(results.points):
            print(f"Result {i+1}:")
            print(f"  Score: {point.score}")
            print(f"  Filename: {point.payload.get('filename', 'N/A')}")
            print(f"  Page: {point.payload.get('page_number', 'N/A')}")
            print()
            
        return True
        
    except Exception as e:
        print(f"❌ Query test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_query())
    if success:
        print("🎉 Query test completed successfully!")
    else:
        print("💥 Query test failed!") 