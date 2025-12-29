# Email RAG Bot - Developer Implementation Guide

## Overview

This guide provides development teams with clear, actionable steps to implement the Email RAG Bot system. The bot processes emails from multiple sources (Gmail, Outlook, local files), enables intelligent querying via RAG, and generates reports (Excel, PowerPoint, PDF).

**Project Directory:** `d:/App development/Email - RAG`

---

## Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **PostgreSQL 15+**
- **Redis 7+**
- **Docker & Docker Compose**

### Initial Setup

```bash
# Clone/create project structure
cd "d:/App development/Email - RAG"

# Create directory structure
mkdir -p backend frontend docs plans

# Initialize backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Initialize frontend
cd ../frontend
npm install
```

---

## Project Structure

```
d:/App development/Email - RAG/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Core functionality
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utilities
│   ├── tests/
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   └── main.py
│
├── frontend/                   # React + TypeScript frontend
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   ├── stores/
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
│
├── docker-compose.yml          # Local development
├── docs/                      # Documentation
└── plans/                     # Architecture documents
```

---

## Technology Stack

### Backend
- **Framework:** FastAPI
- **Language:** Python 3.11+
- **Database:** PostgreSQL 15+
- **Cache:** Redis 7+
- **Vector DB:** ChromaDB
- **Task Queue:** Celery
- **ORM:** SQLAlchemy
- **Email APIs:** Gmail API, Microsoft Graph API

### Frontend
- **Framework:** React 18+
- **Language:** TypeScript
- **Build Tool:** Vite
- **Styling:** Tailwind CSS
- **Components:** shadcn/ui
- **State:** Zustand
- **Data Fetching:** React Query

---

## Implementation Phases

### Phase 1: Foundation (Week 1-2)

**Objective:** Set up core infrastructure

**Tasks:**

1. **Backend Setup**
   ```bash
   # Create FastAPI application
   cd backend
   mkdir -p app/{api,core,models,services,utils}
   
   # Create main.py
   cat > app/main.py << 'EOF'
   from fastapi import FastAPI
   from fastapi.middleware.cors import CORSMiddleware
   
   app = FastAPI(title="Email RAG Bot API")
   
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["*"],
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   EOF
   ```

2. **Database Setup**
   ```bash
   # Create PostgreSQL database
   createdb email_rag_bot
   
   # Set up Alembic for migrations
   cd backend
   alembic init alembic
   
   # Create initial migration (see Database Schema section)
   alembic revision --autogenerate -m "Initial schema"
   alembic upgrade head
   ```

3. **Redis Setup**
   ```bash
   # Start Redis locally
   docker run -d -p 6379:6379 redis:7-alpine
   ```

4. **ChromaDB Setup**
   ```bash
   # Install ChromaDB
   pip install chromadb
   
   # Initialize ChromaDB client
   # See backend/app/core/vector_db.py
   ```

5. **Docker Compose**
   ```yaml
   # docker-compose.yml
   version: '3.8'
   services:
     postgres:
       image: postgres:15
       environment:
         POSTGRES_DB: email_rag_bot
         POSTGRES_USER: postgres
         POSTGRES_PASSWORD: postgres
       ports:
         - "5432:5432"
       volumes:
         - postgres_data:/var/lib/postgresql/data
     
     redis:
       image: redis:7-alpine
       ports:
         - "6379:6379"
   
   volumes:
     postgres_data:
   ```

**Deliverables:**
- [ ] FastAPI application running on http://localhost:8000
- [ ] PostgreSQL database with initial schema
- [ ] Redis cache running
- [ ] ChromaDB initialized
- [ ] Docker Compose configuration

---

### Phase 2: Email Integration (Week 3-4)

**Objective:** Connect Gmail, Outlook, and local email sources

**Tasks:**

1. **Gmail Integration**
   ```python
   # backend/app/services/email/gmail_service.py
   from google.oauth2.credentials import Credentials
   from google_auth_oauthlib.flow import InstalledAppFlow
   from googleapiclient.discovery import build
   
   class GmailService:
       SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
       
       async def connect(self, auth_code: str, redirect_uri: str):
           flow = InstalledAppFlow.from_client_secrets_file(
               'client_secret.json',
               scopes=self.SCOPES
           )
           flow.fetch_token(code=auth_code)
           credentials = flow.credentials
           
           service = build('gmail', 'v1', credentials=credentials)
           return service
       
       async def fetch_emails(self, service, user_id: str, last_sync: str = None):
           query = f'after:{last_sync}' if last_sync else ''
           results = service.users().messages().list(
               userId='me',
               q=query,
               maxResults=100
           ).execute()
           
           messages = results.get('messages', [])
           return await self._process_messages(messages, user_id)
   ```

2. **Outlook Integration**
   ```python
   # backend/app/services/email/outlook_service.py
   from msal import ConfidentialClientApplication
   
   class OutlookService:
       def __init__(self, client_id: str, client_secret: str):
           self.app = ConfidentialClientApplication(
               client_id=client_id,
               client_credential=client_secret
           )
       
       async def connect(self, auth_code: str):
           result = self.app.acquire_token_by_authorization_code(
               code=auth_code,
               scopes=['https://graph.microsoft.com/Mail.Read']
           )
           return result['access_token']
       
       async def fetch_emails(self, access_token: str, user_id: str):
           headers = {'Authorization': f'Bearer {access_token}'}
           # Fetch emails from Microsoft Graph API
   ```

3. **Local File Parser**
   ```python
   # backend/app/services/email/local_parser.py
   import email
   from email import policy
   from msg_parser import MsgParser
   
   class LocalEmailParser:
       async def parse_eml(self, file_path: str):
           with open(file_path, 'rb') as f:
               msg = email.message_from_binary_file(f, policy=policy.default)
               return self._extract_email_data(msg)
       
       async def parse_msg(self, file_path: str):
           parser = MsgParser()
           msg = parser.parse_msg(file_path)
           return self._extract_email_data(msg)
       
       def _extract_email_data(self, msg):
           return {
               'subject': msg.get('subject', ''),
               'sender': msg.get('from', ''),
               'body': self._extract_body(msg),
               'attachments': self._extract_attachments(msg)
           }
   ```

4. **Email Sync Service**
   ```python
   # backend/app/services/email/sync_service.py
   class EmailSyncService:
       async def sync_emails(self, connection_id: str):
           connection = await self.get_connection(connection_id)
           
           if connection.provider == 'gmail':
               service = await self.gmail_service.connect(connection.access_token)
               emails = await self.gmail_service.fetch_emails(service, connection.user_id)
           elif connection.provider == 'outlook':
               token = await self.outlook_service.connect(connection.access_token)
               emails = await self.outlook_service.fetch_emails(token, connection.user_id)
           
           await self._process_and_store_emails(emails, connection)
           await self._update_sync_status(connection_id)
   ```

**Deliverables:**
- [ ] Gmail OAuth flow working
- [ ] Outlook OAuth flow working
- [ ] Local .eml and .msg file parsing
- [ ] Email sync service with incremental sync
- [ ] Email metadata stored in PostgreSQL
- [ ] Email chunks stored in ChromaDB

---

### Phase 3: RAG Pipeline (Week 5-6)

**Objective:** Implement retrieval-augmented generation

**Tasks:**

1. **Email Preprocessing**
   ```python
   # backend/app/core/email_preprocessor.py
   class EmailPreprocessor:
       def __init__(self):
           self.chunk_size = 500
           self.chunk_overlap = 50
       
       async def process_email(self, email_data: dict):
           # Extract text
           text = self._extract_text(email_data)
           
           # Parse attachments
           attachment_texts = await self._parse_attachments(email_data)
           full_text = text + ' '.join(attachment_texts)
           
           # Chunk content
           chunks = self._chunk_text(full_text)
           
           return chunks
       
       def _chunk_text(self, text: str):
           chunks = []
           start = 0
           while start < len(text):
               end = start + self.chunk_size
               chunk = text[start:end]
               chunks.append(chunk)
               start = end - self.chunk_overlap
           return chunks
   ```

2. **Embedding Generation**
   ```python
   # backend/app/services/embedding_service.py
   from openai import AsyncOpenAI
   
   class EmbeddingService:
       def __init__(self, api_key: str):
           self.client = AsyncOpenAI(api_key=api_key)
           self.model = "text-embedding-3-small"
       
       async def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
           response = await self.client.embeddings.create(
               input=texts,
               model=self.model
           )
           return [item.embedding for item in response.data]
   ```

3. **Vector Database Operations**
   ```python
   # backend/app/core/vector_db.py
   import chromadb
   
   class VectorDBService:
       def __init__(self):
           self.client = chromadb.PersistentClient(path="./data/chromadb")
           self.collection = self.client.get_or_create_collection(
               name="email_embeddings",
               metadata={"hnsw:space": "cosine"}
           )
       
       async def store_embeddings(self, embeddings: list, metadata: list, texts: list):
           self.collection.add(
               embeddings=embeddings,
               metadatas=metadata,
               documents=texts
           )
       
       async def search(self, query_embedding: list, user_id: str, filters: dict = None):
           where_filter = {"user_id": user_id}
           if filters:
               where_filter.update(filters)
           
           results = self.collection.query(
               query_embeddings=[query_embedding],
               n_results=50,
               where=where_filter
           )
           return results
   ```

4. **Retrieval Engine**
   ```python
   # backend/app/services/retrieval_service.py
   class RetrievalService:
       async def retrieve_relevant_emails(
           self, 
           query: str, 
           user_id: str, 
           filters: dict = None
       ):
           # Generate query embedding
           query_embedding = await self.embedding_service.generate_embeddings([query])
           
           # Search vector database
           results = await self.vector_db.search(
               query_embedding[0],
               user_id=user_id,
               filters=filters
           )
           
           # Rerank results
           reranked = await self._rerank_results(query, results)
           
           # Select top-K
           top_k = reranked[:10]
           
           return top_k
       
       async def _rerank_results(self, query: str, results: list):
           # Implement cross-encoder reranking
           return results  # Simplified for now
   ```

**Deliverables:**
- [ ] Email preprocessing with chunking
- [ ] Embedding generation service
- [ ] ChromaDB integration
- [ ] Retrieval engine with filtering
- [ ] Context assembly for LLM

---

### Phase 4: Query Processing (Week 7-8)

**Objective:** Handle user queries and generate responses

**Tasks:**

1. **Query API Endpoints**
   ```python
   # backend/app/api/query.py
   from fastapi import APIRouter, Depends, HTTPException
   
   router = APIRouter(prefix="/api/v1/query", tags=["query"])
   
   @router.post("/")
   async def query_emails(
       request: QueryRequest,
       current_user: User = Depends(get_current_user)
   ):
       # Validate query
       if not request.query:
           raise HTTPException(status_code=400, detail="Query cannot be empty")
       
       # Retrieve relevant emails
       results = await retrieval_service.retrieve_relevant_emails(
           query=request.query,
           user_id=current_user.id,
           filters=request.filters
       )
       
       # Generate response with LLM
       response = await llm_service.generate_response(
           query=request.query,
           context=results
       )
       
       return QueryResponse(
           answer=response.answer,
           emails=response.emails,
           total_found=len(results)
       )
   
   @router.post("/stream")
   async def stream_query(
       request: QueryRequest,
       current_user: User = Depends(get_current_user)
   ):
       async def generate():
           # Stream LLM response
           async for chunk in llm_service.stream_response(request.query, results):
               yield f"data: {chunk}\n\n"
       
       return StreamingResponse(generate(), media_type="text/event-stream")
   ```

2. **LLM Service**
   ```python
   # backend/app/services/llm_service.py
   from openai import AsyncOpenAI
   
   class LLMService:
       def __init__(self, config: LLMConfig):
           self.client = AsyncOpenAI(
               api_key=config.api_key,
               base_url=config.api_endpoint
           )
           self.model = config.model_name
       
       async def generate_response(self, query: str, context: list):
           context_text = "\n\n".join([
               f"Email {i+1}: {chunk['document']}"
               for i, chunk in enumerate(context)
           ])
           
           prompt = f"""
           Based on the following email context, answer the user's query.
           
           Query: {query}
           
           Context:
           {context_text}
           
           Provide a comprehensive answer with email references.
           """
           
           response = await self.client.chat.completions.create(
               model=self.model,
               messages=[{"role": "user", "content": prompt}],
               max_tokens=1000,
               temperature=0.3
           )
           
           return LLMResponse(
               answer=response.choices[0].message.content,
               emails=self._extract_email_references(context)
           )
       
       async def stream_response(self, query: str, context: list):
           async for chunk in self.client.chat.completions.create(
               model=self.model,
               messages=[{"role": "user", "content": query}],
               stream=True
           ):
               if chunk.choices[0].delta.content:
                   yield chunk.choices[0].delta.content
   ```

**Deliverables:**
- [ ] Query API endpoints
- [ ] Streaming query support
- [ ] LLM service with configurable providers
- [ ] Response formatting with email references
- [ ] Query caching in Redis

---

### Phase 5: Document Generation (Week 9-10)

**Objective:** Generate Excel, PowerPoint, and PDF reports

**Tasks:**

1. **Excel Generation**
   ```python
   # backend/app/services/report/excel_service.py
   from openpyxl import Workbook
   from openpyxl.chart import BarChart, Reference
   
   class ExcelReportService:
       async def generate_report(self, data: ReportData):
           wb = Workbook()
           
           # Sheet 1: Email List
           ws1 = wb.active
           ws1.title = "Email List"
           self._add_email_list(ws1, data.emails)
           
           # Sheet 2: Analytics
           ws2 = wb.create_sheet("Analytics")
           self._add_analytics(ws2, data.analytics)
           
           # Sheet 3: Charts
           ws3 = wb.create_sheet("Charts")
           self._add_charts(ws3, data.analytics)
           
           # Save
           file_path = f"./reports/{data.report_id}.xlsx"
           wb.save(file_path)
           return file_path
       
       def _add_email_list(self, ws, emails: list):
           headers = ["Subject", "Sender", "Date", "Folder"]
           ws.append(headers)
           for email in emails:
               ws.append([email.subject, email.sender, email.date, email.folder])
   ```

2. **PowerPoint Generation**
   ```python
   # backend/app/services/report/ppt_service.py
   from pptx import Presentation
   from pptx.util import Inches
   
   class PowerPointReportService:
       async def generate_report(self, data: ReportData):
           prs = Presentation()
           
           # Title slide
           title_slide = prs.slides.add_slide()
           self._add_title(title_slide, data.title)
           
           # Summary slide
           summary_slide = prs.slides.add_slide()
           self._add_summary(summary_slide, data.summary)
           
           # Analytics slides
           for metric in data.analytics:
               slide = prs.slides.add_slide()
               self._add_analytics_slide(slide, metric)
           
           # Save
           file_path = f"./reports/{data.report_id}.pptx"
           prs.save(file_path)
           return file_path
   ```

3. **Report API**
   ```python
   # backend/app/api/reports.py
   @router.post("/excel")
   async def generate_excel(
       request: ExcelReportRequest,
       current_user: User = Depends(get_current_user)
   ):
       # Query email data
       emails = await self._get_report_emails(request.query, current_user.id)
       
       # Generate report
       file_path = await excel_service.generate_report(
           ReportData(
               report_id=str(uuid.uuid4()),
               title=request.title,
               emails=emails
           )
       )
       
       return {"report_id": request.report_id, "file_path": file_path}
   ```

**Deliverables:**
- [ ] Excel report generation with charts
- [ ] PowerPoint report generation
- [ ] PDF report generation
- [ ] Report API endpoints
- [ ] Scheduled reports support
- [ ] Report storage and download

---

### Phase 6: Frontend Development (Week 11-14)

**Objective:** Build React web application

**Tasks:**

1. **Project Setup**
   ```bash
   cd frontend
   npm create vite@latest email-rag-bot -- --template react-ts
   cd email-rag-bot
   npm install @tanstack/react-query zustand @radix-ui/react-* clsx tailwindmerge
   npm install -D tailwindcss postcss autoprefixer
   ```

2. **Component Structure**
   ```typescript
   // src/components/chat/ChatBox.tsx
   import { useQueryStore } from '../stores/queryStore';
   
   export function ChatBox() {
       const { messages, addMessage } = useQueryStore();
       const [input, setInput] = useState('');
       
       const handleSend = async () => {
           if (!input.trim()) return;
           
           addMessage({ role: 'user', content: input });
           setInput('');
           
           // Call API
           const response = await api.query(input);
           addMessage({ role: 'assistant', content: response.answer });
       };
       
       return (
           <div className="flex flex-col h-full">
               <MessageList messages={messages} />
               <div className="mt-auto">
                   <input
                       value={input}
                       onChange={(e) => setInput(e.target.value)}
                       onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                       placeholder="Ask about your emails..."
                       className="w-full p-4 border rounded-lg"
                   />
               </div>
           </div>
       );
   }
   ```

3. **API Client**
   ```typescript
   // src/services/api.ts
   const API_BASE = 'http://localhost:8000/api/v1';
   
   export const api = {
       async query(text: string, filters?: any) {
           const response = await fetch(`${API_BASE}/query`, {
               method: 'POST',
               headers: { 'Content-Type': 'application/json' },
               body: JSON.stringify({ query: text, filters })
           });
           return response.json();
       },
       
       async connectEmail(provider: string, code: string) {
           const response = await fetch(`${API_BASE}/email/connect/${provider}`, {
               method: 'POST',
               headers: { 'Content-Type': 'application/json' },
               body: JSON.stringify({ auth_code: code })
           });
           return response.json();
       }
   };
   ```

4. **State Management**
   ```typescript
   // src/stores/queryStore.ts
   import { create } from 'zustand';
   
   interface QueryState {
       messages: Message[];
       addMessage: (message: Message) => void;
       clearMessages: () => void;
   }
   
   export const useQueryStore = create<QueryState>((set) => ({
       messages: [],
       addMessage: (message) => set((state) => ({
           messages: [...state.messages, message]
       })),
       clearMessages: () => set({ messages: [] })
   }));
   ```

**Deliverables:**
- [ ] React + TypeScript project setup
- [ ] Chat interface with streaming
- [ ] Dashboard with statistics
- [ ] Email management pages
- [ ] Report builder UI
- [ ] Settings and configuration pages
- [ ] Responsive design
- [ ] WebSocket integration

---

### Phase 7: RBAC & Sharing (Week 15-16)

**Objective:** Implement role-based access control and email sharing

**Tasks:**

1. **RBAC Middleware**
   ```python
   # backend/app/core/rbac.py
   from functools import wraps
   
   def require_permission(resource: str, action: str):
       def decorator(func):
           @wraps(func)
           async def wrapper(*args, **kwargs):
               user = kwargs.get('current_user')
               if not user:
                   raise HTTPException(status_code=401, detail="Unauthorized")
               
               # Check user permissions
               has_permission = await rbac_service.check_permission(
                   user.id, f"{resource}:{action}"
               )
               
               if not has_permission:
                   raise HTTPException(
                       status_code=403,
                       detail=f"Missing permission: {resource}:{action}"
                   )
               
               return await func(*args, **kwargs)
           return wrapper
       return decorator
   ```

2. **Email Sharing Service**
   ```python
   # backend/app/services/sharing_service.py
   class EmailSharingService:
       async def share_account(
           self,
           connection_id: str,
           share_with_email: str,
           permission_level: str,
           owner_id: str
       ):
           # Check if owner has permission to share
           can_share = await rbac_service.check_permission(
               owner_id, "email_account:share"
           )
           if not can_share:
               raise HTTPException(403, "Cannot share email account")
           
           # Create share record
           share = EmailConnectionShare(
               connection_id=connection_id,
               owner_user_id=owner_id,
               shared_with_user_id=await self._get_user_id(share_with_email),
               permission_level=permission_level
           )
           
           await db.save(share)
           return share
       
       async def check_access_permission(
           self,
           user_id: str,
           connection_id: str,
           required_action: str
       ):
           share = await self._get_share(connection_id, user_id)
           
           if not share:
               return False  # Not shared with this user
           
           # Check permission level
           permission_map = {
               'READ_ONLY': ['read', 'search'],
               'FULL_ACCESS': ['read', 'search', 'metadata:update'],
               'REPORTS_ONLY': ['read']
           }
           
           allowed_actions = permission_map.get(share.permission_level, [])
           return required_action in allowed_actions
   ```

3. **Sharing API Endpoints**
   ```python
   # backend/app/api/sharing.py
   @router.post("/{connection_id}/share")
   async def share_email_account(
       connection_id: str,
       request: ShareRequest,
       current_user: User = Depends(get_current_user)
   ):
       return await sharing_service.share_account(
           connection_id=connection_id,
           share_with_email=request.share_with_user_email,
           permission_level=request.permission_level,
           owner_id=current_user.id
       )
   
   @router.get("/shared-with-me")
   async def list_shared_accounts(
       current_user: User = Depends(get_current_user)
   ):
       return await sharing_service.get_user_shared_accounts(current_user.id)
   ```

**Deliverables:**
- [ ] RBAC system with roles and permissions
- [ ] Permission checking middleware
- [ ] Email account sharing functionality
- [ ] Permission levels (READ_ONLY, FULL_ACCESS, REPORTS_ONLY)
- [ ] Access logging
- [ ] Sharing API endpoints
- [ ] Frontend sharing UI

---

### Phase 8: Testing & Deployment (Week 17-18)

**Objective:** Test, optimize, and deploy to production

**Tasks:**

1. **Testing**
   ```bash
   # Backend tests
   cd backend
   pytest tests/ -v --cov=app
   
   # Frontend tests
   cd frontend
   npm test
   npm run test:e2e
   ```

2. **Docker Production Build**
   ```dockerfile
   # backend/Dockerfile
   FROM python:3.11-slim
   
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   
   COPY . .
   
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
   ```

3. **Deployment Checklist**
   - [ ] Set up production PostgreSQL
   - [ ] Configure Redis cluster
   - [ ] Deploy ChromaDB cluster
   - [ ] Configure environment variables
   - [ ] Set up SSL/TLS
   - [ ] Configure load balancer
   - [ ] Set up monitoring (Prometheus/Grafana)
   - [ ] Configure logging (ELK stack)
   - [ ] Set up backups

**Deliverables:**
- [ ] Unit tests (80%+ coverage)
- [ ] Integration tests
- [ ] E2E tests
- [ ] Production deployment
- [ ] Monitoring and alerting
- [ ] Documentation

---

## Database Schema

### Core Tables

```sql
-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Email Connections
CREATE TABLE email_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    email_address VARCHAR(255) NOT NULL,
    access_token TEXT,
    refresh_token TEXT,
    last_sync_at TIMESTAMP,
    sync_status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, email_address)
);

-- Emails
CREATE TABLE emails (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    connection_id UUID NOT NULL REFERENCES email_connections(id) ON DELETE CASCADE,
    subject TEXT,
    sender VARCHAR(255),
    sender_email VARCHAR(255),
    received_date TIMESTAMP,
    folder VARCHAR(100),
    has_attachments BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Email Connection Shares
CREATE TABLE email_connection_shares (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL REFERENCES email_connections(id) ON DELETE CASCADE,
    owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    shared_with_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permission_level VARCHAR(50) NOT NULL,
    shared_at TIMESTAMP DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

-- Roles
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Permissions
CREATE TABLE permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resource VARCHAR(100) NOT NULL,
    action VARCHAR(100) NOT NULL,
    UNIQUE(resource, action)
);

-- Role Permissions
CREATE TABLE role_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE
);

-- User Roles
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT NOW()
);

-- LLM Configurations
CREATE TABLE llm_configurations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    api_endpoint TEXT,
    api_key_encrypted TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## API Endpoints Reference

### Authentication
```
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout
```

### Email Management
```
POST   /api/v1/email/connect/{provider}
POST   /api/v1/email/sync
GET    /api/v1/email/status
GET    /api/v1/email/connections
```

### Email Sharing
```
POST   /api/v1/email/{connection_id}/share
GET    /api/v1/email/{connection_id}/shares
PUT    /api/v1/email/shares/{share_id}
DELETE /api/v1/email/shares/{share_id}
GET    /api/v1/email/shared-with-me
```

### Query
```
POST   /api/v1/query
POST   /api/v1/query/stream
GET    /api/v1/query/history
```

### Reports
```
POST   /api/v1/reports/excel
POST   /api/v1/reports/powerpoint
POST   /api/v1/reports/pdf
GET    /api/v1/reports/{report_id}
GET    /api/v1/reports
```

### RBAC (Admin)
```
POST   /api/v1/admin/roles
GET    /api/v1/admin/roles
PUT    /api/v1/admin/roles/{role_id}
DELETE /api/v1/admin/roles/{role_id}
POST   /api/v1/admin/users/{user_id}/roles
GET    /api/v1/admin/users/{user_id}/roles
```

### LLM Configuration
```
GET    /api/v1/llm/config
POST   /api/v1/llm/config
PUT    /api/v1/llm/config
DELETE /api/v1/llm/config/{config_id}
POST   /api/v1/llm/test-connection
```

---

## Environment Variables

### Backend (.env)
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/email_rag_bot

# Redis
REDIS_URL=redis://localhost:6379

# ChromaDB
CHROMADB_PATH=./data/chromadb

# LLM Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://...

# OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
MICROSOFT_CLIENT_ID=...
MICROSOFT_CLIENT_SECRET=...

# JWT
JWT_SECRET=your-secret-key
JWT_EXPIRATION=86400

# App
APP_ENV=development
LOG_LEVEL=INFO
```

### Frontend (.env)
```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws
```

---

## Performance Optimization for Large Mailboxes (100GB+)

### Key Strategies

1. **Distributed ChromaDB**
   - Use 3-5 nodes for 100GB+ mailboxes
   - Each node: 30-40GB vector data
   - Load balance queries across nodes

2. **Hybrid Indexing**
   - Pre-filter with PostgreSQL metadata (80-90% reduction)
   - Vector search on filtered subset
   - Optional reranking for relevance

3. **Multi-Tier Caching**
   - Query cache (Redis, 1hr TTL, 30-40% hit rate)
   - Email metadata cache (Redis, 24hr TTL, 60-70% hit rate)
   - Embedding cache (Redis, 7d TTL, 40-50% hit rate)

4. **Async Processing**
   - Email sync: 10-20 workers, 1000-2000 emails/min
   - Embedding: 5-10 workers, 5000-10000 chunks/min
   - Reports: 3-5 workers

5. **Query Optimization**
   - Apply metadata filters before vector search
   - Use HNSW index with M=16-32
   - Rerank top-50 → top-10

### Hardware Requirements

| Configuration | CPU | RAM | Storage | GPU | Query Latency |
|--------------|-----|-----|----------|------|---------------|
| Minimum | 8 cores | 32GB | 500GB SSD | Optional | 200-500ms |
| Recommended | 16 cores | 64GB | 1TB SSD | A10G | 50-150ms |
| High-Performance | 32 cores | 128GB | 2TB SSD | A100 | 20-50ms |

---

## Development Workflow

### Daily Workflow

1. **Start Services**
   ```bash
   # Terminal 1: Backend
   cd backend
   source venv/bin/activate
   uvicorn app.main:app --reload --port 8000
   
   # Terminal 2: Frontend
   cd frontend
   npm run dev
   ```

2. **Run Tests**
   ```bash
   # Backend
   cd backend
   pytest tests/ -v
   
   # Frontend
   cd frontend
   npm test
   ```

3. **Code Quality**
   ```bash
   # Backend linting
   cd backend
   black app/
   flake8 app/
   mypy app/
   
   # Frontend linting
   cd frontend
   npm run lint
   npm run type-check
   ```

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/email-sync

# Make changes
git add .
git commit -m "feat: implement Gmail sync"

# Push and create PR
git push origin feature/email-sync
```

---

## Troubleshooting

### Common Issues

**1. ChromaDB Slow Queries**
   - Check vector index: `collection.peek()`
   - Rebuild index: `collection.modify(embedding_function=...)`
   - Increase M parameter in HNSW index

**2. Email Sync Failing**
   - Check OAuth tokens are valid
   - Verify API rate limits
   - Check sync service logs

**3. High Memory Usage**
   - Reduce chunk size
   - Limit concurrent embeddings
   - Use streaming for large results

**4. Frontend Build Errors**
   - Clear node_modules: `rm -rf node_modules && npm install`
   - Check TypeScript errors: `npm run type-check`
   - Verify environment variables

---

## Resources

### Documentation
- [Full Architecture](./email-rag-bot-architecture.md)
- [API Documentation](http://localhost:8000/docs) (Swagger UI)
- [ChromaDB Docs](https://docs.trychroma.com/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)

### Key Libraries
- [FastAPI](https://fastapi.tiangolo.com/)
- [LangChain](https://python.langchain.com/)
- [React Query](https://tanstack.com/query/latest)
- [shadcn/ui](https://ui.shadcn.com/)

---

## Next Steps

1. Review this guide and architecture document
2. Set up development environment
3. Start with Phase 1 (Foundation)
4. Follow phases sequentially
5. Regular syncs and code reviews

---

## Questions?

Refer to the full architecture document for detailed specifications:
- [`email-rag-bot-architecture.md`](./email-rag-bot-architecture.md)
