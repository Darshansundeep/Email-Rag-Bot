# Database Optimization Guide

This document provides comprehensive optimization guidelines for all databases used in the Email RAG Bot project.

## Table of Contents

1. [PostgreSQL Optimization](#postgresql-optimization)
2. [Redis Optimization](#redis-optimization)
3. [ChromaDB Optimization](#chromadb-optimization)
4. [Connection Pooling](#connection-pooling)
5. [Monitoring and Maintenance](#monitoring-and-maintenance)

---

## PostgreSQL Optimization

### Memory Configuration

PostgreSQL memory settings are critical for performance. The following configurations are optimized for a production environment with 4-8GB RAM.

```ini
# Memory Settings
shared_buffers = 256MB          # 25% of RAM for dedicated DB server
effective_cache_size = 1GB      # 50-75% of total RAM
work_mem = 4MB                  # Per operation memory
maintenance_work_mem = 64MB     # For maintenance operations
```

**Explanation:**
- `shared_buffers`: Memory used by PostgreSQL for caching data. 25% of RAM is a good starting point.
- `effective_cache_size`: Estimate of how much memory is available for disk caching by the OS and PostgreSQL.
- `work_mem`: Memory used for sorting, hashing, and other operations. Adjust based on query complexity.
- `maintenance_work_mem`: Memory used for VACUUM, CREATE INDEX, etc.

### Connection Settings

```ini
# Connection Settings
max_connections = 200            # Maximum concurrent connections
```

**Note:** Use connection pooling (PgBouncer) to handle more connections efficiently.

### WAL Configuration

```ini
# WAL (Write-Ahead Log) Settings
wal_buffers = 16MB               # WAL buffer size
checkpoint_completion_target = 0.9 # Target for checkpoint completion
```

### Query Optimization

```ini
# Query Planner
default_statistics_target = 100  # Statistics gathering accuracy
random_page_cost = 1.1           # Cost of non-sequentially fetched disk page
effective_io_concurrency = 200   # Number of simultaneous I/O requests
```

### Parallel Query Settings

```ini
# Parallel Query
max_worker_processes = 4          # Maximum number of background processes
max_parallel_workers_per_gather = 2 # Workers per gather node
max_parallel_workers = 4          # Maximum number of parallel workers
```

### Index Optimization

Create appropriate indexes for frequently queried columns:

```sql
-- Email indexes
CREATE INDEX idx_emails_user_id ON emails(user_id);
CREATE INDEX idx_emails_date ON emails(date);
CREATE INDEX idx_emails_subject ON emails(subject);
CREATE INDEX idx_emails_body_search ON emails USING gin(to_tsvector('english', body));

-- Query history indexes
CREATE INDEX idx_query_history_user_id ON query_history(user_id);
CREATE INDEX idx_query_history_created_at ON query_history(created_at);

-- Report indexes
CREATE INDEX idx_reports_user_id ON reports(user_id);
CREATE INDEX idx_reports_created_at ON reports(created_at);
CREATE INDEX idx_reports_type ON reports(type);
```

### Vacuum and Autovacuum Configuration

```ini
# Autovacuum Settings
autovacuum = on
autovacuum_max_workers = 3
autovacuum_naptime = 1min
autovacuum_vacuum_threshold = 50
autovacuum_analyze_threshold = 50
autovacuum_vacuum_scale_factor = 0.2
autovacuum_analyze_scale_factor = 0.1
```

### Monitoring Queries

```sql
-- Check slow queries
SELECT query, mean_exec_time, calls, total_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;

-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;

-- Check table sizes
SELECT schemaname, tablename,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check cache hit ratio
SELECT sum(heap_blks_read) as heap_read,
       sum(heap_blks_hit) as heap_hit,
       sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio
FROM pg_statio_user_tables;
```

---

## Redis Optimization

### Memory Configuration

```ini
# Memory Settings
maxmemory 512mb
maxmemory-policy allkeys-lru
```

**Policies:**
- `allkeys-lru`: Evict least recently used keys from all datasets
- `volatile-lru`: Evict LRU keys with an expire set
- `allkeys-random`: Evict random keys
- `volatile-ttl`: Evict keys with shortest TTL first

### Persistence Configuration

```ini
# RDB Snapshots
save 900 1      # Save after 900 seconds if at least 1 key changed
save 300 10     # Save after 300 seconds if at least 10 keys changed
save 60 10000   # Save after 60 seconds if at least 10000 keys changed

# AOF (Append Only File)
appendonly yes
appendfsync everysec
```

**Recommendation:** Use AOF for better durability, RDB for better performance. For production, use both.

### Connection Settings

```ini
# Connection Settings
maxclients 10000
tcp-keepalive 300
timeout 0
```

### Optimization Best Practices

1. **Use appropriate data structures:**
   - Use Hashes for objects
   - Use Sets for unique collections
   - Use Sorted Sets for rankings
   - Use Lists for queues

2. **Pipeline commands:**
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

3. **Use Lua scripts for complex operations:**
   ```python
   script = """
   local current = redis.call('GET', KEYS[1])
   redis.call('SET', KEYS[1], current + ARGV[1])
   return redis.call('GET', KEYS[1])
   """
   redis.eval(script, 1, 'counter', 1)
   ```

4. **Set TTL on temporary data:**
   ```python
   redis.setex('temp_key', 3600, 'value')  # Expire in 1 hour
   ```

### Monitoring Commands

```bash
# Check memory usage
redis-cli INFO memory

# Check slow log
redis-cli SLOWLOG GET 10

# Check key distribution
redis-cli --bigkeys

# Check client connections
redis-cli CLIENT LIST

# Check persistence info
redis-cli INFO persistence
```

---

## ChromaDB Optimization

### Collection Configuration

```python
# Create optimized collection
collection = client.create_collection(
    name="email_embeddings",
    metadata={"hnsw:space": "cosine", "hnsw:construction_ef": 200},
    hnsw_config={
        "M": 16,              # Number of connections per node (default: 16)
        "ef_construction": 200, # Index building parameter (default: 100)
        "ef_search": 50       # Search parameter (default: 10)
    }
)
```

### HNSW Index Parameters

- **M (16-64)**: Number of bi-directional links for each node. Higher values improve recall but increase memory and build time.
- **ef_construction (100-400)**: Size of dynamic candidate list for construction. Higher values improve index quality.
- **ef_search (10-100)**: Size of dynamic candidate list for search. Higher values improve recall but slow down search.

### Batch Operations

```python
# Batch insert (recommended)
documents = ["doc1", "doc2", ...]
embeddings = [[0.1, 0.2, ...], [0.3, 0.4, ...], ...]
metadatas = [{"id": 1}, {"id": 2}, ...]
ids = ["doc_id_1", "doc_id_2", ...]

collection.add(
    documents=documents,
    embeddings=embeddings,
    metadatas=metadatas,
    ids=ids
)
```

### Query Optimization

```python
# Use n_results to limit results
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=10,
    where={"user_id": "123"}  # Filter by metadata
)
```

### Persistence Configuration

```python
# ChromaDB with persistence
client = chromadb.PersistentClient(path="./data/chromadb")
```

### Monitoring

```python
# Get collection info
collection = client.get_collection("email_embeddings")
print(collection.count())

# Peek at data
collection.peek()
```

---

## Connection Pooling

### PostgreSQL Connection Pooling

Using `asyncpg` with connection pooling:

```python
import asyncpg
from asyncpg import create_pool

# Create connection pool
pool = await create_pool(
    host="localhost",
    port=5432,
    user="postgres",
    password="password",
    database="email_rag_bot",
    min_size=5,
    max_size=20,
    command_timeout=60
)

# Use connection from pool
async with pool.acquire() as connection:
    result = await connection.fetch("SELECT * FROM emails LIMIT 10")
```

### Redis Connection Pooling

```python
import redis
from redis.connection import ConnectionPool

# Create connection pool
pool = ConnectionPool(
    host="localhost",
    port=6379,
    password="password",
    db=0,
    max_connections=50,
    decode_responses=True
)

# Create Redis client with pool
redis_client = redis.Redis(connection_pool=pool)
```

### Connection Pool Best Practices

1. **Set appropriate pool sizes:**
   - PostgreSQL: 5-20 connections per application instance
   - Redis: 10-50 connections per application instance

2. **Use connection timeouts:**
   ```python
   pool = await create_pool(
       ...,
       command_timeout=60,
       max_inactive_connection_lifetime=300
   )
   ```

3. **Monitor pool usage:**
   ```python
   print(f"Pool size: {pool.size}")
   print(f"Available: {pool._available}")
   print(f"In use: {pool._in_use}")
   ```

---

## Monitoring and Maintenance

### PostgreSQL Monitoring

```sql
-- Active queries
SELECT pid, now() - pg_stat_activity.query_start AS duration, query
FROM pg_stat_activity
WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes';

-- Table bloat
SELECT schemaname, tablename,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
       n_dead_tup
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;

-- Long-running transactions
SELECT pid, now() - xact_start AS duration, state, query
FROM pg_stat_activity
WHERE state IN ('idle in transaction', 'active')
ORDER BY duration DESC;
```

### Redis Monitoring

```bash
# Monitor in real-time
redis-cli MONITOR

# Check memory fragmentation
redis-cli INFO memory | grep mem_fragmentation_ratio

# Check command stats
redis-cli INFO commandstats
```

### Maintenance Scripts

#### PostgreSQL Vacuum and Analyze

```bash
#!/bin/bash
# vacuum_and_analyze.sh

psql -U postgres -d email_rag_bot -c "VACUUM ANALYZE;"
```

#### Redis Backup

```bash
#!/bin/bash
# redis_backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
redis-cli BGSAVE
sleep 10
cp /var/lib/redis/dump.rdb /backups/redis_$DATE.rdb
```

### Automated Maintenance

Create a cron job for regular maintenance:

```cron
# Run VACUUM ANALYZE daily at 2 AM
0 2 * * * psql -U postgres -d email_rag_bot -c "VACUUM ANALYZE;" >> /var/log/postgres/maintenance.log 2>&1

# Backup Redis daily at 3 AM
0 3 * * * /scripts/redis_backup.sh >> /var/log/redis/backup.log 2>&1
```

---

## Performance Tuning Checklist

- [ ] Configure PostgreSQL memory settings based on available RAM
- [ ] Set appropriate connection limits
- [ ] Create indexes for frequently queried columns
- [ ] Configure autovacuum settings
- [ ] Set up Redis memory limits and eviction policy
- [ ] Configure Redis persistence (RDB/AOF)
- [ ] Optimize ChromaDB HNSW index parameters
- [ ] Set up connection pooling for all databases
- [ ] Configure monitoring and alerting
- [ ] Set up automated maintenance scripts
- [ ] Regularly review and tune based on performance metrics
