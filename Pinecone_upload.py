"""
index_documents.py
-------------------
Reads all documents from the '../data/' folder and indexes them into an existing Pinecone index using HuggingFace embeddings.

Run:
    python index_documents.py
"""

import os
import logging
from dotenv import load_dotenv
from langchain_community.document_loaders import (
    PyMuPDFLoader,
    UnstructuredWordDocumentLoader,
    UnstructuredHTMLLoader,
    TextLoader
)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore

# ----------------- CONFIG -----------------
DATA_FOLDER = os.path.join(os.path.dirname(__file__), "..", "data")
INDEX_NAME = "legal-doc-index"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 20
# ------------------------------------------

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# Load environment variables
load_dotenv()

# Initialize embedding model
embeddings = HuggingFaceEmbeddings(model_name=MODEL_NAME)

# Initialize Pinecone vector store
vectorstore = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)

# Initialize text splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP
)

# Supported file extensions and their loaders
LOADER_MAPPING = {
    ".pdf": PyMuPDFLoader,  # More robust than PyPDFLoader
    ".docx": UnstructuredWordDocumentLoader,
    ".html": UnstructuredHTMLLoader,
    ".txt": lambda path: TextLoader(path, encoding="utf-8", autodetect_encoding=True)
}

# Collect all documents
documents = []
for filename in os.listdir(DATA_FOLDER):
    ext = os.path.splitext(filename)[1].lower()
    loader_class = LOADER_MAPPING.get(ext)
    if loader_class:
        file_path = os.path.join(DATA_FOLDER, filename)
        try:
            logging.info(f"📄 Loading {filename}...")
            loader = loader_class(file_path)
            docs = loader.load()

            # Manually add 'source' metadata to each doc
            for doc in docs:
                doc.metadata["source"] = filename

            documents.extend(docs)
        except Exception as e:
            logging.error(f"❌ Failed to load {filename}: {e}")
    else:
        logging.warning(f"⚠️ Skipped unsupported file: {filename}")

# Split documents into chunks
chunks = text_splitter.split_documents(documents)

# Add metadata to chunks before indexing
for i, chunk in enumerate(chunks):
    source = chunk.metadata.get("source", f"unknown_{i}")
    chunk.metadata.update({
        "chunk_id": f"{source}_chunk_{i}",
        "doc_type": source.split(".")[-1].lower()
    })

# Index chunks into Pinecone
try:
    vectorstore.add_documents(chunks)
    logging.info(f"✅ Indexed {len(chunks)} chunks from {len(documents)} documents into '{INDEX_NAME}'")
except Exception as e:
    logging.error(f"❌ Indexing failed: {e}")