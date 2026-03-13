import os
import requests
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.tools import tool
import logging

logger = logging.getLogger(__name__)

# Constants
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "chroma_db")

PDF_URLS = {
    "Amazon-2024-Annual-Report": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/ar/Amazon-2024-Annual-Report.pdf",
    "AMZN-Q3-2025-Earnings-Release": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/q3/AMZN-Q3-2025-Earnings-Release.pdf",
    "AMZN-Q2-2025-Earnings-Release": "https://s2.q4cdn.com/299287126/files/doc_financials/2025/q2/AMZN-Q2-2025-Earnings-Release.pdf"
}

# Global vector store instance
vector_store = None

def download_pdfs():
    """Downloads the required PDFs if they don't exist locally."""
    os.makedirs(DATA_DIR, exist_ok=True)
    for name, url in PDF_URLS.items():
        file_path = os.path.join(DATA_DIR, f"{name}.pdf")
        if not os.path.exists(file_path):
            logger.info(f"Downloading {name}.pdf...")
            try:
                response = requests.get(url, stream=True)
                response.raise_for_status()
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                logger.info(f"Successfully downloaded {name}.pdf")
            except Exception as e:
                logger.error(f"Failed to download {name}.pdf: {e}")

def init_knowledge_base():
    """
    Initializes the local ChromaDB. If it doesn't exist, reads the PDFs,
    embeds them using a free open-source embedding model, and saves to disk.
    """
    global vector_store
    
    # Use a free, high-quality open-source embedding model
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    # If the DB already exists locally, just load it
    if os.path.exists(DB_DIR) and os.listdir(DB_DIR):
        logger.info("Loading existing ChromaDB Knowledge Base...")
        vector_store = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)
        return vector_store
        
    logger.info("Building new ChromaDB Knowledge Base...")
    download_pdfs()
    
    docs = []
    for name in PDF_URLS.keys():
        file_path = os.path.join(DATA_DIR, f"{name}.pdf")
        if os.path.exists(file_path):
            logger.info(f"Loading and splitting {name}.pdf")
            loader = PyPDFLoader(file_path)
            docs.extend(loader.load())
            
    if not docs:
         logger.warning("No documents found to build the knowledge base.")
         return None
         
    # Split text into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )
    splits = text_splitter.split_documents(docs)
    
    logger.info(f"Creating vector store with {len(splits)} document chunks.")
    vector_store = Chroma.from_documents(
        documents=splits,
        embedding=embeddings,
        persist_directory=DB_DIR
    )
    logger.info("Knowledge Base initialized successfully.")
    return vector_store

@tool
def search_financial_documents(query: str) -> str:
    """
    Searches the Amazon financial documents (2024 Annual Report, Q2/Q3 2025 Earnings)
    to answer questions about company performance, financials, or AI business.
    Args:
        query: The search query or question to find in the documents.
    Returns:
        Relevant excerpts from the documents.
    """
    global vector_store
    
    if not vector_store:
        vector_store = init_knowledge_base()
        if not vector_store:
            return "Error: Knowledge Base is uninitialized and documents could not be loaded."
            
    try:
        # Retrieve top 4 most relevant chunks
        results = vector_store.similarity_search(query, k=4)
        if not results:
            return "No relevant information found in the financial documents for this query."
            
        formatted_results = "\n\n".join(
            [f"Source ({doc.metadata.get('source', 'Unknown')} - Page {doc.metadata.get('page', '?')}):\n{doc.page_content}" 
             for doc in results]
        )
        return formatted_results
        
    except Exception as e:
        logger.error(f"Error querying knowledge base: {str(e)}")
        return "An error occurred while searching the financial documents."

