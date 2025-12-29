"""Query API endpoints"""
import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query as QueryParam
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from datetime import datetime

from app.services.query import QueryService
from app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/query", tags=["query"])


# Pydantic models for request/response
class QueryRequest(BaseModel):
    """Query request model"""
    query: str = Field(..., description="User query text")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID for context")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional metadata filters")
    top_k: int = Field(10, ge=1, le=100, description="Number of results to retrieve")
    stream: bool = Field(False, description="Whether to stream response")


class QueryResponse(BaseModel):
    """Query response model"""
    query_id: str
    query: str
    answer: str
    response_type: str
    emails: List[Dict[str, Any]] = []
    total_found: int
    citations: List[Dict[str, Any]] = []
    confidence: float
    conversation_id: Optional[str] = None
    query_analysis: Dict[str, Any]
    metadata: Dict[str, Any]


class ConversationCreateRequest(BaseModel):
    """Create conversation request"""
    initial_query: Optional[str] = Field(None, description="Optional initial query")


class ConversationSummary(BaseModel):
    """Conversation summary model"""
    conversation_id: str
    user_id: str
    created_at: str
    last_activity: str
    total_exchanges: int
    user_queries: List[str] = []
    metadata: Dict[str, Any] = {}


class QueryHistoryItem(BaseModel):
    """Query history item model"""
    id: str
    user_id: str
    query_text: str
    query_type: str
    response_text: Optional[str] = None
    response_metadata: Optional[Dict[str, Any]] = None
    processing_time_ms: Optional[int] = None
    created_at: str


# Dependency to get query service
async def get_query_service() -> QueryService:
    """Dependency to get query service instance"""
    # In production, this would get the service from a service container
    # For now, we'll need to initialize it properly
    raise NotImplementedError("Query service dependency injection needs to be implemented")


@router.post("/", response_model=QueryResponse)
async def submit_query(
    request: QueryRequest,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Submit a query and get response
    
    Args:
        request: Query request
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Query response with answer and context
    """
    try:
        logger.info(f"Processing query for user {user_id}: {request.query[:50]}...")
        
        # Process query
        response = await query_service.process_query(
            user_id=user_id,
            query=request.query,
            conversation_id=request.conversation_id,
            filters=request.filters,
            top_k=request.top_k,
            stream=request.stream
        )
        
        return QueryResponse(**response)
    
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def submit_streaming_query(
    request: QueryRequest,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Submit a query and get streaming response
    
    Args:
        request: Query request
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Streaming response
    """
    async def generate():
        """Generate streaming response"""
        try:
            logger.info(f"Processing streaming query for user {user_id}: {request.query[:50]}...")
            
            async for chunk in query_service.process_streaming_query(
                user_id=user_id,
                query=request.query,
                conversation_id=request.conversation_id,
                filters=request.filters,
                top_k=request.top_k
            ):
                # Send SSE format
                if chunk.get('type') == 'metadata':
                    yield f"data: {chunk}\n\n"
                elif chunk.get('type') == 'chunk':
                    yield f"data: {chunk}\n\n"
                elif chunk.get('type') == 'complete':
                    yield f"data: {chunk}\n\n"
                elif chunk.get('type') == 'error':
                    yield f"event: error\ndata: {chunk}\n\n"
        
        except Exception as e:
            logger.error(f"Error in streaming query: {e}")
            yield f"event: error\ndata: {str(e)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/conversations", response_model=Dict[str, str])
async def create_conversation(
    request: ConversationCreateRequest,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Create a new conversation
    
    Args:
        request: Conversation create request
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Conversation ID
    """
    try:
        conversation_id = await query_service.create_conversation(
            user_id=user_id,
            initial_query=request.initial_query
        )
        
        logger.info(f"Created conversation {conversation_id} for user {user_id}")
        return {"conversation_id": conversation_id}
    
    except Exception as e:
        logger.error(f"Error creating conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations", response_model=List[ConversationSummary])
async def get_conversations(
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get all conversations for a user
    
    Args:
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        List of conversations
    """
    try:
        conversations = await query_service.get_user_conversations(user_id)
        return [ConversationSummary(**conv) for conv in conversations]
    
    except Exception as e:
        logger.error(f"Error getting conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}", response_model=List[Dict[str, Any]])
async def get_conversation_history(
    conversation_id: str,
    limit: Optional[int] = QueryParam(None, ge=1, le=100, description="Limit on number of exchanges"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get conversation history
    
    Args:
        conversation_id: Conversation ID
        limit: Optional limit
        query_service: Query service instance
        
    Returns:
        Conversation history
    """
    try:
        history = await query_service.get_conversation_history(
            conversation_id=conversation_id,
            limit=limit
        )
        return history
    
    except Exception as e:
        logger.error(f"Error getting conversation history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/{conversation_id}/reset")
async def reset_conversation(
    conversation_id: str,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Reset conversation (clear history)
    
    Args:
        conversation_id: Conversation ID
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Success message
    """
    try:
        success = await query_service.reset_conversation(conversation_id)
        
        if success:
            logger.info(f"Reset conversation {conversation_id}")
            return {"message": "Conversation reset successfully"}
        else:
            raise HTTPException(status_code=404, detail="Conversation not found")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Delete conversation
    
    Args:
        conversation_id: Conversation ID
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Success message
    """
    try:
        success = await query_service.delete_conversation(conversation_id)
        
        if success:
            logger.info(f"Deleted conversation {conversation_id}")
            return {"message": "Conversation deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Conversation not found")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history", response_model=List[QueryHistoryItem])
async def get_query_history(
    user_id: str = QueryParam(..., description="User ID"),
    limit: int = QueryParam(50, ge=1, le=500, description="Limit on number of history items"),
    offset: int = QueryParam(0, ge=0, description="Offset for pagination"),
    start_date: Optional[datetime] = QueryParam(None, description="Start date filter"),
    end_date: Optional[datetime] = QueryParam(None, description="End date filter"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get query history for a user
    
    Args:
        user_id: User ID
        limit: Limit on results
        offset: Pagination offset
        start_date: Optional start date filter
        end_date: Optional end date filter
        query_service: Query service instance
        
    Returns:
        Query history
    """
    try:
        # Get analytics which includes query history
        analytics = await query_service.get_query_analytics(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # For now, return basic history
        # In production, this would query the database directly
        history = []
        
        return history
    
    except Exception as e:
        logger.error(f"Error getting query history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{query_id}", response_model=QueryHistoryItem)
async def get_query_details(
    query_id: str,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get details of a specific query
    
    Args:
        query_id: Query ID
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Query details
    """
    try:
        # This would query the database for specific query details
        # For now, return a placeholder
        raise HTTPException(status_code=501, detail="Query details retrieval not yet implemented")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting query details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{query_id}")
async def delete_query(
    query_id: str,
    user_id: str = QueryParam(..., description="User ID"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Delete a query from history
    
    Args:
        query_id: Query ID
        user_id: User ID
        query_service: Query service instance
        
    Returns:
        Success message
    """
    try:
        # This would delete from database
        # For now, return a placeholder
        raise HTTPException(status_code=501, detail="Query deletion not yet implemented")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics", response_model=Dict[str, Any])
async def get_user_analytics(
    user_id: str = QueryParam(..., description="User ID"),
    start_date: Optional[datetime] = QueryParam(None, description="Start date filter"),
    end_date: Optional[datetime] = QueryParam(None, description="End date filter"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get analytics for a user
    
    Args:
        user_id: User ID
        start_date: Optional start date filter
        end_date: Optional end date filter
        query_service: Query service instance
        
    Returns:
        User analytics
    """
    try:
        analytics = await query_service.get_query_analytics(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )
        return analytics
    
    except Exception as e:
        logger.error(f"Error getting user analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/system", response_model=Dict[str, Any])
async def get_system_analytics(
    start_date: Optional[datetime] = QueryParam(None, description="Start date filter"),
    end_date: Optional[datetime] = QueryParam(None, description="End date filter"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get system-wide analytics
    
    Args:
        start_date: Optional start date filter
        end_date: Optional end date filter
        query_service: Query service instance
        
    Returns:
        System analytics
    """
    try:
        analytics = await query_service.get_system_analytics(
            start_date=start_date,
            end_date=end_date
        )
        return analytics
    
    except Exception as e:
        logger.error(f"Error getting system analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/trends", response_model=Dict[str, Any])
async def get_query_trends(
    days: int = QueryParam(30, ge=1, le=365, description="Number of days to analyze"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get query trends over time
    
    Args:
        days: Number of days to analyze
        query_service: Query service instance
        
    Returns:
        Query trends
    """
    try:
        trends = await query_service.analytics.get_query_trends(days=days)
        return trends
    
    except Exception as e:
        logger.error(f"Error getting query trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/popular", response_model=List[Dict[str, Any]])
async def get_popular_queries(
    limit: int = QueryParam(20, ge=1, le=100, description="Limit on number of queries"),
    days: int = QueryParam(30, ge=1, le=365, description="Number of days to look back"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get most popular queries
    
    Args:
        limit: Maximum number of queries
        days: Number of days to look back
        query_service: Query service instance
        
    Returns:
        List of popular queries
    """
    try:
        popular = await query_service.analytics.get_popular_queries(
            limit=limit,
            days=days
        )
        return popular
    
    except Exception as e:
        logger.error(f"Error getting popular queries: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/cost", response_model=Dict[str, Any])
async def get_cost_analysis(
    start_date: Optional[datetime] = QueryParam(None, description="Start date filter"),
    end_date: Optional[datetime] = QueryParam(None, description="End date filter"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get cost analysis
    
    Args:
        start_date: Optional start date filter
        end_date: Optional end date filter
        query_service: Query service instance
        
    Returns:
        Cost analysis
    """
    try:
        cost_analysis = await query_service.analytics.get_cost_analysis(
            start_date=start_date,
            end_date=end_date
        )
        return cost_analysis
    
    except Exception as e:
        logger.error(f"Error getting cost analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=Dict[str, Any])
async def get_service_stats(
    query_service: QueryService = Depends(get_query_service)
):
    """
    Get query service statistics
    
    Args:
        query_service: Query service instance
        
    Returns:
        Service statistics
    """
    try:
        stats = await query_service.get_service_stats()
        return stats
    
    except Exception as e:
        logger.error(f"Error getting service stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=List[QueryResponse])
async def batch_process_queries(
    queries: List[str],
    user_id: str = QueryParam(..., description="User ID"),
    conversation_id: Optional[str] = QueryParam(None, description="Optional conversation ID"),
    filters: Optional[Dict[str, Any]] = QueryParam(None, description="Optional filters"),
    query_service: QueryService = Depends(get_query_service)
):
    """
    Process multiple queries in batch
    
    Args:
        queries: List of queries
        user_id: User ID
        conversation_id: Optional conversation ID
        filters: Optional filters
        query_service: Query service instance
        
    Returns:
        List of query responses
    """
    try:
        logger.info(f"Processing batch of {len(queries)} queries for user {user_id}")
        
        results = await query_service.batch_process_queries(
            user_id=user_id,
            queries=queries,
            conversation_id=conversation_id,
            filters=filters
        )
        
        return [QueryResponse(**r) if 'error' not in r else r for r in results]
    
    except Exception as e:
        logger.error(f"Error processing batch queries: {e}")
        raise HTTPException(status_code=500, detail=str(e))
