import os
import io
import base64
from PIL import Image
import fitz  # PyMuPDF
from concurrent.futures import ThreadPoolExecutor

# Define the directory where PDF files are stored
PDF_DIRECTORY = "./regulations"

def convert_pdf_page_to_image(pdf_path, page_num):
    """Convert a specific page of a PDF to an image."""
    doc = fitz.open(pdf_path)
    page = doc.load_page(page_num - 1)  # 0-based index
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Increase resolution
    img_data = pix.tobytes("png")
    return Image.open(io.BytesIO(img_data))

def get_image_from_base64(base64_string):
    """Convert base64 string to PIL Image."""
    image_data = base64.b64decode(base64_string)
    return Image.open(io.BytesIO(image_data))

def get_number_of_pages(pdf_path):
    """Get the number of pages in a PDF."""
    doc = fitz.open(pdf_path)
    return len(doc)

def get_relevant_document_images(search_results, collection_name):
    """Extract images from the retrieved documents."""
    retrieved_images = []
    
    for result in search_results.points:
        payload = result.payload
        filename = payload.get('filename')
        page_number = payload.get('page_number')
        
        # Construct the full path to the PDF file
        pdf_path = os.path.join(PDF_DIRECTORY, filename)
        
        try:
            # Check if the file exists
            if not os.path.exists(pdf_path):
                print(f"PDF file not found: {pdf_path}")
                continue
                
            print(f"Processing: {filename} (page {page_number}) from {pdf_path}")
            
            # Convert PDF page to image
            image = convert_pdf_page_to_image(pdf_path, page_number)
            
            # Convert image to base64 for transmission
            buffered = io.BytesIO()
            image.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            # Add to results
            retrieved_images.append({
                "filename": filename,
                "page_number": page_number,
                "image": img_str,
                "score": result.score
            })
            
        except Exception as e:
            print(f"Error processing document {filename}, page {page_number}: {e}")
            print(f"Full payload: {payload}")
    
    return retrieved_images

async def process_images_in_parallel(search_results, collection_name):
    """Process PDF images in parallel using a thread pool."""
    retrieved_images = []
    
    # Create a thread pool
    with ThreadPoolExecutor(max_workers=5) as executor:
        # Prepare the tasks
        futures = []
        for result in search_results.points:
            payload = result.payload
            filename = payload.get('filename')
            page_number = payload.get('page_number')
            
            # Construct the full path to the PDF file
            pdf_path = os.path.join(PDF_DIRECTORY, filename)
            
            # Skip if file doesn't exist
            if not os.path.exists(pdf_path):
                print(f"PDF file not found: {pdf_path}")
                continue
                
            print(f"Processing: {filename} (page {page_number}) from {pdf_path}")
            
            # Submit the task to the thread pool
            futures.append(
                executor.submit(
                    process_single_image, 
                    pdf_path, 
                    page_number, 
                    filename, 
                    result.score
                )
            )
        
        # Wait for all tasks to complete and collect results
        for future in futures:
            try:
                result = future.result()
                if result:
                    retrieved_images.append(result)
            except Exception as e:
                print(f"Error processing document: {e}")
    
    # Sort by score (highest first)
    retrieved_images.sort(key=lambda x: x['score'], reverse=True)
    
    return retrieved_images

def process_single_image(pdf_path, page_number, filename, score):
    """Process a single PDF page and convert to base64 image."""
    try:
        # Convert PDF page to image
        image = convert_pdf_page_to_image(pdf_path, page_number)
        
        # Convert image to base64 for transmission
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        # Return the result
        return {
            "filename": filename,
            "page_number": page_number,
            "image": img_str,
            "score": score
        }
    except Exception as e:
        print(f"Error processing document {filename}, page {page_number}: {e}")
        return None