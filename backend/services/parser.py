import os
from langchain_community.document_loaders import PyPDFLoader

TEMP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "temp")

def parse_pdf(file_bytes: bytes, filename: str) -> str:
    """
    Saves the PDF bytes to a local temporary directory in the workspace,
    uses PyPDFLoader to load and parse, then cleans up.
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    temp_path = os.path.join(TEMP_DIR, filename)
    
    try:
        # Write temporary file
        with open(temp_path, "wb") as f:
            f.write(file_bytes)
        
        # Load using langchain PyPDFLoader
        loader = PyPDFLoader(temp_path)
        docs = loader.load()
        
        text = "\n".join([doc.page_content for doc in docs])
        return text
    except Exception as e:
        # Fallback to direct pypdf in case PyPDFLoader fails or has dependency issues
        try:
            import pypdf
            reader = pypdf.PdfReader(temp_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except Exception as fallback_err:
            raise RuntimeError(f"Failed to parse PDF using both PyPDFLoader and pypdf fallback. Original error: {str(e)}. Fallback error: {str(fallback_err)}")
    finally:
        # Clean up temporary file
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
