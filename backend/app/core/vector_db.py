"""ChromaDB vector database client"""
import chromadb
from chromadb.config import Settings
import logging
import os

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global ChromaDB client
chroma_client = None
collection = None


async def init_chromadb():
    """Initialize ChromaDB client and collection"""
    global chroma_client, collection
    try:
        # Create data directory if it doesn't exist
        os.makedirs(settings.CHROMADB_PATH, exist_ok=True)
        
        # Initialize persistent client
        chroma_client = chromadb.PersistentClient(
            path=settings.CHROMADB_PATH,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection for email embeddings
        collection = chroma_client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION,
            metadata={
                "hnsw:space": "cosine",
                "description": "Email embeddings for RAG"
            }
        )
        
        logger.info(f"ChromaDB initialized at {settings.CHROMADB_PATH}")
        logger.info(f"Collection '{settings.CHROMADB_COLLECTION}' ready")
    except Exception as e:
        logger.error(f"Failed to initialize ChromaDB: {e}")
        raise


async def close_chromadb():
    """Close ChromaDB connection"""
    global chroma_client
    try:
        if chroma_client:
            # ChromaDB PersistentClient doesn't have explicit close method
            # Connection is managed automatically
            logger.info("ChromaDB connection closed")
    except Exception as e:
        logger.error(f"Error closing ChromaDB: {e}")


class VectorDBService:
    """Vector database service for email embeddings"""
    
    @staticmethod
    async def add_embeddings(
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict]
    ):
        """Add embeddings to vector database"""
        try:
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Added {len(ids)} embeddings to vector database")
        except Exception as e:
            logger.error(f"Error adding embeddings: {e}")
            raise
    
    @staticmethod
    async def search(
        query_embedding: list[float],
        user_id: str,
        n_results: int = 10,
        filters: dict = None
    ) -> dict:
        """Search for similar email chunks"""
        try:
            # Build where clause for user filtering
            where_clause = {"user_id": user_id}
            if filters:
                where_clause.update(filters)
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_clause
            )
            return results
        except Exception as e:
            logger.error(f"Error searching vector database: {e}")
            raise
    
    @staticmethod
    async def get_collection_stats() -> dict:
        """Get collection statistics"""
        try:
            count = collection.count()
            return {
                "collection_name": settings.CHROMADB_COLLECTION,
                "document_count": count,
                "status": "active"
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {
                "collection_name": settings.CHROMADB_COLLECTION,
                "document_count": 0,
                "status": "error"
            }
    
    @staticmethod
    async def delete_by_email_id(email_id: str):
        """Delete all embeddings for a specific email"""
        try:
            # Get all IDs for this email
            results = collection.get(
                where={"email_id": email_id},
                include=["documents"]
            )
            
            if results and results.get("ids"):
                collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} embeddings for email {email_id}")
        except Exception as e:
            logger.error(f"Error deleting embeddings: {e}")
            raise
    
    @staticmethod
    async def update_embeddings(
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict]
    ):
        """Update existing embeddings in vector database"""
        try:
            # Delete existing embeddings
            if ids:
                collection.delete(ids=ids)
            
            # Add updated embeddings
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Updated {len(ids)} embeddings in vector database")
        except Exception as e:
            logger.error(f"Error updating embeddings: {e}")
            raise
    
    @staticmethod
    async def reset_collection():
        """Reset the entire collection (use with caution)"""
        try:
            chroma_client.delete_collection(name=settings.CHROMADB_COLLECTION)
            # Recreate collection
            await init_chromadb()
            logger.warning(f"Collection '{settings.CHROMADB_COLLECTION}' reset")
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise
