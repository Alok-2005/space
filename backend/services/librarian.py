"""
Librarian Agent - Agentic RAG System
Implements semantic search with Hierarchical Chunking over technical manuals
"""
import os
import json
import hashlib
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import numpy as np


@dataclass
class DocumentChunk:
    """A chunk of a technical document"""
    chunk_id: str
    document_id: str
    title: str
    section: str
    subsection: Optional[str]
    content: str
    metadata: Dict
    parent_chunk: Optional[str] = None
    child_chunks: List[str] = None
    
    def __post_init__(self):
        if self.child_chunks is None:
            self.child_chunks = []


class HierarchicalChunker:
    """
    Hierarchical document chunking for technical manuals
    Preserves document structure (Section -> Subsection -> Paragraph)
    """
    
    def __init__(self, 
                 max_chunk_size: int = 512,
                 overlap_size: int = 50,
                 min_chunk_size: int = 100):
        self.max_chunk_size = max_chunk_size
        self.overlap_size = overlap_size
        self.min_chunk_size = min_chunk_size
        
    def chunk_document(self, document: Dict) -> List[DocumentChunk]:
        """
        Chunk a technical document hierarchically
        
        Args:
            document: Dict with 'title', 'sections' (list of dicts)
        """
        chunks = []
        doc_id = hashlib.md5(document['title'].encode()).hexdigest()[:12]
        
        for section_idx, section in enumerate(document.get('sections', [])):
            section_title = section.get('title', f'Section {section_idx}')
            section_content = section.get('content', '')
            
            # Create section-level chunk (parent)
            section_chunk_id = f"{doc_id}_sec{section_idx}"
            section_chunk = DocumentChunk(
                chunk_id=section_chunk_id,
                document_id=doc_id,
                title=document['title'],
                section=section_title,
                subsection=None,
                content=self._truncate_to_size(section_content, self.max_chunk_size),
                metadata={
                    'level': 'section',
                    'section_idx': section_idx,
                    'full_content': section_content[:2000]  # Store more context
                }
            )
            chunks.append(section_chunk)
            
            # Process subsections
            for sub_idx, subsection in enumerate(section.get('subsections', [])):
                sub_title = subsection.get('title', f'Subsection {sub_idx}')
                sub_content = subsection.get('content', '')
                
                # Create smaller chunks from subsection content
                sub_chunks = self._chunk_text(
                    sub_content, 
                    max_size=self.max_chunk_size,
                    overlap=self.overlap_size
                )
                
                for chunk_idx, chunk_text in enumerate(sub_chunks):
                    chunk_id = f"{doc_id}_sec{section_idx}_sub{sub_idx}_chunk{chunk_idx}"
                    
                    chunk = DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=doc_id,
                        title=document['title'],
                        section=section_title,
                        subsection=sub_title,
                        content=chunk_text,
                        metadata={
                            'level': 'detail',
                            'section_idx': section_idx,
                            'subsection_idx': sub_idx,
                            'chunk_idx': chunk_idx,
                            'parent_section': section_chunk_id
                        },
                        parent_chunk=section_chunk_id
                    )
                    
                    chunks.append(chunk)
                    section_chunk.child_chunks.append(chunk_id)
                    
        return chunks
        
    def _chunk_text(self, text: str, max_size: int, overlap: int) -> List[str]:
        """Split text into overlapping chunks"""
        if len(text) <= max_size:
            return [text] if len(text) >= self.min_chunk_size else []
            
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + max_size
            
            # Try to break at sentence or paragraph
            if end < len(text):
                # Look for sentence break
                for i in range(min(end, len(text) - 1), start + max_size // 2, -1):
                    if text[i] in '.!?' and text[i+1] in ' \n':
                        end = i + 1
                        break
                        
            chunk = text[start:end].strip()
            if len(chunk) >= self.min_chunk_size:
                chunks.append(chunk)
                
            start = end - overlap
            
        return chunks
        
    def _truncate_to_size(self, text: str, max_size: int) -> str:
        """Truncate text to maximum size"""
        if len(text) <= max_size:
            return text
        return text[:max_size].rsplit('.', 1)[0] + '.'


class LibrarianAgent:
    """
    Agentic RAG system for retrieving SOPs from technical manuals
    Uses ChromaDB for vector storage and semantic search
    """
    
    def __init__(self, 
                 db_path: str = "./data/chroma_db",
                 embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize Librarian Agent
        
        Args:
            db_path: Path to ChromaDB storage
            embedding_model: HuggingFace model for embeddings
        """
        self.db_path = db_path
        self.chunker = HierarchicalChunker()
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(embedding_model)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="technical_manuals",
            metadata={"hnsw:space": "cosine"}
        )
        
        self.indexed_documents: set = set()
        
    def index_document(self, document: Dict) -> List[str]:
        """
        Index a technical manual into the vector database
        
        Args:
            document: Dict with 'title', 'source', 'sections'
            
        Returns:
            List of chunk IDs that were indexed
        """
        # Chunk the document
        chunks = self.chunker.chunk_document(document)
        
        if not chunks:
            return []
            
        # Generate embeddings
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embedding_model.encode(texts).tolist()
        
        # Prepare for ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        metadatas = [
            {
                'document_id': chunk.document_id,
                'title': chunk.title,
                'section': chunk.section,
                'subsection': chunk.subsection or '',
                'parent_chunk': chunk.parent_chunk or '',
                'level': chunk.metadata.get('level', 'unknown'),
                **{k: v for k, v in chunk.metadata.items() if k not in ['level', 'full_content']}
            }
            for chunk in chunks
        ]
        
        # Add documents to ChromaDB
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        
        self.indexed_documents.add(document['title'])
        
        return ids
        
    def semantic_search(self, 
                       query: str, 
                       n_results: int = 5,
                       filter_dict: Optional[Dict] = None) -> List[Dict]:
        """
        Perform semantic search over indexed manuals
        
        Args:
            query: Search query (e.g., "battery undervoltage recovery")
            n_results: Number of results to return
            filter_dict: Optional metadata filter
            
        Returns:
            List of retrieved chunks with scores and context
        """
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # Search
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            where=filter_dict,
            include=['documents', 'metadatas', 'distances']
        )
        
        # Format results
        formatted_results = []
        for i in range(len(results['ids'][0])):
            result = {
                'chunk_id': results['ids'][0][i],
                'content': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'similarity_score': 1 - results['distances'][0][i]  # Convert distance to similarity
            }
            
            # Get parent context if available
            parent_id = result['metadata'].get('parent_chunk')
            if parent_id:
                parent_results = self.collection.get(
                    ids=[parent_id],
                    include=['documents', 'metadatas']
                )
                if parent_results['documents']:
                    result['parent_context'] = {
                        'section': parent_results['metadatas'][0].get('section', ''),
                        'content': parent_results['documents'][0][:500]  # First 500 chars
                    }
                    
            formatted_results.append(result)
            
        return formatted_results
        
    def retrieve_sop(self, 
                     fault_type: str,
                     subsystem: str,
                     context: Optional[str] = None) -> Dict:
        """
        Retrieve Standard Operating Procedure for a specific fault
        
        Args:
            fault_type: Type of fault (e.g., "BATTERY_UNDERVOLTAGE")
            subsystem: Affected subsystem (e.g., "Electrical Power System")
            context: Additional context for search
        """
        # Construct search query
        query = f"{fault_type} {subsystem} recovery procedure"
        if context:
            query += f" {context}"
            
        # Search
        results = self.semantic_search(query, n_results=3)
        
        if not results:
            return {
                'found': False,
                'message': f'No SOP found for {fault_type} in {subsystem}',
                'recommendation': 'Contact ground control for manual procedure'
            }
            
        # Compile SOP from retrieved chunks
        sop = {
            'found': True,
            'fault_type': fault_type,
            'subsystem': subsystem,
            'query': query,
            'procedures': [],
            'sources': [],
            'retrieved_at': datetime.now().isoformat()
        }
        
        for result in results:
            procedure = {
                'section': result['metadata'].get('section', 'Unknown'),
                'subsection': result['metadata'].get('subsection', ''),
                'content': result['content'],
                'confidence': round(result['similarity_score'], 3)
            }
            
            if result.get('parent_context'):
                procedure['context'] = result['parent_context']
                
            sop['procedures'].append(procedure)
            
            # Track unique sources
            source = result['metadata'].get('title', 'Unknown Manual')
            if source not in sop['sources']:
                sop['sources'].append(source)
                
        return sop
        
    def get_document_summary(self, document_title: str) -> Dict:
        """Get summary of a specific document"""
        results = self.collection.get(
            where={'title': document_title},
            include=['metadatas']
        )
        
        if not results['ids']:
            return {'found': False}
            
        sections = set()
        for meta in results['metadatas']:
            sections.add(meta.get('section', 'Unknown'))
            
        return {
            'found': True,
            'title': document_title,
            'total_chunks': len(results['ids']),
            'sections': list(sections)
        }
        
    def delete_document(self, document_title: str) -> int:
        """Remove a document from the index"""
        results = self.collection.get(
            where={'title': document_title}
        )
        
        if results['ids']:
            self.collection.delete(ids=results['ids'])
            self.indexed_documents.discard(document_title)
            return len(results['ids'])
            
        return 0
        
    def get_stats(self) -> Dict:
        """Get database statistics"""
        count = self.collection.count()
        
        # Get all unique documents
        results = self.collection.get()
        unique_docs = set()
        for meta in results['metadatas']:
            unique_docs.add(meta.get('title', 'Unknown'))
            
        return {
            'total_chunks': count,
            'indexed_documents': list(unique_docs),
            'embedding_model': self.embedding_model.get_sentence_embedding_dimension()
        }