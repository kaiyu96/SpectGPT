from functools import lru_cache
import hashlib
import json
import asyncio
import torch
from typing import List
from PIL import Image
from qdrant_client.models import Filter, FieldCondition, MatchAny


INDEX_NAME = "woollahra-reg"

class QdrantRetriever:
    def __init__(self, qdrant_client, colpali_model, colpali_processor):
        self.client = qdrant_client
        self.colpali_model = colpali_model
        self.colpali_processor = colpali_processor
        self.cache = {}
        
    def _hash_embedding(self, embedding):
        # Convert embedding to bytes and create hash
        embedding_bytes = json.dumps(embedding, sort_keys=True).encode()
        return hashlib.sha256(embedding_bytes).hexdigest()
    
    @lru_cache(maxsize=1000)
    async def _cached_query(self, query_hash: str, top_k: int):
        embedding = self.cache.get(query_hash)
        if not embedding:
            return None
            
        return self.client.query_points(
            collection_name=INDEX_NAME,
            query=embedding,
            limit=top_k,
            timeout=300  # Increased from 120 to 300 seconds
        )
    
    async def get_embedding(self, query_text: str):
        with torch.no_grad():
            batch_query = self.colpali_processor(
                text=[f"<image> {query_text}"],
                images=[Image.new("RGB", (448, 448), (255, 255, 255))],
                return_tensors="pt",
                padding="longest",
                truncation=False
            ).to(self.colpali_model.device)
            query_embedding = self.colpali_model(**batch_query)
            return query_embedding[0].cpu().float().numpy().tolist()

    async def search(self, query_text: str, collection_name: str, top_k: int = 10, selected_docs: List[str] = None):
        try:
            # Generate embedding
            print(f"Generating embedding for query: {query_text[:50]}...")
            embedding = await self.get_embedding(query_text)
            print(f"Embedding generated successfully, size: {len(embedding)}")
            
            query_hash = self._hash_embedding(embedding)
            filter_str = "-".join(sorted(selected_docs)) if selected_docs else "all"
            
            # Try to get from cache
            cache_key = f"{collection_name}:{query_hash}:{filter_str}"
            results = self.cache.get(cache_key)
            
            query_filter = None
            if selected_docs and len(selected_docs) > 0:
                query_filter = Filter(
                    must=[
                        FieldCondition(
                            key="filename",
                            match=MatchAny(any=selected_docs)
                        )
                    ]
                )
            
            if results is None:
                print(f"Querying Qdrant collection '{collection_name}' with top_k={top_k}...")
                results = self.client.query_points(
                    collection_name=collection_name,
                    query=embedding,
                    query_filter=query_filter,
                    limit=top_k,
                    timeout=300  # 300 seconds
                )
                print(f"Query completed successfully, found {len(results.points)} results")
                self.cache[cache_key] = results
            else:
                print("Results retrieved from cache")
            
            return results
            
        except Exception as e:
            print(f"Error in search: {e}")
            # Try a simpler query with fewer results
            try:
                print("Retrying with reduced top_k...")
                simple_embedding = await self.get_embedding(query_text)
                results = self.client.query_points(
                    collection_name=collection_name,
                    query=simple_embedding,
                    query_filter=query_filter,
                    limit=min(top_k, 3),  # Reduce to max 3 results
                    timeout=600  # Even longer timeout for retry
                )
                print(f"Retry successful, found {len(results.points)} results")
                return results
            except Exception as retry_error:
                print(f"Retry also failed: {retry_error}")
                raise retry_error

    async def batch_retrieve(self, queries: List[str], top_k: int = 10):
        tasks = []
        for query in queries:
            tasks.append(self.search(query, top_k))
        
        results = await asyncio.gather(*tasks)
        return dict(zip(queries, results))
