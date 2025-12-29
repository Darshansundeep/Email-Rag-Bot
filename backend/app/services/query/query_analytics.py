"""Query analytics service for tracking metrics and usage"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


class QueryAnalytics:
    """Service for tracking and analyzing query metrics"""
    
    def __init__(self):
        """Initialize query analytics service"""
        self.query_metrics: List[Dict[str, Any]] = []
        self.daily_stats: Dict[str, Dict[str, Any]] = defaultdict(dict)
        
        logger.info("Query analytics service initialized")
    
    async def track_query(
        self,
        query_id: str,
        user_id: str,
        query_text: str,
        query_type: str,
        processing_time_ms: int,
        tokens_used: int,
        cost: float,
        result_count: int,
        success: bool = True,
        error: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Track query metrics
        
        Args:
            query_id: Query ID
            user_id: User ID
            query_text: Query text
            query_type: Type of query
            processing_time_ms: Processing time in milliseconds
            tokens_used: Total tokens used
            cost: Cost in USD
            result_count: Number of results returned
            success: Whether query was successful
            error: Optional error message
            
        Returns:
            Metric record
        """
        timestamp = datetime.utcnow()
        date_key = timestamp.strftime('%Y-%m-%d')
        
        # Create metric record
        metric = {
            'query_id': query_id,
            'user_id': user_id,
            'query_text': query_text,
            'query_type': query_type,
            'processing_time_ms': processing_time_ms,
            'tokens_used': tokens_used,
            'cost': cost,
            'result_count': result_count,
            'success': success,
            'error': error,
            'timestamp': timestamp,
            'date_key': date_key
        }
        
        # Add to metrics
        self.query_metrics.append(metric)
        
        # Update daily stats
        self._update_daily_stats(date_key, metric)
        
        logger.debug(f"Tracked query {query_id} for user {user_id}")
        return metric
    
    def _update_daily_stats(
        self,
        date_key: str,
        metric: Dict[str, Any]
    ):
        """
        Update daily statistics
        
        Args:
            date_key: Date key (YYYY-MM-DD)
            metric: Metric record
        """
        stats = self.daily_stats[date_key]
        
        # Increment counts
        stats['total_queries'] = stats.get('total_queries', 0) + 1
        stats['successful_queries'] = stats.get('successful_queries', 0) + (1 if metric['success'] else 0)
        stats['failed_queries'] = stats.get('failed_queries', 0) + (0 if metric['success'] else 1)
        
        # Accumulate values
        stats['total_processing_time_ms'] = stats.get('total_processing_time_ms', 0) + metric['processing_time_ms']
        stats['total_tokens'] = stats.get('total_tokens', 0) + metric['tokens_used']
        stats['total_cost'] = stats.get('total_cost', 0.0) + metric['cost']
        stats['total_results'] = stats.get('total_results', 0) + metric['result_count']
        
        # Track query types
        if 'query_types' not in stats:
            stats['query_types'] = defaultdict(int)
        stats['query_types'][metric['query_type']] += 1
    
    async def get_user_analytics(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get analytics for a specific user
        
        Args:
            user_id: User ID
            start_date: Optional start date
            end_date: Optional end date
            
        Returns:
            User analytics dictionary
        """
        # Filter metrics for user
        user_metrics = [
            m for m in self.query_metrics
            if m['user_id'] == user_id
        ]
        
        # Apply date filters
        if start_date:
            user_metrics = [m for m in user_metrics if m['timestamp'] >= start_date]
        if end_date:
            user_metrics = [m for m in user_metrics if m['timestamp'] <= end_date]
        
        if not user_metrics:
            return {
                'user_id': user_id,
                'total_queries': 0,
                'successful_queries': 0,
                'failed_queries': 0,
                'average_processing_time_ms': 0,
                'total_tokens': 0,
                'total_cost': 0.0,
                'query_types': {},
                'popular_queries': []
            }
        
        # Calculate statistics
        successful = [m for m in user_metrics if m['success']]
        failed = [m for m in user_metrics if not m['success']]
        
        processing_times = [m['processing_time_ms'] for m in user_metrics]
        
        # Query type distribution
        query_types = defaultdict(int)
        for m in user_metrics:
            query_types[m['query_type']] += 1
        
        # Popular queries
        query_counts = defaultdict(int)
        for m in user_metrics:
            query_counts[m['query_text']] += 1
        
        popular_queries = sorted(
            query_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        return {
            'user_id': user_id,
            'total_queries': len(user_metrics),
            'successful_queries': len(successful),
            'failed_queries': len(failed),
            'success_rate': len(successful) / len(user_metrics) if user_metrics else 0,
            'average_processing_time_ms': statistics.mean(processing_times) if processing_times else 0,
            'median_processing_time_ms': statistics.median(processing_times) if processing_times else 0,
            'total_tokens': sum(m['tokens_used'] for m in user_metrics),
            'total_cost': sum(m['cost'] for m in user_metrics),
            'average_tokens_per_query': sum(m['tokens_used'] for m in user_metrics) / len(user_metrics),
            'average_cost_per_query': sum(m['cost'] for m in user_metrics) / len(user_metrics),
            'query_types': dict(query_types),
            'popular_queries': [
                {'query': q, 'count': c}
                for q, c in popular_queries
            ],
            'date_range': {
                'start': min(m['timestamp'] for m in user_metrics).isoformat(),
                'end': max(m['timestamp'] for m in user_metrics).isoformat()
            }
        }
    
    async def get_system_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get overall system analytics
        
        Args:
            start_date: Optional start date
            end_date: Optional end date
            
        Returns:
            System analytics dictionary
        """
        # Apply date filters
        metrics = self.query_metrics.copy()
        
        if start_date:
            metrics = [m for m in metrics if m['timestamp'] >= start_date]
        if end_date:
            metrics = [m for m in metrics if m['timestamp'] <= end_date]
        
        if not metrics:
            return {
                'total_queries': 0,
                'unique_users': 0,
                'successful_queries': 0,
                'failed_queries': 0,
                'average_processing_time_ms': 0,
                'total_tokens': 0,
                'total_cost': 0.0,
                'query_types': {},
                'daily_breakdown': {}
            }
        
        # Calculate statistics
        successful = [m for m in metrics if m['success']]
        failed = [m for m in metrics if not m['success']]
        
        processing_times = [m['processing_time_ms'] for m in metrics]
        
        # Unique users
        unique_users = len(set(m['user_id'] for m in metrics))
        
        # Query type distribution
        query_types = defaultdict(int)
        for m in metrics:
            query_types[m['query_type']] += 1
        
        # Daily breakdown
        daily_breakdown = defaultdict(lambda: {
            'total_queries': 0,
            'successful_queries': 0,
            'total_tokens': 0,
            'total_cost': 0.0
        })
        
        for m in metrics:
            date_key = m['date_key']
            daily_breakdown[date_key]['total_queries'] += 1
            if m['success']:
                daily_breakdown[date_key]['successful_queries'] += 1
            daily_breakdown[date_key]['total_tokens'] += m['tokens_used']
            daily_breakdown[date_key]['total_cost'] += m['cost']
        
        return {
            'total_queries': len(metrics),
            'unique_users': unique_users,
            'successful_queries': len(successful),
            'failed_queries': len(failed),
            'success_rate': len(successful) / len(metrics) if metrics else 0,
            'average_processing_time_ms': statistics.mean(processing_times) if processing_times else 0,
            'median_processing_time_ms': statistics.median(processing_times) if processing_times else 0,
            'p95_processing_time_ms': statistics.quantiles(processing_times, n=20)[18] if len(processing_times) >= 20 else max(processing_times) if processing_times else 0,
            'total_tokens': sum(m['tokens_used'] for m in metrics),
            'total_cost': sum(m['cost'] for m in metrics),
            'average_tokens_per_query': sum(m['tokens_used'] for m in metrics) / len(metrics),
            'average_cost_per_query': sum(m['cost'] for m in metrics) / len(metrics),
            'query_types': dict(query_types),
            'daily_breakdown': dict(daily_breakdown),
            'date_range': {
                'start': min(m['timestamp'] for m in metrics).isoformat(),
                'end': max(m['timestamp'] for m in metrics).isoformat()
            }
        }
    
    async def get_query_trends(
        self,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get query trends over time
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Trends dictionary
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Filter metrics
        recent_metrics = [
            m for m in self.query_metrics
            if m['timestamp'] >= cutoff_date
        ]
        
        if not recent_metrics:
            return {
                'period_days': days,
                'trend': 'insufficient_data',
                'daily_averages': [],
                'growth_rate': 0.0
            }
        
        # Group by day
        daily_counts = defaultdict(int)
        for m in recent_metrics:
            daily_counts[m['date_key']] += 1
        
        # Calculate daily averages
        dates = sorted(daily_counts.keys())
        daily_averages = [
            {
                'date': date,
                'query_count': daily_counts[date]
            }
            for date in dates
        ]
        
        # Calculate trend
        if len(daily_averages) >= 2:
            first_half = daily_averages[:len(daily_averages)//2]
            second_half = daily_averages[len(daily_averages)//2:]
            
            avg_first = sum(d['query_count'] for d in first_half) / len(first_half)
            avg_second = sum(d['query_count'] for d in second_half) / len(second_half)
            
            growth_rate = ((avg_second - avg_first) / avg_first * 100) if avg_first > 0 else 0
            
            trend = 'increasing' if growth_rate > 5 else 'decreasing' if growth_rate < -5 else 'stable'
        else:
            growth_rate = 0.0
            trend = 'insufficient_data'
        
        return {
            'period_days': days,
            'total_queries': len(recent_metrics),
            'daily_averages': daily_averages,
            'average_queries_per_day': len(recent_metrics) / days,
            'growth_rate': growth_rate,
            'trend': trend
        }
    
    async def get_popular_queries(
        self,
        limit: int = 20,
        days: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get most popular queries
        
        Args:
            limit: Maximum number of queries to return
            days: Number of days to look back
            
        Returns:
            List of popular queries
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Filter metrics
        recent_metrics = [
            m for m in self.query_metrics
            if m['timestamp'] >= cutoff_date and m['success']
        ]
        
        # Count queries
        query_counts = defaultdict(lambda: {
            'count': 0,
            'total_tokens': 0,
            'total_cost': 0.0,
            'average_processing_time_ms': 0,
            'processing_times': []
        })
        
        for m in recent_metrics:
            query_text = m['query_text']
            query_counts[query_text]['count'] += 1
            query_counts[query_text]['total_tokens'] += m['tokens_used']
            query_counts[query_text]['total_cost'] += m['cost']
            query_counts[query_text]['processing_times'].append(m['processing_time_ms'])
        
        # Calculate averages
        for query_data in query_counts.values():
            times = query_data['processing_times']
            query_data['average_processing_time_ms'] = statistics.mean(times) if times else 0
            query_data['average_tokens'] = query_data['total_tokens'] / query_data['count']
            query_data['average_cost'] = query_data['total_cost'] / query_data['count']
            del query_data['processing_times']
        
        # Sort by count
        popular = sorted(
            query_counts.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )[:limit]
        
        return [
            {
                'query': query,
                'count': data['count'],
                'total_tokens': data['total_tokens'],
                'total_cost': data['total_cost'],
                'average_tokens': data['average_tokens'],
                'average_cost': data['average_cost'],
                'average_processing_time_ms': data['average_processing_time_ms']
            }
            for query, data in popular
        ]
    
    async def get_error_analysis(
        self,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Analyze query errors
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Error analysis dictionary
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Filter failed queries
        failed_metrics = [
            m for m in self.query_metrics
            if not m['success'] and m['timestamp'] >= cutoff_date
        ]
        
        if not failed_metrics:
            return {
                'period_days': days,
                'total_errors': 0,
                'error_rate': 0.0,
                'error_types': {},
                'common_errors': []
            }
        
        # Count error types
        error_types = defaultdict(int)
        for m in failed_metrics:
            error = m.get('error', 'unknown')
            error_types[error] += 1
        
        # Common errors
        common_errors = sorted(
            error_types.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        # Calculate error rate
        total_queries = len([
            m for m in self.query_metrics
            if m['timestamp'] >= cutoff_date
        ])
        
        error_rate = len(failed_metrics) / total_queries if total_queries > 0 else 0
        
        return {
            'period_days': days,
            'total_errors': len(failed_metrics),
            'total_queries': total_queries,
            'error_rate': error_rate,
            'error_types': dict(error_types),
            'common_errors': [
                {'error': error, 'count': count}
                for error, count in common_errors
            ]
        }
    
    async def get_cost_analysis(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Analyze query costs
        
        Args:
            start_date: Optional start date
            end_date: Optional end date
            
        Returns:
            Cost analysis dictionary
        """
        # Apply date filters
        metrics = self.query_metrics.copy()
        
        if start_date:
            metrics = [m for m in metrics if m['timestamp'] >= start_date]
        if end_date:
            metrics = [m for m in metrics if m['timestamp'] <= end_date]
        
        if not metrics:
            return {
                'total_cost': 0.0,
                'total_tokens': 0,
                'average_cost_per_query': 0.0,
                'average_cost_per_token': 0.0,
                'cost_by_type': {}
            }
        
        # Calculate costs
        total_cost = sum(m['cost'] for m in metrics)
        total_tokens = sum(m['tokens_used'] for m in metrics)
        
        # Cost by query type
        cost_by_type = defaultdict(float)
        tokens_by_type = defaultdict(int)
        
        for m in metrics:
            cost_by_type[m['query_type']] += m['cost']
            tokens_by_type[m['query_type']] += m['tokens_used']
        
        return {
            'total_cost': total_cost,
            'total_tokens': total_tokens,
            'total_queries': len(metrics),
            'average_cost_per_query': total_cost / len(metrics),
            'average_cost_per_token': total_cost / total_tokens if total_tokens > 0 else 0,
            'cost_by_type': {
                query_type: {
                    'total_cost': cost,
                    'total_tokens': tokens_by_type[query_type],
                    'query_count': sum(
                        1 for m in metrics
                        if m['query_type'] == query_type
                    ),
                    'average_cost': cost / sum(
                        1 for m in metrics
                        if m['query_type'] == query_type
                    ) if any(m['query_type'] == query_type for m in metrics) else 0
                }
                for query_type, cost in cost_by_type.items()
            },
            'date_range': {
                'start': min(m['timestamp'] for m in metrics).isoformat(),
                'end': max(m['timestamp'] for m in metrics).isoformat()
            }
        }
    
    async def cleanup_old_metrics(self, days: int = 90) -> int:
        """
        Clean up old metrics
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of metrics removed
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        original_count = len(self.query_metrics)
        
        # Remove old metrics
        self.query_metrics = [
            m for m in self.query_metrics
            if m['timestamp'] >= cutoff_date
        ]
        
        # Clean up old daily stats
        cutoff_date_key = cutoff_date.strftime('%Y-%m-%d')
        self.daily_stats = {
            date_key: stats
            for date_key, stats in self.daily_stats.items()
            if date_key >= cutoff_date_key
        }
        
        removed_count = original_count - len(self.query_metrics)
        
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} old metrics")
        
        return removed_count
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get current performance metrics
        
        Returns:
            Performance metrics dictionary
        """
        if not self.query_metrics:
            return {
                'total_queries': 0,
                'average_processing_time_ms': 0,
                'p50_processing_time_ms': 0,
                'p95_processing_time_ms': 0,
                'p99_processing_time_ms': 0
            }
        
        processing_times = [m['processing_time_ms'] for m in self.query_metrics]
        
        return {
            'total_queries': len(self.query_metrics),
            'average_processing_time_ms': statistics.mean(processing_times),
            'p50_processing_time_ms': statistics.median(processing_times),
            'p95_processing_time_ms': statistics.quantiles(processing_times, n=20)[18] if len(processing_times) >= 20 else max(processing_times),
            'p99_processing_time_ms': statistics.quantiles(processing_times, n=100)[98] if len(processing_times) >= 100 else max(processing_times)
        }
