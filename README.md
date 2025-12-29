# Email RAG Bot

A comprehensive RAG (Retrieval-Augmented Generation) bot that processes emails from multiple sources (Gmail, Outlook, local files), enables intelligent querying, and generates reports, Excel sheets, and PowerPoint presentations.

## Phase 1 Status: Foundation Complete ✅

Phase 1 foundation has been successfully implemented with the following components:

### ✅ Completed Tasks

1. **Project Structure Initialized**
   - Backend: `app/{api,core,models,services,utils}`
   - Frontend: `src/{pages,components,services,stores,types}`
   - Docs and plans directories

2. **FastAPI Application Set Up**
   - Main FastAPI app with CORS middleware
   - Lifespan management for startup/shutdown
   - Health check endpoints
   - Configuration management

3. **PostgreSQL Database**
   - Database models defined (User, EmailConnection, Email, Attachment, QueryHistory, Report, LLMConfiguration)
   - SQLAlchemy async engine configured
   - Database session management

4. **Redis Cache**
   - Redis client wrapper implemented
   - Cache utility class with get/set/delete/increment operations
   - Connection pooling configured

5. **ChromaDB Initialized**
   - Vector database client wrapper
   - Collection for email embeddings
   - CRUD operations for embeddings

6. **Docker Compose Configuration**
   - PostgreSQL service
   - Redis service
   - Backend API service
   - Volume management
   - Health checks

7. **CI/CD Pipeline**
   - GitHub Actions workflow
   - Automated testing
   - Docker image building
   - Deployment automation

8. **Initial Database Migrations**
   - Alembic configured
   - Initial schema migration
   - All tables created with proper indexes

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

### Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## Access Points

- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Frontend**: http://localhost:3000
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## Project Structure

```
.
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Core functionality (config, db, redis, vector_db)
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utilities
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/                   # React + TypeScript frontend
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   ├── stores/
│   │   └── types/
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
├── docker-compose.yml          # Local development
├── .github/workflows/         # CI/CD
├── docs/                    # Documentation
└── plans/                   # Architecture documents
```

## Next Steps (Phase 2)

The following features will be implemented in Phase 2:

1. Gmail OAuth flow and API integration
2. Outlook OAuth flow and Graph API integration
3. Local email file parsing (.eml, .msg)
4. Email sync service with incremental sync
5. Attachment handling and indexing

## Documentation

- [Architecture Document](./plans/email-rag-bot-architecture.md)
- [Implementation Guide](./plans/developer-implementation-guide.md)
- [Management Plan](./plans/development-management-plan.md)

## License

MIT
