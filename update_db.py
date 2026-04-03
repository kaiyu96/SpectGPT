import os
import torch
import fitz
from dotenv import load_dotenv
from colpali_engine.models.paligemma_colbert_architecture import ColPali
from transformers import AutoProcessor
from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance,
    MultiVectorConfig,
    MultiVectorComparator,
    PointStruct,
    OptimizersConfigDiff,
    ScalarQuantization,
    ScalarQuantizationConfig,
    ScalarType,
)
from multimodal_utils import (
    get_image_from_base64, 
    convert_pdf_page_to_image,
    get_number_of_pages
)
from tqdm import tqdm
import stamina
import uuid


# Define constants
INDEX_NAME = "woollahra-reg"
VECTOR_SIZE = 128  # Adjust based on model's output
PDF_DIRECTORY = "./regulations"
BATCH_SIZE = 1  # Adjust based on GPU memory constraints

# Load environment variables
load_dotenv()
# Initialize Qdrant client
qdrant_api_key = os.getenv("QDRANT_API_KEY")
if not qdrant_api_key:
    raise ValueError("QDRANT_API_KEY not found in .env file")
# Get HuggingFace token
hf_token = os.getenv("HF_TOKEN")
if not hf_token:
    raise ValueError("HF_TOKEN not found in .env file")

qdrant_url = os.getenv("QDRANT_URL")
qdrant_client = QdrantClient(
    url=qdrant_url, 
    api_key=qdrant_api_key,
)
# print(qdrant_client.get_collections())  # print existing collections

# Recreate Qdrant collection
qdrant_client.create_collection(
    collection_name=INDEX_NAME,
    on_disk_payload=True,  # store the payload on disk
    optimizers_config=OptimizersConfigDiff(
        indexing_threshold=100
    ),  # it can be useful to swith this off when doing a bulk upload and then manually trigger the indexing once the upload is done
    vectors_config=VectorParams(
        size=VECTOR_SIZE,
        distance=Distance.COSINE,
        multivector_config=MultiVectorConfig(
            comparator=MultiVectorComparator.MAX_SIM
        ),
        quantization_config=ScalarQuantization(
            scalar=ScalarQuantizationConfig(
                type=ScalarType.INT8,
                quantile=0.99,
                always_ram=False, # Set to true to improve performance at the cost of higher memory load
            ),
        ),
    ),
)

# Initialize the device
device = "cuda" if torch.cuda.is_available() else "cpu"

colpali_processor = AutoProcessor.from_pretrained("vidore/colpali")
model_name = "vidore/colpali-v1.2"
colpali_model = ColPali.from_pretrained(
    model_name,
    torch_dtype=torch.float32,
    device_map=device,
).eval()

@stamina.retry(on=Exception, attempts=3)
def upsert_to_qdrant(points):
    try:
        qdrant_client.upsert(
            collection_name=INDEX_NAME,
            points=points,
            wait=False,
        )
    except Exception as e:
        print(f"Error during upsert: {e}")
        return False
    return True

def convert_pdf_page_to_embedding(pdf_path, page_num, model, processor, device):
    image = convert_pdf_page_to_image(pdf_path, page_num)
    # Process and encode images
    with torch.no_grad():
        batch_images = processor(
            images=[image],
            return_tensors="pt",
            truncation=True
        ).to(device)
        image_embedding = model(**batch_images)
    multivector = image_embedding.cpu().float().numpy().tolist()

    return multivector[0]

def main():
    # Check CUDA availability
    print("CUDA Available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("CUDA Version:", torch.version.cuda)
        print("Number of GPUs:", torch.cuda.device_count())
        print("GPU Name:", torch.cuda.get_device_name(0))

    # Index PDFs and upsert embeddings to Qdrant
    total_pdfs = len([f for f in os.listdir(PDF_DIRECTORY) if f.endswith(".pdf")])
    batch_points = []

    with tqdm(total=total_pdfs, desc="Indexing PDFs") as pbar:
        for i, pdf_file in enumerate(os.listdir(PDF_DIRECTORY)):
            if not pdf_file.endswith(".pdf"):
                continue
            pdf_path = os.path.join(PDF_DIRECTORY, pdf_file)
            num_pages = get_number_of_pages(pdf_path)
            
            # Open PDF for text extraction
            pdf_doc = fitz.open(pdf_path)

            for page_num in range(1, num_pages + 1):
                try:
                    page_text = pdf_doc.load_page(page_num - 1).get_text("text").strip()
                except Exception:
                    page_text = ""

                embedding = convert_pdf_page_to_embedding(
                    pdf_path, 
                    page_num, 
                    colpali_model, 
                    colpali_processor, 
                    device
                )
                vector_id = str(uuid.uuid4()) 
                point = PointStruct(
                    id=vector_id,
                    vector=embedding,
                    payload={
                        "filename": pdf_file,
                        "page_number": page_num,
                        "page_text": page_text
                    }
                )
                # Upsert to Qdrant in batches
                if (i * num_pages + page_num) % BATCH_SIZE == 0:
                    upsert_to_qdrant(points=batch_points)
                    batch_points.clear()
                batch_points.append(point)
            pbar.update(1)

    # Upsert any remaining points
    if batch_points:
        upsert_to_qdrant(points=batch_points)

    print("Indexing complete!")

if __name__ == "__main__":
    main()
