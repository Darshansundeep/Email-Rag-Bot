# Performance Tuning Guide

This document provides comprehensive performance tuning guidelines for the Email RAG Bot project.

## Table of Contents

1. [Load Testing](#load-testing)
2. [Performance Benchmarks](#performance-benchmarks)
3. [Bottleneck Identification](#bottleneck-identification)
4. [Optimization Recommendations](#optimization-recommendations)
5. [Monitoring and Alerting](#monitoring-and-alerting)

---

## Load Testing

### Tools

#### Locust
Locust is a user load testing tool for web applications.

**Installation:**
```bash
pip install locust
```

**Example Test Script:**
```python
from locust import HttpUser, task, between

class EmailRAGBotUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # Login
        self.client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "password"
        })
    
    @task(3)
    def query_emails(self):
        self.client.post("/api/v1/query", json={
            "query": "Find emails about project updates",
            "limit": 10
        })
    
    @task(2)
    def get_dashboard(self):
        self.client.get("/api/v1/dashboard")
    
    @task(1)
    def generate_report(self):
        self.client.post("/api/v1/reports", json={
            "type": "summary",
            "date_range": "last_7_days"
        })
```

**Running Locust:**
```bash
# Web UI mode
locust -f tests/performance/locustfile.py --host=https://api.emailragbot.com

# Headless mode
locust -f tests/performance/locustfile.py --host=https://api.emailragbot.com \
       --headless --users 100 --spawn-rate 10 --run-time 5m
```

#### k6
k6 is a modern load testing tool.

**Installation:**
```bash
# macOS
brew install k6

# Linux
curl https://dl.k6.io/key/gpg.key | sudo gpg --dearmor -o /usr/share/keyrings/k6-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | \
  sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6
```

**Example Test Script:**
```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 100 },  // Ramp up to 100 users
    { duration: '5m', target: 100 },  // Stay at 100 users
    { duration: '2m', target: 200 },  // Ramp up to 200 users
    { duration: '5m', target: 200 },  // Stay at 200 users
    { duration: '2m', target: 0 },    // Ramp down to 0
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests must complete below 500ms
    http_req_failed: ['rate<0.01'],   // Error rate must be less than 1%
  },
};

export default function () {
  // Query endpoint
  let queryRes = http.post('https://api.emailragbot.com/api/v1/query', JSON.stringify({
    query: 'Find emails about project updates',
    limit: 10
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  check(queryRes, {
    'query status is 200': (r) => r.status === 200,
    'query response time < 500ms': (r) => r.timings.duration < 500,
  });

  sleep(1);
}
```

**Running k6:**
```bash
k6 run tests/performance/load-test.js
```

---

## Performance Benchmarks

### Target Performance Metrics

| Metric | Target | Measurement |
|---------|---------|--------------|
| API Response Time (P95) | < 500ms | Request duration |
| API Response Time (P99) | < 1000ms | Request duration |
| Query Latency | < 2s | End-to-end query time |
| Database Query Time | < 100ms | PostgreSQL query duration |
| Cache Hit Rate | > 80% | Redis cache effectiveness |
| Error Rate | < 1% | Failed requests |
| Throughput | > 100 req/s | Requests per second |
| Memory Usage | < 2GB | Backend container |
| CPU Usage | < 70% | Average CPU utilization |

### Benchmark Scenarios

#### 1. Email Query Performance
**Scenario:** User searches for emails using natural language query

**Expected Performance:**
- P50: < 300ms
- P95: < 500ms
- P99: < 1000ms
- Throughput: 50-100 queries/second

**Test Command:**
```bash
locust -f tests/performance/email-query-test.py \
       --host=https://api.emailragbot.com \
       --users 50 --spawn-rate 5 --run-time 10m
```

#### 2. Email Sync Performance
**Scenario:** Sync emails from Gmail/Outlook

**Expected Performance:**
- 100 emails: < 30s
- 1000 emails: < 5 min
- 10000 emails: < 30 min

**Test Command:**
```bash
# Use actual sync endpoint with test account
curl -X POST https://api.emailragbot.com/api/v1/email/sync \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"provider": "gmail"}'
```

#### 3. Report Generation Performance
**Scenario:** Generate PDF/Excel report

**Expected Performance:**
- Summary report: < 5s
- Detailed report: < 15s
- Custom report: < 30s

**Test Command:**
```bash
curl -X POST https://api.emailragbot.com/api/v1/reports \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "type": "detailed",
    "date_range": "last_30_days",
    "format": "pdf"
  }'
```

---

## Bottleneck Identification

### Database Bottlenecks

#### Symptoms
- Slow query logs in PostgreSQL
- High CPU usage on database pod
- Long query times in metrics

#### Diagnosis
```sql
-- Check slow queries
SELECT query, mean_exec_time, calls, total_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;

-- Check table sizes
SELECT schemaname, tablename,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

#### Solutions
1. **Add missing indexes**
2. **Optimize complex queries**
3. **Use connection pooling (PgBouncer)**
4. **Increase shared_buffers**
5. **Enable query caching**

### Redis Bottlenecks

#### Symptoms
- Low cache hit rate
- High memory usage
- Slow GET/SET operations

#### Diagnosis
```bash
# Check memory usage
redis-cli INFO memory | grep used_memory

# Check cache hit ratio
redis-cli INFO stats | grep keyspace_hits

# Check slow log
redis-cli SLOWLOG GET 10
```

#### Solutions
1. **Increase maxmemory**
2. **Adjust eviction policy**
3. **Use pipelining**
4. **Implement multi-level caching**
5. **Monitor key distribution**

### ChromaDB Bottlenecks

#### Symptoms
- Slow vector search
- High memory usage
- Long index build times

#### Diagnosis
```python
# Check collection size
collection = client.get_collection("email_embeddings")
print(f"Count: {collection.count()}")

# Check index parameters
import chromadb
print(collection.metadata)
```

#### Solutions
1. **Optimize HNSW parameters (M, ef_construction, ef_search)**
2. **Use batch operations**
3. **Implement query caching**
4. **Partition large collections**
5. **Use appropriate embedding dimensions**

### API Bottlenecks

#### Symptoms
- High response times
- High CPU usage
- Connection timeouts

#### Diagnosis
```bash
# Check response times
curl -w "@curl-format.txt" -o /dev/null -s https://api.emailragbot.com/api/v1/query

# Check connection pool
kubectl logs -n email-rag-bot deployment/backend | grep "pool"

# Check rate limiting
kubectl logs -n email-rag-bot deployment/backend | grep "rate limit"
```

#### Solutions
1. **Enable response compression**
2. **Implement caching**
3. **Optimize database queries**
4. **Use async operations**
5. **Implement rate limiting**

---

## Optimization Recommendations

### Database Optimization

#### 1. Index Optimization
```sql
-- Create composite indexes for common query patterns
CREATE INDEX idx_emails_user_date ON emails(user_id, date DESC);
CREATE INDEX idx_emails_subject_search ON emails USING gin(to_tsvector('english', subject));
CREATE INDEX idx_emails_body_search ON emails USING gin(to_tsvector('english', body));

-- Create partial indexes for frequently filtered data
CREATE INDEX idx_emails_unread ON emails(user_id) WHERE read = false;
```

#### 2. Query Optimization
```python
# Bad: N+1 query problem
emails = await db.execute("SELECT * FROM emails WHERE user_id = ?", user_id)
for email in emails:
    attachments = await db.execute("SELECT * FROM attachments WHERE email_id = ?", email.id)

# Good: Use JOIN
emails = await db.execute("""
    SELECT e.*, a.id as attachment_id, a.filename
    FROM emails e
    LEFT JOIN attachments a ON e.id = a.email_id
    WHERE e.user_id = ?
""", user_id)
```

#### 3. Connection Pooling
```python
# Use connection pooling
from asyncpg import create_pool

pool = await create_pool(
    min_size=5,
    max_size=20,
    command_timeout=60
)

async with pool.acquire() as conn:
    result = await conn.fetch("SELECT * FROM emails LIMIT 10")
```

### Redis Optimization

#### 1. Data Structure Selection
```python
# Bad: Using string for list
redis.set("user:1:emails", json.dumps(email_ids))

# Good: Using list
for email_id in email_ids:
    redis.lpush(f"user:1:emails", email_id)

# Better: Using sorted set for ranked data
for email_id, score in email_scores:
    redis.zadd(f"user:1:emails", {email_id: score})
```

#### 2. Pipelining
```python
# Bad: Multiple round trips
for key in keys:
    redis.get(key)

# Good: Pipeline
pipe = redis.pipeline()
for key in keys:
    pipe.get(key)
results = pipe.execute()
```

#### 3. Expiration Strategy
```python
# Set TTL on temporary data
redis.setex(f"query:{query_id}", 3600, result)  # 1 hour
redis.setex(f"user:{user_id}:session", 86400, session_data)  # 24 hours
```

### ChromaDB Optimization

#### 1. Batch Operations
```python
# Bad: One by one
for doc in documents:
    collection.add(documents=[doc], embeddings=[embedding], ids=[id])

# Good: Batch
collection.add(
    documents=documents,
    embeddings=embeddings,
    ids=ids
)
```

#### 2. Query Optimization
```python
# Use n_results to limit results
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=10,
    where={"user_id": user_id}  # Filter by metadata
)
```

#### 3. Index Configuration
```python
# Optimize HNSW index for your use case
collection = client.create_collection(
    name="email_embeddings",
    metadata={"hnsw:space": "cosine"},
    hnsw_config={
        "M": 16,              # Increase for better recall
        "ef_construction": 200, # Increase for better index quality
        "ef_search": 50         # Increase for better search accuracy
    }
)
```

### Application Optimization

#### 1. Response Compression
```python
# Already enabled in main.py via GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

#### 2. Caching Strategy
```python
from functools import lru_cache
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend

# Enable caching
FastAPICache.init(RedisBackend(redis_client), prefix="fastapi-cache")

# Cache expensive operations
@cache(expire=300)  # 5 minutes
async def get_email_stats(user_id: str):
    # Expensive query
    return await db.fetch(...)
```

#### 3. Async Operations
```python
# Use async for I/O operations
async def process_emails(emails: List[Email]):
    # Process in parallel
    tasks = [process_email(email) for email in emails]
    await asyncio.gather(*tasks)
```

#### 4. Rate Limiting
```python
# Already configured in main.py
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/v1/query")
@limiter.limit("100/minute")
async def query_emails(request: Request):
    # Query logic
    pass
```

---

## Monitoring and Alerting

### Prometheus Metrics

#### Key Metrics to Monitor

```yaml
# CPU Usage
rate(container_cpu_usage_seconds_total{namespace="email-rag-bot"}[5m]) * 100

# Memory Usage
container_memory_usage_bytes{namespace="email-rag-bot"} / 1024 / 1024 / 1024

# Request Rate
rate(http_requests_total{job="backend"}[5m])

# Response Time
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="backend"}[5m]))

# Error Rate
rate(http_requests_total{job="backend",status=~"5.."}[5m]) / rate(http_requests_total{job="backend"}[5m])

# Database Connections
pg_stat_database_numbackends{datname="email_rag_bot"}

# Cache Hit Rate
redis_keyspace_hits / (redis_keyspace_hits + redis_keyspace_misses)
```

### Grafana Dashboards

Create dashboards for:

1. **API Performance**
   - Request rate
   - Response times (P50, P95, P99)
   - Error rate
   - Active connections

2. **Database Performance**
   - Query duration
   - Connection pool usage
   - Cache hit ratio
   - Table sizes

3. **Redis Performance**
   - Memory usage
   - Hit rate
   - Operations per second
   - Evictions

4. **System Resources**
   - CPU usage
   - Memory usage
   - Disk I/O
   - Network I/O

### Alerting Rules

```yaml
groups:
  - name: email_rag_bot_alerts
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: |
          rate(http_requests_total{job="backend",status=~"5.."}[5m]) 
          / rate(http_requests_total{job="backend"}[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }}% for the last 5 minutes"
      
      # Slow response time
      - alert: SlowResponseTime
        expr: |
          histogram_quantile(0.95, 
            rate(http_request_duration_seconds_bucket{job="backend"}[5m])
          ) > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Slow response time detected"
          description: "P95 response time is {{ $value }}s"
      
      # High CPU usage
      - alert: HighCPUUsage
        expr: |
          rate(container_cpu_usage_seconds_total{namespace="email-rag-bot"}[5m]) * 100 > 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage detected"
          description: "CPU usage is {{ $value }}%"
      
      # High memory usage
      - alert: HighMemoryUsage
        expr: |
          container_memory_usage_bytes{namespace="email-rag-bot"} 
          / container_spec_memory_limit_bytes{namespace="email-rag-bot"} > 0.9
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage detected"
          description: "Memory usage is {{ $value }}%"
      
      # Database connection pool exhausted
      - alert: DatabaseConnectionPoolExhausted
        expr: |
          pg_stat_database_numbackends{datname="email_rag_bot"} > 180
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Database connection pool nearly exhausted"
          description: "{{ $value }} connections in use"
      
      # Low cache hit rate
      - alert: LowCacheHitRate
        expr: |
          redis_keyspace_hits / (redis_keyspace_hits + redis_keyspace_misses) < 0.7
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Low Redis cache hit rate"
          description: "Cache hit rate is {{ $value }}%"
```

---

## Performance Tuning Checklist

- [ ] Run load tests with Locust/k6
- [ ] Establish baseline performance metrics
- [ ] Identify bottlenecks using monitoring tools
- [ ] Optimize database queries and indexes
- [ ] Tune Redis memory and eviction policy
- [ ] Optimize ChromaDB HNSW parameters
- [ ] Enable response compression
- [ ] Implement caching strategy
- [ ] Configure rate limiting
- [ ] Set up Prometheus metrics collection
- [ ] Create Grafana dashboards
- [ ] Configure alerting rules
- [ ] Document performance benchmarks
- [ ] Regularly review and tune based on metrics
