# Email RAG Bot - System Architecture & Implementation Plan

## Project Overview

A comprehensive RAG (Retrieval-Augmented Generation) bot that processes emails from multiple sources (Gmail, Outlook, local files), enables intelligent querying, and generates reports, Excel sheets, and PowerPoint presentations.

---

## System Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        API[API Clients]
        WebUI[Web Application]
    end

    subgraph "API Gateway"
        Gateway[FastAPI Gateway]
        Auth[Authentication]
        RateLimit[Rate Limiting]
    end

    subgraph "Core Services"
        QueryService[Query Processing Service]
        ReportService[Report Generation Service]
        EmailService[Email Sync Service]
    end

    subgraph "RAG Pipeline"
        Embedding[Embedding Model]
        VectorDB[Vector Database]
        Retriever[Retrieval Engine]
        LLM[LLM Service]
        Config[LLM Config Manager]
    end

    subgraph "Email Sources"
        Gmail[Gmail API]
        Outlook[Outlook API]
        Local[Local Files]
    end

    subgraph "Document Generation"
        Excel[Excel Generator]
        PPT[PowerPoint Generator]
        PDF[PDF Reports]
    end

    subgraph "Data Storage"
        PostgreSQL[(PostgreSQL)]
        Redis[(Redis Cache)]
        VectorStore[(ChromaDB)]
    end

    API --> Gateway
    WebUI --> Gateway
    Gateway --> Auth
    Gateway --> RateLimit
    Gateway --> QueryService
    Gateway --> ReportService
    Gateway --> EmailService

    QueryService --> Embedding
    QueryService --> VectorDB
    QueryService --> Retriever
    QueryService --> LLM
    QueryService --> Config
    ReportService --> Config

    EmailService --> Gmail
    EmailService --> Outlook
    EmailService --> Local
    EmailService --> VectorDB
    EmailService --> PostgreSQL

    ReportService --> Excel
    ReportService --> PPT
    ReportService --> PDF
    ReportService --> VectorDB
    ReportService --> LLM

    VectorDB --> VectorStore
    QueryService --> Redis
    ReportService --> Redis
```

### System Architecture (ASCII View)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           EMAIL RAG BOT SYSTEM                              │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ CLIENT LAYER                                                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────────────────────────────────────────────┐  │
│  │ API Clients  │  │              Web Application                         │  │
│  │              │  │  ┌──────────┬──────────┬──────────┬──────────┐      │  │
│  │ - Mobile    │  │  │ Dashboard│   Chat   │  Reports │ Settings  │      │  │
│  │ - Desktop   │  │  └──────────┴──────────┴──────────┴──────────┘      │  │
│  │ - CLI       │  └──────────────────────────────────────────────────────┘  │
│  └──────────────┘                                                            │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ API GATEWAY                                                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────────────┐  │
│  │  FastAPI    │  │ Authentication│  │      Rate Limiting             │  │
│  │   Gateway    │  │   (JWT/OAuth) │  │      (Redis)                  │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
         ┌───────────────────────────┼───────────────────────────┐
         │                           │                           │
         ▼                           ▼                           ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│ Query Service   │    │ Report Service   │    │ Email Service    │
├──────────────────┤    ├──────────────────┤    ├──────────────────┤
│ - Search        │    │ - Excel Gen      │    │ - Gmail Sync     │
│ - Summarize     │    │ - PPT Gen        │    │ - Outlook Sync   │
│ - Analytics     │    │ - PDF Gen        │    │ - Local Files    │
└──────────────────┘    └──────────────────┘    └──────────────────┘
         │                           │                           │
         └───────────────────────────┼───────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ RAG PIPELINE                                                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Embedding   │  │  Vector DB   │  │  Retriever   │  │  LLM Service │  │
│  │   Model      │  │  (ChromaDB)  │  │   Engine     │  │  (Config)    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
         ┌───────────────────────────┼───────────────────────────┐
         │                           │                           │
         ▼                           ▼                           ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  PostgreSQL     │    │     Redis       │    │   ChromaDB      │
│  (Metadata)     │    │   (Cache)       │    │  (Vectors)      │
└──────────────────┘    └──────────────────┘    └──────────────────┘
```

### Data Flow Architecture

```mermaid
sequenceDiagram
    participant User
    participant API
    participant RAG
    participant VectorDB
    participant LLM
    participant EmailSources
    participant DocGen

    User->>API: Query Request
    API->>RAG: Process Query
    RAG->>VectorDB: Semantic Search
    VectorDB-->>RAG: Relevant Emails
    RAG->>LLM: Generate Response
    LLM-->>RAG: Answer
    RAG-->>API: Response
    API-->>User: Query Result

    User->>API: Report Request
    API->>RAG: Analyze Data
    RAG->>VectorDB: Fetch Insights
    RAG->>LLM: Generate Content
    LLM-->>RAG: Structured Data
    RAG->>DocGen: Create Document
    DocGen-->>API: Document File
    API-->>User: Download Link

    Note over EmailSources,VectorDB: Background Sync
    EmailSources->>API: New Emails
    API->>RAG: Process & Index
    RAG->>VectorDB: Store Embeddings
```

### Deployment Architecture

```mermaid
graph TB
    subgraph "Production Environment"
        LB[Load Balancer / Nginx]
        
        subgraph "Backend Cluster"
            API1[API Server 1]
            API2[API Server 2]
            API3[API Server N]
        end
        
        subgraph "Frontend"
            CDN[CDN / Vercel]
            Static[Static Assets]
        end
        
        subgraph "Database Layer"
            PG[(PostgreSQL Primary)]
            PGReplica[(PostgreSQL Replica)]
            Redis[(Redis Cluster)]
            Chroma[(ChromaDB)]
        end
        
        subgraph "Background Workers"
            Worker1[Sync Worker]
            Worker2[Report Worker]
            Worker3[Embedding Worker]
        end
        
        subgraph "Storage"
            S3[Object Storage]
            Reports[Reports Storage]
        end
    end
    
    LB --> API1
    LB --> API2
    LB --> API3
    
    CDN --> Static
    Static --> LB
    
    API1 --> PG
    API2 --> PG
    API3 --> PG
    PG --> PGReplica
    
    API1 --> Redis
    API2 --> Redis
    API3 --> Redis
    
    API1 --> Chroma
    API2 --> Chroma
    API3 --> Chroma
    
    Worker1 --> PG
    Worker2 --> PG
    Worker3 --> PG
    Worker1 --> Chroma
    Worker3 --> Chroma
    
    Worker1 --> S3
    Worker2 --> Reports
    Worker3 --> S3
```

---

## Technology Stack

### Backend Framework
- **FastAPI**: High-performance async API framework
- **Python 3.11+**: Primary development language

### Email Integration
- **Gmail API**: Official Google API client
- **Microsoft Graph API**: Outlook/Exchange integration
- **Email parsers**: `email`, `imaplib`, `msg-parser` for local files

### RAG Components
- **LangChain**: Orchestration framework for RAG
- **Embeddings**: Configurable - OpenAI, Anthropic, HuggingFace, or local models
- **Vector Database**: ChromaDB (self-hosted)
- **LLM**: Configurable provider - OpenAI, Anthropic, Azure OpenAI, or local models via Ollama
- **LLM Config Manager**: Runtime configuration for model endpoints and API keys

### Document Generation
- **Excel**: `openpyxl` or `xlsxwriter`
- **PowerPoint**: `python-pptx`
- **PDF Reports**: `reportlab` or `weasyprint`

### Frontend Stack
- **React 18+**: UI framework
- **TypeScript**: Type-safe development
- **Vite**: Build tool and dev server
- **Tailwind CSS**: Utility-first CSS framework
- **shadcn/ui**: Component library
- **React Query**: Data fetching and caching
- **Zustand**: State management
- **React Router**: Client-side routing

### Data Storage
- **PostgreSQL**: Metadata, user data, email metadata
- **Redis**: Caching, session management, rate limiting
- **ChromaDB**: Vector embeddings storage

### Authentication & Security
- **OAuth 2.0**: Email provider authentication
- **JWT**: API authentication
- **API Keys**: Service authentication

### Infrastructure
- **Docker**: Containerization
- **Docker Compose**: Local development
- **GitHub Actions**: CI/CD

---

## Web Application Architecture

### Frontend Components

```mermaid
graph TB
    subgraph "Frontend Application"
        Router[React Router]
        
        subgraph "Pages"
            Dashboard[Dashboard]
            Chat[Chat Interface]
            EmailManagement[Email Management]
            Reports[Reports Center]
            Settings[Settings]
        end
        
        subgraph "Components"
            ChatBox[Chat Box]
            MessageList[Message List]
            EmailList[Email List]
            ReportBuilder[Report Builder]
            LLMConfig[LLM Config Panel]
        end
        
        subgraph "Services"
            APIClient[API Client]
            AuthClient[Auth Client]
            WebSocket[WebSocket Client]
        end
        
        subgraph "State Management"
            QueryStore[Query Store]
            EmailStore[Email Store]
            UserStore[User Store]
            ConfigStore[Config Store]
        end
    end
    
    Router --> Dashboard
    Router --> Chat
    Router --> EmailManagement
    Router --> Reports
    Router --> Settings
    
    Dashboard --> APIClient
    Chat --> ChatBox
    Chat --> MessageList
    Chat --> WebSocket
    EmailManagement --> EmailList
    Reports --> ReportBuilder
    Settings --> LLMConfig
    
    APIClient --> QueryStore
    APIClient --> EmailStore
    APIClient --> UserStore
    LLMConfig --> ConfigStore
```

### Key UI Features

#### 1. Chat Interface
- Real-time chat with streaming responses
- Message history with context
- Query suggestions and templates
- Rich text formatting for responses
- Email preview cards in chat
- Copy to clipboard functionality
- Export conversation to PDF

#### 2. Dashboard
- Email statistics overview
- Recent queries
- Quick actions
- Sync status indicators
- LLM configuration status
- Storage usage metrics

#### 3. Email Management
- Connected email accounts view
- Sync controls and status
- Email search and filter
- Email detail view
- Attachment preview
- Bulk operations

#### 4. Reports Center
- Report templates gallery
- Custom report builder
- Scheduled reports management
- Report history and downloads
- Preview generated reports
- Share reports via link

#### 5. Settings
- LLM provider configuration
- Email account management
- User preferences
- API key management
- Theme customization
- Notification settings

### Page Structure

```
/src
├── pages/
│   ├── Dashboard.tsx
│   ├── Chat.tsx
│   ├── EmailManagement.tsx
│   ├── Reports.tsx
│   └── Settings.tsx
├── components/
│   ├── chat/
│   │   ├── ChatBox.tsx
│   │   ├── MessageList.tsx
│   │   ├── MessageItem.tsx
│   │   ├── QueryInput.tsx
│   │   └── EmailPreview.tsx
│   ├── email/
│   │   ├── EmailList.tsx
│   │   ├── EmailCard.tsx
│   │   ├── ConnectionCard.tsx
│   │   └── SyncControls.tsx
│   ├── reports/
│   │   ├── ReportBuilder.tsx
│   │   ├── ReportTemplate.tsx
│   │   ├── ReportPreview.tsx
│   │   └── ScheduleDialog.tsx
│   ├── settings/
│   │   ├── LLMConfigPanel.tsx
│   │   ├── EmailAccounts.tsx
│   │   └── Preferences.tsx
│   └── layout/
│       ├── Sidebar.tsx
│       ├── Header.tsx
│       └── Layout.tsx
├── stores/
│   ├── queryStore.ts
│   ├── emailStore.ts
│   ├── userStore.ts
│   └── configStore.ts
├── services/
│   ├── api.ts
│   ├── auth.ts
│   └── websocket.ts
├── hooks/
│   ├── useQuery.ts
│   ├── useEmails.ts
│   └── useReports.ts
└── types/
    ├── api.ts
    ├── email.ts
    └── report.ts
```

### API Client Integration

```typescript
// Example API client structure
class APIClient {
  private baseURL: string;
  
  // Query endpoints
  async query(params: QueryParams): Promise<QueryResponse>;
  async streamQuery(params: QueryParams): AsyncIterable<StreamChunk>;
  
  // Email endpoints
  async connectEmail(provider: string, config: EmailConfig): Promise<Connection>;
  async syncEmails(connectionId: string): Promise<SyncResult>;
  async getEmails(filters: EmailFilters): Promise<Email[]>;
  
  // Report endpoints
  async generateReport(params: ReportParams): Promise<Report>;
  async downloadReport(reportId: string): Promise<Blob>;
  
  // LLM endpoints
  async getLLMConfig(): Promise<LLMConfig>;
  async updateLLMConfig(config: LLMConfig): Promise<LLMConfig>;
  async testLLMConnection(config: LLMConfig): Promise<ConnectionTest>;
}
```

### WebSocket Integration

For real-time updates:
- Email sync progress
- Query streaming responses
- Report generation status
- System notifications

```typescript
// WebSocket event types
type WebSocketEvent =
  | { type: 'query:chunk'; data: StreamChunk }
  | { type: 'query:complete'; data: QueryResponse }
  | { type: 'email:sync_progress'; data: SyncProgress }
  | { type: 'report:status'; data: ReportStatus }
  | { type: 'notification'; data: Notification };
```

### Frontend Architecture (ASCII View)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    WEB APPLICATION STRUCTURE                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ LAYOUT COMPONENTS                                                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────────────────────────────────────────┐    │
│  │   Sidebar    │  │              Main Content Area                   │    │
│  │              │  │  ┌──────────────────────────────────────────┐  │    │
│  │ - Dashboard  │  │  │                                      │  │    │
│  │ - Chat       │  │  │         Page Content                   │  │    │
│  │ - Emails     │  │  │         (Dynamic)                     │  │    │
│  │ - Reports    │  │  │                                      │  │    │
│  │ - Settings   │  │  └──────────────────────────────────────────┘  │    │
│  │              │  └──────────────────────────────────────────────────┘    │
│  └──────────────┘                                                         │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ PAGE COMPONENTS                                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  DASHBOARD:                                                                │
│  ┌──────────────────────────────────────────────────────────────────────┐      │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │      │
│  │  │   Stats  │  │   Stats  │  │   Stats  │  │   Stats  │  │      │
│  │  │   Cards  │  │   Cards  │  │   Cards  │  │   Cards  │  │      │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Recent Activity Chart                       │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Quick Actions                              │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  └──────────────────────────────────────────────────────────────────────┘      │
│                                                                           │
│  CHAT INTERFACE:                                                           │
│  ┌──────────────────────────────────────────────────────────────────────┐      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Message History                             │   │      │
│  │  │  ┌────────────────────────────────────────────────────┐  │   │      │
│  │  │  │ User: Find emails about Q4 budget            │  │   │      │
│  │  │  └────────────────────────────────────────────────────┘  │   │      │
│  │  │  ┌────────────────────────────────────────────────────┐  │   │      │
│  │  │  │ Bot: I found 15 emails...                      │  │   │      │
│  │  │  │      [Email Preview Cards]                     │  │   │      │
│  │  │  └────────────────────────────────────────────────────┘  │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Query Input Box                            │   │      │
│  │  │  [Type your query...                ] [Send]           │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  └──────────────────────────────────────────────────────────────────────┘      │
│                                                                           │
│  EMAIL MANAGEMENT:                                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Search & Filter Bar                       │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Connected Accounts                         │   │      │
│  │  │  [Gmail] [Outlook] [Local] [+ Add Account]           │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  │  ┌────────────────────────────────────────────────────────────┐   │      │
│  │  │              Email List                                 │   │      │
│  │  │  ┌────────────────────────────────────────────────────┐  │   │      │
│  │  │  │ Email Card 1                                     │  │   │      │
│  │  │  └────────────────────────────────────────────────────┘  │   │      │
│  │  │  ┌────────────────────────────────────────────────────┐  │   │      │
│  │  │  │ Email Card 2                                     │  │   │      │
│  │  │  └────────────────────────────────────────────────────┘  │   │      │
│  │  └────────────────────────────────────────────────────────────┘   │      │
│  └──────────────────────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Responsive Design

- Mobile-first approach
- Breakpoints: sm (640px), md (768px), lg (1024px), xl (1280px)
- Touch-friendly interface
- Optimized for tablets and desktops

---

## Core Components

### 1. Email Integration Layer

**Purpose**: Fetch and synchronize emails from multiple sources

**Multi-Email Account Support**:

The system supports connecting multiple email accounts per user:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    MULTI-EMAIL ACCOUNT ARCHITECTURE                        │
└─────────────────────────────────────────────────────────────────────────────────┘

User: john@company.com
    │
    │ 1:N (One user can have multiple email connections)
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ EMAIL CONNECTIONS (email_connections table)                                   │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ Connection 1    │  │ Connection 2    │  │ Connection 3    │  │
│  │                 │  │                 │  │                 │  │
│  │ Provider: Gmail  │  │ Provider: Outlook│  │ Provider: Gmail  │  │
│  │ Email:           │  │ Email:           │  │ Email:           │  │
│  │ john@gmail.com  │  │ john@corp.com   │  │ john@personal.com│  │
│  │ Status: Active   │  │ Status: Active   │  │ Status: Active   │  │
│  │ Last Sync:      │  │ Last Sync:      │  │ Last Sync:      │  │
│  │ 10 mins ago    │  │ 5 mins ago     │  │ 1 hour ago     │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  Emails from    │    │  Emails from    │    │  Emails from    │
│  john@gmail.com │    │  john@corp.com  │    │  john@personal.│
│  (1,250 emails) │    │  (3,500 emails) │    │  com            │
│                 │    │                 │    │  (500 emails)    │
└──────────────────┘    └──────────────────┘    └──────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                                 ▼
                    ┌──────────────────┐
                    │  Unified Search  │
                    │  across all     │
                    │  5,250 emails   │
                    └──────────────────┘
```

**Features**:
- Gmail API integration with OAuth 2.0
- Microsoft Graph API integration
- Local file parsing (.eml, .msg, .pst)
- Incremental sync (only new/changed emails)
- Attachment handling and indexing
- **Multiple email accounts per user**
- **Unified search across all connected accounts**
- **Per-account sync status tracking**

**Email Sync Flow**:

```mermaid
sequenceDiagram
    participant User
    participant SyncService
    participant EmailAPI
    participant Preprocessor
    participant Embedding
    participant VectorDB
    participant DB

    User->>SyncService: Trigger Sync
    SyncService->>EmailAPI: Fetch New Emails
    EmailAPI-->>SyncService: Email Data
    loop For Each Email
        SyncService->>Preprocessor: Process Email
        Preprocessor->>Preprocessor: Extract Text
        Preprocessor->>Preprocessor: Parse Attachments
        Preprocessor->>Preprocessor: Chunk Content
        Preprocessor-->>SyncService: Processed Chunks
        SyncService->>Embedding: Generate Embeddings
        Embedding-->>SyncService: Vectors
        SyncService->>VectorDB: Store Embeddings
        SyncService->>DB: Store Metadata
    end
    SyncService-->>User: Sync Complete
```

**Email Sync Flow (ASCII View)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                      EMAIL SYNCHRONIZATION WORKFLOW                         │
└─────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   Gmail API     │    │  Outlook API    │    │  Local Files    │
│  (OAuth 2.0)    │    │  (Graph API)    │    │  (.eml, .msg)   │
└──────────────────┘    └──────────────────┘    └──────────────────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ EMAIL SYNC SERVICE                                                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 1. FETCH NEW EMAILS                                               │    │
│  │    - Check last_sync timestamp                                     │    │
│  │    - Fetch emails modified since then                              │    │
│  │    - Batch size: 100 emails per request                           │    │
│  │    - Rate limiting: 10 requests/second                            │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                          │
│                                ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 2. PROCESS EACH EMAIL                                             │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ a. Extract Text Content                                  │   │    │
│  │    │    - Parse email body (HTML/Plain text)                  │   │    │
│  │    │    - Extract sender, recipients, subject, dates           │   │    │
│  │    │    - Get labels/folders                                  │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ b. Process Attachments                                   │   │    │
│  │    │    - Download attachment files                           │   │    │
│  │    │    - Extract text from PDF, DOCX, images                 │   │    │
│  │    │    - Store in object storage (S3/local)                 │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ c. Chunk Content                                        │   │    │
│  │    │    - Split into 500-token chunks                         │   │    │
│  │    │    - Overlap: 50 tokens between chunks                   │   │    │
│  │    │    - Preserve metadata with each chunk                   │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                          │
│                                ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 3. GENERATE EMBEDDINGS                                            │    │
│  │    - Batch size: 100 chunks per request                            │    │
│  │    - Model: text-embedding-3-small                                 │    │
│  │    - Output: 1536-dimensional vectors                              │    │
│  │    - Retry on failure: 3 attempts with exponential backoff          │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                          │
│                                ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 4. STORE IN DATABASES                                             │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ PostgreSQL:                                             │   │    │
│  │    │   - Email metadata (subject, sender, dates, etc.)       │   │    │
│  │    │   - Attachment records                                   │   │    │
│  │    │   - Sync status                                          │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ ChromaDB:                                               │   │    │
│  │    │   - Email chunk embeddings                               │   │    │
│  │    │   - Metadata (email_id, chunk_index, sender, date)      │   │    │
│  │    │   - Document text                                        │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  │    ┌────────────────────────────────────────────────────────────┐   │    │
│  │    │ Redis:                                                  │   │    │
│  │    │   - Cache frequently accessed emails                      │   │    │
│  │    │   - Store sync progress                                  │   │    │
│  │    └────────────────────────────────────────────────────────────┘   │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                          │
│                                ▼                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 5. UPDATE SYNC STATUS                                             │    │
│  │    - Update last_sync timestamp                                    │    │
│  │    - Log sync statistics (emails processed, errors, etc.)           │    │
│  │    - Send notification to user                                      │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

**Key Endpoints**:
```
POST /api/v1/email/connect/gmail
POST /api/v1/email/connect/outlook
POST /api/v1/email/upload/local
POST /api/v1/email/sync
GET  /api/v1/email/status
```

### 2. RAG Pipeline

**Purpose**: Process queries and retrieve relevant email content

**RAG Pipeline Flow**:

```mermaid
graph LR
    subgraph "Input"
        Query[User Query]
    end
    
    subgraph "Processing"
        Embed[Query Embedding]
        Search[Vector Search]
        Filter[Metadata Filter]
        Rank[Relevance Ranking]
    end
    
    subgraph "Retrieval"
        TopK[Top-K Results]
        Context[Context Assembly]
    end
    
    subgraph "Generation"
        LLM[LLM Generation]
        Response[Final Response]
    end
    
    Query --> Embed
    Embed --> Search
    Search --> Filter
    Filter --> Rank
    Rank --> TopK
    TopK --> Context
    Context --> LLM
    LLM --> Response
```

**RAG Pipeline Flow (ASCII View)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        RAG QUERY PROCESSING FLOW                             │
└─────────────────────────────────────────────────────────────────────────────────┘

User Query: "Find emails about Q4 budget from John"
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. QUERY EMBEDDING                                                          │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Query Text → Vector Representation [0.12, 0.45, 0.78, ...]       │    │
│    │ Model: text-embedding-3-small (1536 dimensions)                    │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. VECTOR SEARCH                                                            │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Search ChromaDB for similar email chunks                            │    │
│    │ Top-K: 50 chunks with highest similarity scores                      │    │
│    │ Similarity Threshold: > 0.75                                       │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. METADATA FILTERING                                                       │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Filter Results:                                                  │    │
│    │   - Date Range: 2024-01-01 to 2024-12-31                        │    │
│    │   - Sender: john@company.com                                     │    │
│    │   - Folder: inbox                                                │    │
│    │   - Has Attachments: true/false                                   │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. RELEVANCE RANKING                                                        │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Rerank results using:                                             │    │
│    │   - Semantic similarity score                                       │    │
│    │   - Keyword matching score                                         │    │
│    │   - Recency bonus                                                  │    │
│    │   - Sender importance                                              │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 5. CONTEXT ASSEMBLY                                                        │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Select Top-10 most relevant chunks                               │    │
│    │ Assemble into context window (~4000 tokens)                        │    │
│    │ Include conversation history (last 5 exchanges)                     │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 6. LLM GENERATION                                                           │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Prompt:                                                           │    │
│    │   "Based on the following email context, answer the user query:  │    │
│    │    Query: Find emails about Q4 budget from John                    │    │
│    │    Context: [email chunks...]                                     │    │
│    │    Provide a comprehensive answer with email references."             │    │
│    │                                                                   │    │
│    │ Model: GPT-4-turbo                                                │    │
│    │ Max Tokens: 1000                                                  │    │
│    │ Temperature: 0.3                                                  │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 7. RESPONSE FORMATTING                                                      │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Response:                                                         │    │
│    │   "I found 15 emails from John about Q4 budget. Here are the       │    │
│    │    top 5 most relevant:                                           │    │
│    │    1. Q4 Budget Review - Oct 15, 2024 (Score: 0.95)             │    │
│    │    2. Budget Approval - Oct 20, 2024 (Score: 0.92)               │    │
│    │    ..."                                                            │    │
│    │                                                                   │    │
│    │   Metadata:                                                        │    │
│    │   - Total found: 15                                               │    │
│    │   - Processing time: 1.2s                                        │    │
│    │   - Emails: [list with metadata]                                   │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
  Return to User
```

**Components**:

a) **Email Preprocessing**
   - Extract text content from emails
   - Parse attachments (PDF, DOCX, images)
   - Clean and normalize text
   - Chunk content for embedding

b) **Embedding Generation**
   - Generate embeddings for email chunks
   - Store in vector database
   - Update embeddings on email changes

c) **Retrieval Engine**
   - Semantic search with relevance scoring
   - Hybrid search (semantic + keyword)
   - Filtering by date, sender, folder, etc.

d) **Context Assembly**
   - Retrieve top-k relevant chunks
   - Assemble context for LLM
   - Maintain conversation history

**Key Endpoints**:
```
POST /api/v1/query
POST /api/v1/query/stream
POST /api/v1/query/similar-emails
```

### 3. Query Processing Service

**Purpose**: Handle user queries and generate intelligent responses

**Query Processing Flow**:

```mermaid
stateDiagram-v2
    [*] --> ReceiveQuery
    ReceiveQuery --> ValidateQuery
    ValidateQuery --> GenerateEmbedding
    ValidateQuery --> ErrorResponse: Invalid
    
    GenerateEmbedding --> VectorSearch
    VectorSearch --> FilterResults
    FilterResults --> RankResults
    RankResults --> AssembleContext
    
    AssembleContext --> CheckCache
    CheckCache --> CachedResponse: Hit
    CheckCache --> LLMGeneration: Miss
    
    LLMGeneration --> FormatResponse
    CachedResponse --> FormatResponse
    FormatResponse --> CacheResult
    CacheResult --> [*]
    
    ErrorResponse --> [*]
```

**Query Types**:
1. **Search Queries**: Find specific emails
2. **Summary Queries**: Summarize threads/topics
3. **Analytics Queries**: Extract insights and trends
4. **Comparative Queries**: Compare emails/correspondences

**Response Formats**:
- Text answers
- Structured data (JSON)
- Email lists with metadata
- Insights and visualizations

### 4. Report Generation Service

**Purpose**: Generate reports, Excel sheets, and PowerPoint presentations

**Report Generation Flow**:

```mermaid
sequenceDiagram
    participant User
    participant ReportService
    participant RAG
    participant LLM
    participant Generator
    participant Storage

    User->>ReportService: Generate Report Request
    ReportService->>RAG: Query Email Data
    RAG-->>ReportService: Retrieved Data
    ReportService->>LLM: Generate Report Content
    LLM-->>ReportService: Structured Content
    ReportService->>Generator: Create Document
    Generator-->>ReportService: File Path
    ReportService->>Storage: Store Document
    Storage-->>ReportService: Download URL
    ReportService-->>User: Report Ready
```

**Report Generation Flow (ASCII View)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    REPORT GENERATION WORKFLOW                                │
└─────────────────────────────────────────────────────────────────────────────────┘

User Request: Generate Excel report for Q4 email analytics
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. VALIDATE REQUEST                                                        │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Check:                                                           │    │
│    │   - User permissions                                              │    │
│    │   - Report type (Excel/PPT/PDF)                                   │    │
│    │   - Query parameters                                              │    │
│    │   - Output format requirements                                     │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. QUERY EMAIL DATA                                                        │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Execute RAG query:                                               │    │
│    │   - Retrieve emails matching criteria                               │    │
│    │   - Extract relevant data fields                                  │    │
│    │   - Calculate metrics (counts, averages, etc.)                    │    │
│    │   - Group by sender, date, folder, etc.                          │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. GENERATE REPORT CONTENT                                                   │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Use LLM to generate:                                             │    │
│    │   - Executive summary                                              │    │
│    │   - Key insights and trends                                        │    │
│    │   - Recommendations                                               │    │
│    │   - Data visualizations (charts, tables)                          │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. CREATE DOCUMENT                                                         │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ For Excel Report:                                                │    │
│    │   ┌────────────────────────────────────────────────────────────┐   │    │
│    │   │ Sheet 1: Email List                                     │   │    │
│    │   │   - Columns: Subject, Sender, Date, Folder, etc.       │   │    │
│    │   │   - Data: All matching emails                           │   │    │
│    │   └────────────────────────────────────────────────────────────┘   │    │
│    │   ┌────────────────────────────────────────────────────────────┐   │    │
│    │   │ Sheet 2: Analytics                                     │   │    │
│    │   │   - Email count by sender                              │   │    │
│    │   │   - Email count by month                               │   │    │
│    │   │   - Response time statistics                           │   │    │
│    │   │   - Pivot tables                                      │   │    │
│    │   └────────────────────────────────────────────────────────────┘   │    │
│    │   ┌────────────────────────────────────────────────────────────┐   │    │
│    │   │ Sheet 3: Charts                                       │   │    │
│    │   │   - Bar chart: Top senders                              │   │    │
│    │   │   - Line chart: Email volume over time                   │   │    │
│    │   │   - Pie chart: Email distribution by folder              │   │    │
│    │   └────────────────────────────────────────────────────────────┘   │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 5. STORE DOCUMENT                                                           │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ - Save to object storage (S3/local)                              │    │
│    │ - Generate download URL (expires in 24 hours)                      │    │
│    │ - Store metadata in PostgreSQL                                    │    │
│    │   - File path, size, created date                               │    │
│    │   - Report parameters                                            │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 6. NOTIFY USER                                                             │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ - Send WebSocket notification                                       │    │
│    │ - Include:                                                        │    │
│    │   - Report ID                                                     │    │
│    │   - Download URL                                                  │    │
│    │   - File size                                                     │    │
│    │   - Generation time                                                │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
  User downloads report
```

**Features**:

a) **Excel Generation**
   - Email lists with filters
   - Analytics and metrics
   - Pivot tables
   - Charts and graphs
   - Custom templates

b) **PowerPoint Generation**
   - Executive summaries
   - Email thread visualizations
   - Analytics dashboards
   - Timeline presentations
   - Custom branding

c) **PDF Reports**
   - Detailed analysis reports
   - Email summaries
   - Insights and recommendations
   - Printable formats

**Key Endpoints**:
```
POST /api/v1/reports/excel
POST /api/v1/reports/powerpoint
POST /api/v1/reports/pdf
POST /api/v1/reports/schedule
GET  /api/v1/reports/{report_id}
```

### 5. API Gateway

**Purpose**: Central entry point for all API requests

**API Request Flow (ASCII View)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                      API REQUEST PROCESSING FLOW                             │
└─────────────────────────────────────────────────────────────────────────────────┘

Client Request
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. API GATEWAY                                                            │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ - Receive HTTP request                                            │    │
│    │ - Parse headers and body                                         │    │
│    │ - Extract authentication token                                     │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. AUTHENTICATION                                                         │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Validate JWT token:                                              │    │
│    │   - Check signature                                             │    │
│    │   - Verify expiration                                            │    │
│    │   - Extract user context                                         │    │
│    │   - Return user_id and permissions                               │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. RATE LIMITING                                                         │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Check Redis for rate limits:                                     │    │
│    │   - User ID: 100 requests per minute                           │    │
│    │   - IP Address: 200 requests per minute                        │    │
│    │   - API Key: 500 requests per minute                          │    │
│    │   - If exceeded: Return 429 Too Many Requests                 │    │
│    │   - If allowed: Proceed to routing                             │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. REQUEST ROUTING                                                        │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Route to appropriate service:                                     │    │
│    │   /api/v1/query/*      → Query Service                      │    │
│    │   /api/v1/email/*      → Email Service                     │    │
│    │   /api/v1/reports/*    → Report Service                    │    │
│    │   /api/v1/llm/*       → LLM Config Service                 │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 5. SERVICE PROCESSING                                                      │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Execute business logic:                                          │    │
│    │   - Query emails via RAG pipeline                               │    │
│    │   - Sync emails from providers                                  │    │
│    │   - Generate reports                                           │    │
│    │   - Manage LLM configurations                                   │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 6. RESPONSE FORMATTING                                                     │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Format response:                                                 │    │
│    │   - Serialize to JSON                                           │    │
│    │   - Add CORS headers                                            │    │
│    │   - Include metadata (processing time, etc.)                    │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
    │
    ▼
  Return to Client
```

**Features**:
- Request routing
- Authentication (JWT, API keys)
- Rate limiting
- Request validation
- Logging and monitoring
- CORS handling

**API Structure**:
```
/api/v1/
├── auth/
│   ├── login
│   ├── refresh
│   └── logout
├── email/
│   ├── connect/{provider}
│   ├── sync
│   ├── status
│   ├── {connection_id}/share
│   ├── {connection_id}/shares
│   ├── shares/{share_id}
│   ├── shared-with-me
│   └── {connection_id}/access-logs
├── query/
│   ├── search
│   ├── summarize
│   └── analytics
├── reports/
│   ├── excel
│   ├── powerpoint
│   └── pdf
├── admin/
│   ├── users
│   └── settings
└── llm/
    ├── config
    ├── providers
    └── test-connection
```

---

## User Data Access & Permissions

### Multi-User Data Isolation

The system ensures complete data isolation between users:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    USER DATA ISOLATION MODEL                              │
└─────────────────────────────────────────────────────────────────────────────────┘

USER 1: alice@company.com
    │
    │ Has access to:
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Alice's Email Connections                                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ alice@gmail.com  │  │ alice@corp.com  │  │ alice@work.com  │  │
│  │ (2,100 emails) │  │ (1,500 emails) │  │ (3,200 emails) │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                           │
│  Alice can ONLY query and generate reports from HER emails.              │
│  Alice CANNOT access Bob's or Charlie's data.                             │
└─────────────────────────────────────────────────────────────────────────────────┘

USER 2: bob@company.com
    │
    │ Has access to:
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Bob's Email Connections                                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐                             │
│  │ bob@gmail.com   │  │ bob@sales.com  │                             │
│  │ (800 emails)   │  │ (1,200 emails) │                             │
│  └──────────────────┘  └──────────────────┘                             │
│                                                                           │
│  Bob can ONLY query and generate reports from HIS emails.                 │
│  Bob CANNOT access Alice's or Charlie's data.                              │
└─────────────────────────────────────────────────────────────────────────────────┘

USER 3: charlie@company.com
    │
    │ Has access to:
    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Charlie's Email Connections                                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐                                                  │
│  │ charlie@tech.com│                                                  │
│  │ (500 emails)   │                                                  │
│  └──────────────────┘                                                  │
│                                                                           │
│  Charlie can ONLY query and generate reports from HIS emails.             │
│  Charlie CANNOT access Alice's or Bob's data.                             │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Query Scope & Filtering

Users can query across their email accounts with flexible filtering:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    QUERY SCOPE OPTIONS                                     │
└─────────────────────────────────────────────────────────────────────────────────┘

User Query: "Find emails about project budget"

┌─────────────────────────────────────────────────────────────────────────────────┐
│ Option 1: Search ALL connected email accounts                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Search in:                                                             │
│    - alice@gmail.com (2,100 emails)                                    │
│    - alice@corp.com (1,500 emails)                                    │
│    - alice@work.com (3,200 emails)                                    │
│                                                                           │
│  Result: Search across 6,800 emails from all 3 accounts              │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ Option 2: Search SPECIFIC email account                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Search in:                                                             │
│    - alice@corp.com ONLY (1,500 emails)                                │
│                                                                           │
│  Result: Search across 1,500 emails from corporate account only     │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ Option 3: Search with FILTERS                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Search in: All accounts                                                │
│  Filters:                                                                │
│    - Date Range: Last 30 days                                          │
│    - Folder: Inbox only                                                   │
│    - Has Attachments: Yes                                                │
│    - Exclude: Promotions folder                                             │
│                                                                           │
│  Result: Search across filtered subset of all emails               │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Data Access Security Model

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    DATA ACCESS SECURITY MODEL                               │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ API REQUEST                                                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│  1. User sends request with JWT token                                     │
│  2. JWT decoded to extract user_id                                       │
│  3. All queries automatically filter by user_id                              │
│  4. Vector database queries include user_id in metadata filter              │
│  5. PostgreSQL queries use WHERE user_id = ?                           │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ DATABASE QUERIES                                                        │
├─────────────────────────────────────────────────────────────────────────────────┤
│  SELECT * FROM emails WHERE user_id = 'alice-uuid' AND ...               │
│  SELECT * FROM email_connections WHERE user_id = 'alice-uuid'               │
│  SELECT * FROM reports WHERE user_id = 'alice-uuid' AND ...                  │
│                                                                           │
│  Alice's queries NEVER return Bob's or Charlie's data.                     │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ VECTOR DATABASE QUERIES                                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│  collection.query(                                                      │
│    query_embeddings=[...],                                           │
│    where={                                                            │
│      "user_id": "alice-uuid"                                        │
│    }                                                                  │
│  )                                                                    │
│                                                                           │
│  Alice's vector searches ONLY search her email embeddings.                   │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Email Account Sharing & Delegation

The system allows users to share their email accounts with other users with different permission levels:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│              EMAIL ACCOUNT SHARING & DELEGATION MODEL                        │
└─────────────────────────────────────────────────────────────────────────────────┘

SCENARIO: Executive (CEO) shares their email with Assistant and Manager

┌─────────────────────────────────────────────────────────────────────────────────┐
│ OWNER: CEO (ceo@company.com)                                               │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Email Accounts:                                                           │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ ceo@company.com │  │ ceo@personal.com│  │ ceo@board.com  │  │
│  │ (2,500 emails) │  │ (800 emails)   │  │ (150 emails)   │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                           │
│  CEO can share any of these email accounts with other users.             │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         │ Shares access to:
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ SHARED WITH: ASSISTANT (assistant@company.com)                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Permission: READ_ONLY                                                    │
│                                                                           │
│  Assistant can:                                                          │
│    ✓ Query emails from ceo@company.com                                   │
│    ✓ Search and filter emails                                            │
│    ✓ Generate reports from CEO's emails                                 │
│    ✓ View email content and attachments                                 │
│                                                                           │
│  Assistant CANNOT:                                                       │
│    ✗ Delete emails                                                       │
│    ✗ Modify email metadata                                              │
│    ✗ Send emails from CEO's account                                      │
│    ✗ Share account with others                                       │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ SHARED WITH: MANAGER (manager@company.com)                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Permission: FULL_ACCESS                                                  │
│                                                                           │
│  Manager can:                                                            │
│    ✓ Query emails from ceo@company.com                                   │
│    ✓ Search and filter emails                                            │
│    ✓ Generate reports from CEO's emails                                 │
│    ✓ View email content and attachments                                 │
│    ✓ Mark emails as read/unread                                          │
│    ✓ Add labels/folders to emails                                        │
│                                                                           │
│  Manager CANNOT:                                                         │
│    ✗ Delete emails                                                       │
│    ✗ Send emails from CEO's account                                      │
│    ✗ Share account with others                                       │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ SHARED WITH: TEAM LEAD (teamlead@company.com)                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Permission: REPORTS_ONLY                                                 │
│                                                                           │
│  Team Lead can:                                                          │
│    ✓ Query emails from ceo@company.com                                   │
│    ✓ Generate reports from CEO's emails                                 │
│                                                                           │
│  Team Lead CANNOT:                                                        │
│    ✗ View individual email content                                       │
│    ✗ Search emails                                                       │
│    ✗ Access attachments                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Permission Levels

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PERMISSION LEVELS FOR SHARED ACCOUNTS                    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. READ_ONLY                                                               │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ✓ Query emails (search, filter, find)                                      │
│  ✓ View email content                                                       │
│  ✓ View attachments                                                         │
│  ✓ Generate reports                                                         │
│  ✓ View email metadata (sender, date, labels)                               │
│                                                                           │
│  ✗ Cannot modify anything                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. FULL_ACCESS                                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ✓ All READ_ONLY permissions                                                │
│  ✓ Mark emails as read/unread                                               │
│  ✓ Star/unstar emails                                                       │
│  ✓ Add/remove labels                                                        │
│  ✓ Move emails between folders                                              │
│  ✓ Archive emails                                                           │
│                                                                           │
│  ✗ Cannot delete emails                                                    │
│  ✗ Cannot send emails                                                      │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. REPORTS_ONLY                                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ✓ Query emails (aggregated data only)                                      │
│  ✓ Generate reports from email data                                        │
│  ✓ View analytics and metrics                                               │
│                                                                           │
│  ✗ Cannot view individual email content                                    │
│  ✗ Cannot search for specific emails                                       │
│  ✗ Cannot access attachments                                               │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. ADMIN (Owner Only)                                                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ✓ All FULL_ACCESS permissions                                              │
│  ✓ Delete emails                                                            │
│  ✓ Share account with other users                                          │
│  ✓ Revoke access from users                                                │
│  ✓ Modify access permissions                                                │
│  ✓ Disconnect email account                                             │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Sharing Workflow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    EMAIL ACCOUNT SHARING WORKFLOW                          │
└─────────────────────────────────────────────────────────────────────────────────┘

Step 1: Owner initiates sharing
┌─────────────────────────────────────────────────────────────────────────────────┐
│ CEO wants to share ceo@company.com with Assistant                           │
│                                                                           │
│ Request:                                                                 │
│ {                                                                       │
│   "connection_id": "uuid-123",                                         │
│   "share_with_user_email": "assistant@company.com",                    │
│   "permission_level": "READ_ONLY"                                     │
│ }                                                                       │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
Step 2: System validates and creates share record
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Validation:                                                              │
│   ✓ User exists in the system                                            │
│   ✓ Owner has ADMIN permission on the account                           │
│   ✓ Email connection is active                                           │
│   ✓ User doesn't already have access (or update existing)                │
│                                                                           │
│ Create email_connection_shares record                                   │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
Step 3: Notify the recipient
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Send notification to Assistant:                                           │
│   "CEO has shared their ceo@company.com account with you.                │
│    You now have READ_ONLY access to 2,500 emails."                       │
│                                                                           │
│ Assistant can now:                                                        │
│   - Query CEO's emails                                                   │
│   - Generate reports from CEO's data                                     │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
Step 4: Recipient queries shared account
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Assistant's query: "Find emails from John in CEO's inbox"                │
│                                                                           │
│ System processing:                                                         │
│   1. Verify Assistant has READ_ONLY access to ceo@company.com            │
│   2. Filter query results to only show CEO's emails                      │
│   3. Apply READ_ONLY restrictions (no delete, no modify)                 │
│   4. Return results to Assistant                                          │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
Step 5: Owner can manage shares
┌─────────────────────────────────────────────────────────────────────────────────┐
│ CEO can:                                                                  │
│   - View all users with access to their accounts                         │
│   - Change permission levels (e.g., READ_ONLY → FULL_ACCESS)             │
│   - Revoke access from any user                                          │
│   - See access logs (who accessed what and when)                         │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Database Schema for Sharing

```sql
-- Email Connection Shares (manages who has access to which email accounts)
CREATE TABLE email_connection_shares (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL REFERENCES email_connections(id) ON DELETE CASCADE,
    owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    shared_with_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permission_level VARCHAR(50) NOT NULL, -- 'READ_ONLY', 'FULL_ACCESS', 'REPORTS_ONLY'
    shared_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP, -- Optional expiration date
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Ensure unique share records
    UNIQUE(connection_id, shared_with_user_id),
    
    INDEX idx_shares_connection_id (connection_id),
    INDEX idx_shares_shared_with_user (shared_with_user_id),
    INDEX idx_shares_owner_user (owner_user_id)
);

-- Access Logs (track who accessed what shared account)
CREATE TABLE email_access_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL REFERENCES email_connections(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action VARCHAR(100) NOT NULL, -- 'query', 'view_email', 'generate_report', etc.
    action_details JSONB,
    ip_address VARCHAR(45),
    user_agent TEXT,
    timestamp TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_access_logs_connection (connection_id),
    INDEX idx_access_logs_user (user_id),
    INDEX idx_access_logs_timestamp (timestamp)
);
```

### API Endpoints for Sharing

```bash
# Share an email account with another user
POST /api/v1/email/{connection_id}/share
{
  "share_with_user_email": "assistant@company.com",
  "permission_level": "READ_ONLY",
  "expires_at": "2025-12-31T23:59:59Z"  // Optional
}

# List all shares for a specific email connection
GET /api/v1/email/{connection_id}/shares

# Update a share's permission level
PUT /api/v1/email/shares/{share_id}
{
  "permission_level": "FULL_ACCESS"
}

# Revoke access to a shared email account
DELETE /api/v1/email/shares/{share_id}

# List all email accounts shared with current user
GET /api/v1/email/shared-with-me

# View access logs for a shared email account
GET /api/v1/email/{connection_id}/access-logs
```

### Query Processing with Shared Accounts

When a user queries emails from shared accounts:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│            QUERY PROCESSING WITH SHARED ACCOUNTS                           │
└─────────────────────────────────────────────────────────────────────────────────┘

User: assistant@company.com
Query: "Find emails about Q4 budget"

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. IDENTIFY ACCESSIBLE EMAIL ACCOUNTS                                      │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Assistant's own accounts:                                         │    │
│    │   - assistant@company.com (1,200 emails)                         │    │
│    │                                                                   │    │
│    │ Accounts shared with Assistant:                                    │    │
│    │   - ceo@company.com (READ_ONLY, 2,500 emails)                  │    │
│    │   - manager@company.com (REPORTS_ONLY, 800 emails)               │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. APPLY PERMISSION FILTERS                                                │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ For ceo@company.com (READ_ONLY):                                  │    │
│    │   ✓ Can search and view emails                                     │    │
│    │   ✓ Can generate reports                                         │    │
│    │   ✗ Cannot modify metadata                                       │    │
│    │                                                                   │    │
│    │ For manager@company.com (REPORTS_ONLY):                            │    │
│    │   ✓ Can generate reports (aggregated data)                        │    │
│    │   ✗ Cannot view individual emails                               │    │
│    │   ✗ Cannot search specific emails                                │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. EXECUTE QUERY WITH PERMISSION CHECKS                                    │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Query vector database with:                                       │    │
│    │   WHERE user_id IN (assistant_id, ceo_id, manager_id)            │    │
│    │                                                                   │    │
│    │ Apply permission restrictions:                                    │    │
│    │   - For shared accounts, filter based on permission level         │    │
│    │   - Log access to email_access_logs table                       │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. RETURN RESULTS WITH ACCOUNT LABELS                                      │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Results include:                                                  │    │
│    │   - Email content (if READ_ONLY or FULL_ACCESS)                   │    │
│    │   - Account source label (e.g., "CEO's Account")                │    │
│    │   - Permission level indicator                                   │    │
│    │   - Action restrictions (e.g., "View only, no editing")          │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Multi-Tenant Support (Optional)

For enterprise deployments with multiple organizations:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                  MULTI-TENANT ARCHITECTURE (Optional)                     │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ ORGANIZATION A                                                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Org ID: org-001                                                        │
│  Name: Acme Corporation                                                 │
│  Users: alice@acme.com, bob@acme.com, charlie@acme.com             │
│                                                                           │
│  All users in Org A can ONLY access Org A's data.                    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ ORGANIZATION B                                                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Org ID: org-002                                                        │
│  Name: Beta Corporation                                                 │
│  Users: david@beta.com, eve@beta.com                                   │
│                                                                           │
│  All users in Org B can ONLY access Org B's data.                    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ DATABASE ISOLATION                                                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│  All tables include organization_id column:                                    │
│  Queries filter by: WHERE user_id = ? AND organization_id = ?               │
│  Complete data separation between organizations                              │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Database Schema

### PostgreSQL Tables

**Database Schema Visualization**:

```mermaid
erDiagram
    USERS ||--o{ EMAIL_CONNECTIONS : has
    USERS ||--o{ QUERY_HISTORY : creates
    USERS ||--o{ REPORTS : generates
    USERS ||--o{ LLM_CONFIGURATIONS : configures
    
    EMAIL_CONNECTIONS ||--o{ EMAILS : contains
    EMAILS ||--o{ ATTACHMENTS : has
    
    USERS {
        uuid id PK
        varchar email UK
        timestamp created_at
        timestamp updated_at
    }
    
    EMAIL_CONNECTIONS {
        uuid id PK
        uuid user_id FK
        varchar provider
        text access_token
        text refresh_token
        timestamp token_expires_at
        timestamp last_sync_at
        varchar status
        timestamp created_at
    }
    
    EMAILS {
        uuid id PK
        uuid connection_id FK
        varchar external_id
        text subject
        varchar sender
        varchar sender_email
        text[] recipients
        text[] cc
        text[] bcc
        timestamp sent_date
        timestamp received_date
        varchar folder
        boolean has_attachments
        integer attachment_count
        integer size_bytes
        boolean is_read
        boolean is_starred
        text[] labels
        varchar thread_id
        timestamp created_at
        timestamp updated_at
    }
    
    ATTACHMENTS {
        uuid id PK
        uuid email_id FK
        varchar filename
        varchar content_type
        integer size_bytes
        text storage_path
        text extracted_text
        varchar embedding_status
        timestamp created_at
    }
    
    QUERY_HISTORY {
        uuid id PK
        uuid user_id FK
        text query_text
        varchar query_type
        text response_text
        jsonb response_metadata
        integer processing_time_ms
        timestamp created_at
    }
    
    REPORTS {
        uuid id PK
        uuid user_id FK
        varchar report_type
        varchar title
        text description
        jsonb parameters
        text file_path
        integer file_size_bytes
        varchar status
        timestamp created_at
        timestamp completed_at
    }
    
    LLM_CONFIGURATIONS {
        uuid id PK
        uuid user_id FK
        varchar provider
        varchar model_name
        text api_endpoint
        text api_key_encrypted
        varchar embedding_model
        text embedding_endpoint
        text embedding_key_encrypted
        boolean is_default
        jsonb config_metadata
        timestamp created_at
        timestamp updated_at
    }
```

**Database Schema Overview (ASCII View)**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    DATABASE SCHEMA (PostgreSQL)                             │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ USERS                                                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│  id              UUID        PK                                            │
│  email           VARCHAR     UNIQUE, NOT NULL                               │
│  created_at      TIMESTAMP   DEFAULT NOW()                                  │
│  updated_at      TIMESTAMP   DEFAULT NOW()                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         │ 1:N
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ EMAIL_CONNECTIONS                                                          │
├─────────────────────────────────────────────────────────────────────────────────┤
│  id              UUID        PK                                            │
│  user_id         UUID        FK → users.id                                 │
│  provider        VARCHAR     'gmail', 'outlook', 'local'                   │
│  access_token    TEXT                                                       │
│  refresh_token   TEXT                                                       │
│  token_expires_at TIMESTAMP                                                 │
│  last_sync_at    TIMESTAMP                                                 │
│  status          VARCHAR     DEFAULT 'active'                               │
│  created_at      TIMESTAMP   DEFAULT NOW()                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         │ 1:N
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ EMAILS                                                                     │
├─────────────────────────────────────────────────────────────────────────────────┤
│  id              UUID        PK                                            │
│  connection_id   UUID        FK → email_connections.id                     │
│  external_id     VARCHAR     Provider's email ID                            │
│  subject         TEXT                                                       │
│  sender          VARCHAR                                                    │
│  sender_email    VARCHAR                                                    │
│  recipients      TEXT[]                                                     │
│  cc              TEXT[]                                                     │
│  bcc             TEXT[]                                                     │
│  sent_date       TIMESTAMP                                                  │
│  received_date   TIMESTAMP                                                  │
│  folder          VARCHAR                                                    │
│  has_attachments BOOLEAN     DEFAULT FALSE                                 │
│  attachment_count INTEGER     DEFAULT 0                                   │
│  size_bytes      INTEGER                                                    │
│  is_read         BOOLEAN                                                    │
│  is_starred      BOOLEAN                                                    │
│  labels          TEXT[]                                                     │
│  thread_id       VARCHAR                                                    │
│  created_at      TIMESTAMP   DEFAULT NOW()                                  │
│  updated_at      TIMESTAMP   DEFAULT NOW()                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         │ 1:N
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ ATTACHMENTS                                                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│  id              UUID        PK                                            │
│  email_id        UUID        FK → emails.id                                 │
│  filename        VARCHAR                                                    │
│  content_type    VARCHAR                                                    │
│  size_bytes      INTEGER                                                    │
│  storage_path    TEXT                                                       │
│  extracted_text   TEXT                                                       │
│  embedding_status VARCHAR                                                    │
│  created_at      TIMESTAMP   DEFAULT NOW()                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ LLM_CONFIGURATIONS                                                        │
├─────────────────────────────────────────────────────────────────────────────────┤
│  id              UUID        PK                                            │
│  user_id         UUID        FK → users.id                                 │
│  provider        VARCHAR     'openai', 'anthropic', 'azure_openai', 'ollama'│
│  model_name      VARCHAR     NOT NULL                                      │
│  api_endpoint    TEXT                                                       │
│  api_key_encrypted TEXT                                                      │
│  embedding_model VARCHAR                                                    │
│  embedding_endpoint TEXT                                                     │
│  embedding_key_encrypted TEXT                                               │
│  is_default      BOOLEAN     DEFAULT FALSE                                 │
│  config_metadata  JSONB                                                      │
│  created_at      TIMESTAMP   DEFAULT NOW()                                  │
│  updated_at      TIMESTAMP   DEFAULT NOW()                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### SQL Schema

```sql
-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- User Roles (for multi-tenant or admin scenarios)
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    role VARCHAR(50) NOT NULL, -- 'admin', 'user', 'viewer'
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, role)
);

-- Email Connections (supports multiple accounts per user)
CREATE TABLE email_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL, -- 'gmail', 'outlook', 'local'
    email_address VARCHAR(255) NOT NULL, -- The connected email address
    display_name VARCHAR(255), -- Friendly name for the account
    access_token TEXT,
    refresh_token TEXT,
    token_expires_at TIMESTAMP,
    last_sync_at TIMESTAMP,
    sync_status VARCHAR(50) DEFAULT 'active', -- 'active', 'syncing', 'error', 'paused'
    sync_error_message TEXT,
    total_emails INTEGER DEFAULT 0, -- Total emails synced from this account
    last_email_count INTEGER DEFAULT 0, -- Count from last sync
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Ensure user can't connect same email twice
    UNIQUE(user_id, email_address)
);

-- Email Metadata (with user_id for data isolation)
CREATE TABLE emails (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    connection_id UUID NOT NULL REFERENCES email_connections(id) ON DELETE CASCADE,
    external_id VARCHAR(255), -- Provider's email ID
    subject TEXT,
    sender VARCHAR(255),
    sender_email VARCHAR(255),
    recipients TEXT[],
    cc TEXT[],
    bcc TEXT[],
    sent_date TIMESTAMP,
    received_date TIMESTAMP,
    folder VARCHAR(100),
    has_attachments BOOLEAN DEFAULT FALSE,
    attachment_count INTEGER DEFAULT 0,
    size_bytes INTEGER,
    is_read BOOLEAN,
    is_starred BOOLEAN,
    labels TEXT[],
    thread_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Index for fast user queries
    INDEX idx_emails_user_id (user_id),
    INDEX idx_emails_connection_id (connection_id),
    INDEX idx_emails_received_date (received_date)
);

-- Attachments
CREATE TABLE attachments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    email_id UUID NOT NULL REFERENCES emails(id) ON DELETE CASCADE,
    filename VARCHAR(255),
    content_type VARCHAR(100),
    size_bytes INTEGER,
    storage_path TEXT,
    extracted_text TEXT,
    embedding_status VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_attachments_user_id (user_id),
    INDEX idx_attachments_email_id (email_id)
);

-- Query History
CREATE TABLE query_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    query_type VARCHAR(50),
    response_text TEXT,
    response_metadata JSONB,
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Reports
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_type VARCHAR(50), -- 'excel', 'powerpoint', 'pdf'
    title VARCHAR(255),
    description TEXT,
    parameters JSONB,
    file_path TEXT,
    file_size_bytes INTEGER,
    status VARCHAR(50), -- 'pending', 'processing', 'completed', 'failed'
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- LLM Configurations (user-specific)
CREATE TABLE llm_configurations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL, -- 'openai', 'anthropic', 'azure_openai', 'ollama'
    model_name VARCHAR(100) NOT NULL,
    api_endpoint TEXT,
    api_key_encrypted TEXT,
    embedding_model VARCHAR(100),
    embedding_endpoint TEXT,
    embedding_key_encrypted TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    config_metadata JSONB, -- Additional provider-specific settings
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_llm_configs_user_id (user_id)
);

-- User Preferences (for multi-account management)
CREATE TABLE user_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    preference_key VARCHAR(100) NOT NULL,
    preference_value JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(user_id, preference_key)
);
```

### Vector Database Schema (ChromaDB)

```
Collection: email_embeddings
- id: UUID
- embeddings: float[1536] (for OpenAI)
- metadata: {
    email_id: UUID,
    chunk_index: integer,
    sender: string,
    date: string,
    folder: string,
    has_attachments: boolean
  }
- documents: text chunk
```

**ChromaDB Data Structure**:

```
┌─────────────────────────────────────────────────────────────────┐
│                    ChromaDB Collection                          │
│                    email_embeddings                             │
├─────────────────────────────────────────────────────────────────┤
│  ID              │  Embeddings      │  Metadata               │
├─────────────────────────────────────────────────────────────────┤
│  uuid-001        │  [0.1, 0.2, ...] │  {email_id: uuid-123,  │
│                  │                  │   chunk_index: 0,        │
│                  │                  │   sender: "john@...",    │
│                  │                  │   date: "2024-01-15",   │
│                  │                  │   folder: "inbox"}       │
├─────────────────────────────────────────────────────────────────┤
│  uuid-002        │  [0.3, 0.4, ...] │  {email_id: uuid-123,  │
│                  │                  │   chunk_index: 1,        │
│                  │                  │   sender: "john@...",    │
│                  │                  │   date: "2024-01-15",   │
│                  │                  │   folder: "inbox"}       │
├─────────────────────────────────────────────────────────────────┤
│  ...             │  ...             │  ...                    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Role-Based Access Control (RBAC)

### RBAC Overview

The system implements a comprehensive Role-Based Access Control (RBAC) system that manages user permissions at multiple levels:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    RBAC SYSTEM ARCHITECTURE                              │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. SYSTEM ROLES (Platform-wide permissions)                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ SUPER_ADMIN    │  │ ADMIN          │  │ USER           │  │
│  │                │  │                │  │                │  │
│  │ Full access to │  │ Manage users   │  │ Standard user  │  │
│  │ all system     │  │ and settings   │  │ access         │  │
│  │ resources      │  │                │  │                │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                           │
│  ┌──────────────────┐  ┌──────────────────┐                             │
│  │ VIEWER         │  │ GUEST          │                             │
│  │                │  │                │                             │
│  │ Read-only      │  │ Limited access │                             │
│  │ access         │  │ (no queries)   │                             │
│  └──────────────────┘  └──────────────────┘                             │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. RESOURCE PERMISSIONS (Granular access control)                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  EMAIL RESOURCES:                                                        │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ email:read              - View email content                       │    │
│  │ email:search            - Search and query emails                  │    │
│  │ email:export            - Export emails to reports                 │    │
│  │ email:metadata:read    - View email metadata                     │    │
│  │ email:metadata:update  - Update labels, folders, read status      │    │
│  │ email:delete           - Delete emails                           │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  EMAIL ACCOUNT RESOURCES:                                                 │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ email_account:connect   - Connect new email accounts              │    │
│  │ email_account:sync      - Trigger email sync                    │    │
│  │ email_account:disconnect - Disconnect email accounts               │    │
│  │ email_account:share     - Share account with other users         │    │
│  │ email_account:manage    - Manage shared accounts                 │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  REPORT RESOURCES:                                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ report:generate         - Generate reports                         │    │
│  │ report:read             - View reports                            │    │
│  │ report:download         - Download reports                        │    │
│  │ report:delete           - Delete reports                          │    │
│  │ report:schedule         - Schedule automated reports               │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  USER MANAGEMENT RESOURCES:                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ user:create            - Create new users                         │    │
│  │ user:read              - View user profiles                      │    │
│  │ user:update            - Update user profiles                    │    │
│  │ user:delete            - Delete users                            │    │
│  │ user:assign_role      - Assign roles to users                  │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  SYSTEM RESOURCES:                                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ system:settings:read   - View system settings                     │    │
│  │ system:settings:update - Update system settings                    │    │
│  │ system:logs:read      - View system logs                         │    │
│  │ system:metrics:read    - View system metrics                      │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. ROLE-PERMISSION MAPPING                                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│ SUPER_ADMIN:                                                              │
│   ✓ All permissions across all resources                                    │
│                                                                           │
│ ADMIN:                                                                    │
│   ✓ email:*                                                               │
│   ✓ email_account:*                                                        │
│   ✓ report:*                                                               │
│   ✓ user:create, user:read, user:update, user:assign_role                │
│   ✓ system:settings:read, system:logs:read, system:metrics:read           │
│                                                                           │
│ USER:                                                                     │
│   ✓ email:read, email:search, email:export, email:metadata:read,          │
│     email:metadata:update                                                  │
│   ✓ email_account:connect, email_account:sync, email_account:share,         │
│     email_account:manage                                                  │
│   ✓ report:generate, report:read, report:download, report:schedule         │
│   ✓ user:read (own profile only)                                          │
│                                                                           │
│ VIEWER:                                                                   │
│   ✓ email:read, email:search, email:metadata:read                        │
│   ✓ email_account:manage (shared accounts only)                            │
│   ✓ report:read, report:download                                         │
│   ✓ user:read (own profile only)                                          │
│                                                                           │
│ GUEST:                                                                    │
│   ✓ email:read (limited, no search)                                       │
│   ✓ report:read (public reports only)                                      │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### RBAC Database Schema

```sql
-- Roles (defines system-wide roles)
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL, -- 'SUPER_ADMIN', 'ADMIN', 'USER', 'VIEWER', 'GUEST'
    description TEXT,
    is_system_role BOOLEAN DEFAULT FALSE, -- System roles cannot be deleted
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Permissions (defines granular permissions)
CREATE TABLE permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resource VARCHAR(100) NOT NULL, -- 'email', 'email_account', 'report', 'user', 'system'
    action VARCHAR(100) NOT NULL, -- 'read', 'create', 'update', 'delete', 'share', etc.
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(resource, action)
);

-- Role-Permission Mappings (links roles to permissions)
CREATE TABLE role_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(role_id, permission_id),
    INDEX idx_role_permissions_role (role_id)
);

-- User-Role Assignments (assigns roles to users)
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    assigned_by UUID REFERENCES users(id), -- Who assigned this role
    assigned_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP, -- Optional role expiration
    is_active BOOLEAN DEFAULT TRUE,
    
    UNIQUE(user_id, role_id),
    INDEX idx_user_roles_user (user_id),
    INDEX idx_user_roles_role (role_id)
);

-- Custom Roles (organization-specific roles)
CREATE TABLE custom_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID, -- For multi-tenant support
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(organization_id, name)
);

-- Custom Role-Permission Mappings
CREATE TABLE custom_role_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    custom_role_id UUID NOT NULL REFERENCES custom_roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(custom_role_id, permission_id)
);

-- User-Custom Role Assignments
CREATE TABLE user_custom_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    custom_role_id UUID NOT NULL REFERENCES custom_roles(id) ON DELETE CASCADE,
    assigned_by UUID REFERENCES users(id),
    assigned_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    
    UNIQUE(user_id, custom_role_id)
);
```

### RBAC Permission Check Flow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    RBAC PERMISSION CHECK FLOW                             │
└─────────────────────────────────────────────────────────────────────────────────┘

User Request: DELETE /api/v1/email/uuid-123
User: john@company.com

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. EXTRACT USER CONTEXT                                                  │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ From JWT token:                                                │    │
│    │   - user_id: john-uuid                                        │    │
│    │   - organization_id: org-001 (if multi-tenant)                │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. RETRIEVE USER ROLES                                                  │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Query user_roles table:                                         │    │
│    │   SELECT * FROM user_roles                                      │    │
│    │   WHERE user_id = 'john-uuid' AND is_active = TRUE            │    │
│    │                                                                   │    │
│    │ Result:                                                          │    │
│    │   - Role: USER (expires: NULL)                                  │    │
│    │   - Custom Role: SALES_MANAGER (expires: 2025-12-31)         │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. RETRIEVE ROLE PERMISSIONS                                             │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Query role_permissions + custom_role_permissions:               │    │
│    │   SELECT p.resource, p.action                                   │    │
│    │   FROM role_permissions rp                                       │    │
│    │   JOIN permissions p ON rp.permission_id = p.id                │    │
│    │   WHERE rp.role_id IN (user_role_ids)                         │    │
│    │   UNION                                                         │    │
│    │   SELECT p.resource, p.action                                   │    │
│    │   FROM custom_role_permissions crp                                │    │
│    │   JOIN permissions p ON crp.permission_id = p.id                │    │
│    │   WHERE crp.custom_role_id IN (user_custom_role_ids)            │    │
│    │                                                                   │    │
│    │ Result:                                                          │    │
│    │   - email:read                                                   │    │
│    │   - email:search                                                 │    │
│    │   - email:export                                                 │    │
│    │   - email:metadata:update                                         │    │
│    │   - report:generate                                              │    │
│    │   - email_account:share                                          │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. CHECK REQUIRED PERMISSION                                             │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Required: email:delete                                          │    │
│    │                                                                   │    │
│    │ Check if 'email:delete' in user's permissions:                   │    │
│    │   Result: NOT FOUND                                              │    │
│    │                                                                   │    │
│    │ Action: DENY ACCESS                                              │    │
│    │   Status: 403 Forbidden                                         │    │
│    │   Message: "You do not have permission to delete emails"         │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### RBAC API Endpoints

```bash
# Role Management (Admin only)
POST /api/v1/admin/roles
{
  "name": "CONTENT_MANAGER",
  "description": "Can manage email content but not users",
  "permissions": ["email:read", "email:search", "email:metadata:update", "report:generate"]
}

GET /api/v1/admin/roles
GET /api/v1/admin/roles/{role_id}

PUT /api/v1/admin/roles/{role_id}
{
  "description": "Updated description",
  "permissions": ["email:read", "email:search", "email:delete", "report:generate"]
}

DELETE /api/v1/admin/roles/{role_id}

# User Role Assignment (Admin only)
POST /api/v1/admin/users/{user_id}/roles
{
  "role_id": "role-uuid",
  "expires_at": "2025-12-31T23:59:59Z"  // Optional
}

GET /api/v1/admin/users/{user_id}/roles

DELETE /api/v1/admin/users/{user_id}/roles/{role_id}

# Permission Management
GET /api/v1/admin/permissions

# Check current user permissions
GET /api/v1/user/permissions
Response:
{
  "user_id": "john-uuid",
  "roles": ["USER", "SALES_MANAGER"],
  "permissions": [
    "email:read",
    "email:search",
    "email:export",
    "email:metadata:update",
    "report:generate",
    "report:read",
    "email_account:share"
  ]
}

# Check specific permission
GET /api/v1/user/permissions/check?resource=email&action=delete
Response:
{
  "has_permission": false,
  "message": "You do not have permission to delete emails"
}
```

### RBAC Integration with Email Sharing

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│           RBAC + EMAIL SHARING INTEGRATION                                │
└─────────────────────────────────────────────────────────────────────────────────┘

Scenario: USER role wants to share email account

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. CHECK RBAC PERMISSION                                                │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Required: email_account:share                                     │    │
│    │                                                                   │    │
│    │ USER role has: email_account:share ✓                              │    │
│    │                                                                   │    │
│    │ Permission check: PASSED                                           │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. APPLY EMAIL SHARING PERMISSIONS                                       │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Email sharing permissions (READ_ONLY, FULL_ACCESS, etc.) are     │    │
│    │ applied ON TOP of RBAC permissions.                                │    │
│    │                                                                   │    │
│    │ Example:                                                          │    │
│    │   - User has email:delete permission from RBAC                     │    │
│    │   - But accessing shared account with READ_ONLY permission             │    │
│    │   - Result: Cannot delete (sharing permission overrides)           │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. EFFECTIVE PERMISSION CALCULATION                                      │
│    ┌──────────────────────────────────────────────────────────────────────┐    │
│    │ Effective Permission = MIN(RBAC Permission, Sharing Permission)   │    │
│    │                                                                   │    │
│    │ Examples:                                                         │    │
│    │   - RBAC: email:delete + Sharing: FULL_ACCESS                     │    │
│    │     → CAN DELETE (both allow)                                      │    │
│    │                                                                   │    │
│    │   - RBAC: email:delete + Sharing: READ_ONLY                       │    │
│    │     → CANNOT DELETE (sharing restricts)                            │    │
│    │                                                                   │    │
│    │   - RBAC: email:read + Sharing: REPORTS_ONLY                     │    │
│    │     → CANNOT READ (sharing is more restrictive)                    │    │
│    └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### RBAC Best Practices

1. **Principle of Least Privilege**: Grant only necessary permissions
2. **Role Hierarchy**: Use role inheritance where appropriate
3. **Regular Audits**: Review and update role assignments periodically
4. **Permission Caching**: Cache user permissions in Redis for performance
5. **Audit Logging**: Log all permission checks and denials
6. **Role Expiration**: Use temporary role assignments for temporary access
7. **Custom Roles**: Allow organizations to define custom roles for their needs

---

## Security & Authentication

### Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant Client
    participant API
    participant OAuthProvider
    participant DB

    User->>Client: Connect Email
    Client->>API: Initiate OAuth
    API->>OAuthProvider: Request Authorization
    OAuthProvider-->>User: Consent Screen
    User->>OAuthProvider: Grant Access
    OAuthProvider-->>API: Authorization Code
    API->>OAuthProvider: Exchange for Tokens
    OAuthProvider-->>API: Access & Refresh Tokens
    API->>DB: Store Tokens
    API-->>Client: Connection Successful
```

### Security Measures

1. **OAuth 2.0**: Secure email provider authentication
2. **JWT Tokens**: API authentication with expiration
3. **API Keys**: For service-to-service communication
4. **Encryption**: Encrypt stored tokens, API keys, and sensitive data using AES-256
5. **Rate Limiting**: Prevent abuse
6. **Input Validation**: Sanitize all inputs
7. **CORS**: Configure allowed origins
8. **HTTPS**: Enforce secure connections
9. **API Key Management**: Secure storage and rotation of LLM provider API keys

---

## Implementation Phases

### Phase 1: Foundation (Core Infrastructure)
- Set up project structure
- Configure FastAPI application
- Set up PostgreSQL and Redis
- Implement authentication system
- Create API gateway
- Set up Docker environment

### Phase 2: Email Integration
- Implement Gmail API integration
- Implement Outlook API integration
- Implement local file parser
- Create email sync service
- Implement incremental sync
- Handle attachments

### Phase 3: RAG Pipeline
- Implement email preprocessing
- Set up embedding generation
- Configure vector database
- Implement retrieval engine
- Create context assembly
- Integrate LLM for responses

### Phase 4: Query Processing
- Implement search functionality
- Implement summarization
- Implement analytics queries
- Create query history tracking
- Optimize retrieval performance
- Add caching layer

### Phase 5: Document Generation
- Implement Excel generation
- Implement PowerPoint generation
- Implement PDF report generation
- Create report templates
- Add scheduled reports
- Implement document storage

### Phase 6: Frontend Development
- Set up React + TypeScript + Vite project
- Implement authentication flow
- Build chat interface with streaming
- Create dashboard with statistics
- Build email management pages
- Implement report builder UI
- Create settings and configuration pages
- Add responsive design
- Implement WebSocket integration

### Phase 7: API & Integration
- Complete API endpoints
- Add API documentation (OpenAPI/Swagger)
- Implement error handling
- Add logging and monitoring
- Create client SDK examples
- Performance optimization

### Phase 8: Testing & Deployment
- Unit testing (backend & frontend)
- Integration testing
- E2E testing with Playwright
- Load testing
- Security audit
- Deploy to production
- Set up monitoring and alerts
- Create user documentation

---

## API Examples

### Connect Email Account
```bash
POST /api/v1/email/connect/gmail
{
  "redirect_uri": "https://yourapp.com/callback"
}

Response:
{
  "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?...",
  "state": "random_state_string"
}
```

### Query Emails
```bash
POST /api/v1/query
{
  "query": "Find all emails from John about the Q4 budget",
  "filters": {
    "date_range": {
      "start": "2024-01-01",
      "end": "2024-12-31"
    }
  },
  "limit": 10
}

Response:
{
  "answer": "I found 15 emails from John about Q4 budget...",
  "emails": [
    {
      "id": "uuid",
      "subject": "Q4 Budget Review",
      "sender": "john@company.com",
      "date": "2024-10-15T10:30:00Z",
      "summary": "Discusses budget allocation for Q4...",
      "relevance_score": 0.95
    }
  ],
  "total_found": 15
}
```

### Generate Excel Report
```bash
POST /api/v1/reports/excel
{
  "title": "Q4 Email Analytics",
  "query": "All emails from Q4 2024",
  "columns": [
    "subject", "sender", "date", "folder", "has_attachments"
  ],
  "include_charts": true,
  "chart_type": "bar"
}

Response:
{
  "report_id": "uuid",
  "status": "processing",
  "download_url": "/api/v1/reports/uuid/download"
}
```

### Generate PowerPoint
```bash
POST /api/v1/reports/powerpoint
{
  "title": "Executive Summary - Email Trends",
  "slides": [
    {
      "type": "summary",
      "query": "Summary of all project discussions"
    },
    {
      "type": "analytics",
      "metrics": ["email_count", "response_time", "top_senders"]
    },
    {
      "type": "timeline",
      "query": "Project timeline from emails"
    }
  ]
}

Response:
{
  "report_id": "uuid",
  "status": "processing"
}
```

---

## Scalability for Large Mailboxes (100GB+)

### Challenge Overview

Handling large mailboxes (100GB+) with millions of emails requires specialized architecture to maintain query performance and efficiency:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│           LARGE MAILBOX SCALABILITY CHALLENGES                            │
└─────────────────────────────────────────────────────────────────────────────────┘

100GB Mailbox = ~2-5 million emails (avg 20-50KB per email)
  ↓
~10-25 million text chunks (500 tokens per chunk)
  ↓
~15-40 million embeddings (with overlap)
  ↓
~60-120 GB of vector data (1536 dimensions, float32)
```

### Scalability Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    SCALABLE RAG ARCHITECTURE                          │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. DISTRIBUTED VECTOR DATABASE                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ChromaDB Cluster Configuration:                                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ Vector Node 1   │  │ Vector Node 2   │  │ Vector Node 3   │  │
│  │ 30-40 GB       │  │ 30-40 GB       │  │ 30-40 GB       │  │
│  │ 5-8M chunks   │  │ 5-8M chunks   │  │ 5-8M chunks   │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                           │
│  Benefits:                                                               │
│  ✓ Horizontal scaling - add more nodes as data grows                │
│  ✓ Load balancing - distribute queries across nodes                    │
│  ✓ Fault tolerance - node failure doesn't stop system              │
│  ✓ Reduced query latency - parallel search across nodes              │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 2. HYBRID INDEXING STRATEGY                                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Multi-Level Indexing:                                                   │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Level 1: Metadata Index (PostgreSQL)                          │    │
│  │   - Date range filters (b-tree index)                             │    │
│  │   - Sender, recipient, subject (GIN index on text)               │    │
│  │   - Folder, labels (b-tree index)                               │    │
│  │   - Reduces search space by 80-90% before vector search          │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Level 2: Vector Index (ChromaDB)                               │    │
│  │   - HNSW (Hierarchical Navigable Small World) index               │    │
│  │   - Approximate nearest neighbor (ANN) search                      │    │
│  │   - M parameter: 16-32 (balance accuracy vs speed)              │    │
│  │   - ef_search parameter: 50-100 (search candidates)            │    │
│  │   - Query time: 10-50ms for top-100 results                    │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Level 3: Reranking (Optional)                                   │    │
│  │   - Cross-encoder reranking (top-100 → top-10)                │    │
│  │   - Improves relevance by 20-30%                               │    │
│  │   - Adds 50-100ms latency                                       │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 3. INTELLIGENT CACHING LAYER                                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Multi-Tier Caching:                                                      │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Tier 1: Query Cache (Redis)                                  │    │
│  │   - Cache exact query results                                     │    │
│  │   - TTL: 1 hour                                                │    │
│  │   - Hit rate: 30-40%                                           │    │
│  │   - Reduces vector DB load by 30-40%                             │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Tier 2: Email Metadata Cache (Redis)                            │    │
│  │   - Cache frequently accessed emails                              │    │
│  │   - TTL: 24 hours                                               │    │
│  │   - Cache size: 100,000 emails (~5GB)                        │    │
│  │   - Reduces PostgreSQL load by 60-70%                           │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Tier 3: Embedding Cache (Redis)                               │    │
│  │   - Cache frequently used embeddings                             │    │
│  │   - TTL: 7 days                                                │    │
│  │   - Cache size: 1M embeddings (~6GB)                            │    │
│  │   - Reduces embedding generation by 40-50%                       │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. ASYNC PROCESSING & BACKGROUND JOBS                                     │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Background Task Queue (Celery/Redis):                                      │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Queue 1: Email Sync Workers                                   │    │
│  │   - 10-20 workers                                              │    │
│  │   - Process 1000-2000 emails/minute                           │    │
│  │   - Initial sync: 2-5 hours for 100GB                         │    │
│  │   - Incremental sync: 5-10 minutes for daily changes            │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Queue 2: Embedding Generation Workers                         │    │
│  │   - 5-10 workers                                               │    │
│  │   - Process 5000-10000 chunks/minute                            │    │
│  │   - Batch size: 100 chunks per request                           │    │
│  │   - GPU acceleration: 5-10x faster than CPU                     │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ Queue 3: Report Generation Workers                              │    │
│  │   - 3-5 workers                                                │    │
│  │   - Process 10-20 reports/hour                                 │    │
│  │   - Large reports (100GB data): 10-30 minutes                    │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ 5. QUERY OPTIMIZATION TECHNIQUES                                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Smart Query Processing:                                                    │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 1. Query Analysis                                                │    │
│  │   - Detect query type (search, summary, analytics)               │    │
│  │   - Extract filters (date range, sender, folder)                    │    │
│  │   - Estimate result size                                            │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 2. Pre-Filtering (Metadata Index)                              │    │
│  │   - Apply date range filter (90% reduction)                      │    │
│  │   - Apply sender/folder filter (50-80% reduction)                 │    │
│  │   - Result: Search space reduced from 10M to 100K chunks          │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 3. Vector Search (Restricted)                                    │    │
│  │   - Search only in filtered subset                               │    │
│  │   - Top-K: 50-100 results                                       │    │
│  │   - Query time: 10-30ms (vs 200-500ms without filter)       │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 4. Reranking (Optional)                                         │    │
│  │   - Cross-encoder rerank top-50 → top-10                        │    │
│  │   - Improves relevance by 20-30%                                │    │
│  │   - Adds 50-100ms latency                                        │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                │                                         │
│                                ▼                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │ 5. Context Assembly                                               │    │
│  │   - Select top-10 most relevant chunks                           │    │
│  │   - Assemble context window (~4000 tokens)                        │    │
│  │   - Total query time: 100-200ms                                │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Hardware Requirements for 100GB+ Mailboxes

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│              HARDWARE RECOMMENDATIONS (100GB+ Mailboxes)                │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ MINIMUM CONFIGURATION (100GB mailbox, 10K queries/day)                │
├─────────────────────────────────────────────────────────────────────────────────┤
│  CPU: 8 cores (Intel Xeon / AMD EPYC)                               │
│  RAM: 32 GB                                                              │
│  Storage: 500 GB SSD (NVMe preferred)                                  │
│  GPU: Optional (NVIDIA T4 or equivalent)                                  │
│  Network: 1 Gbps                                                          │
│                                                                           │
│  Estimated Query Latency: 200-500ms                                      │
│  Estimated Sync Time: 8-12 hours (initial)                                │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ RECOMMENDED CONFIGURATION (100GB mailbox, 50K queries/day)             │
├─────────────────────────────────────────────────────────────────────────────────┤
│  CPU: 16 cores (Intel Xeon / AMD EPYC)                              │
│  RAM: 64 GB                                                              │
│  Storage: 1 TB SSD (NVMe)                                              │
│  GPU: NVIDIA A10G or equivalent (for embeddings)                         │
│  Network: 10 Gbps                                                         │
│                                                                           │
│  Estimated Query Latency: 50-150ms                                       │
│  Estimated Sync Time: 3-5 hours (initial)                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ HIGH-PERFORMANCE CONFIGURATION (500GB+ mailbox, 100K+ queries/day)    │
├─────────────────────────────────────────────────────────────────────────────────┤
│  CPU: 32 cores (Intel Xeon / AMD EPYC)                              │
│  RAM: 128 GB                                                             │
│  Storage: 2 TB SSD (NVMe, RAID 10)                                    │
│  GPU: NVIDIA A100 or equivalent (for embeddings)                          │
│  Network: 25 Gbps                                                         │
│                                                                           │
│  Estimated Query Latency: 20-50ms                                        │
│  Estimated Sync Time: 1-2 hours (initial)                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Performance Benchmarks

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│              PERFORMANCE BENCHMARKS (100GB Mailbox)                     │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ QUERY PERFORMANCE                                                         │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Simple Search (no filters):                                             │
│   - Latency: 200-500ms                                                 │
│   - Throughput: 10-20 queries/second                                   │
│                                                                           │
│  Search with Date Filter:                                                 │
│   - Latency: 50-150ms                                                  │
│   - Throughput: 30-50 queries/second                                   │
│                                                                           │
│  Search with Multiple Filters (date + sender + folder):                     │
│   - Latency: 20-50ms                                                   │
│   - Throughput: 50-100 queries/second                                  │
│                                                                           │
│  Summary Query (top-10 emails):                                          │
│   - Latency: 100-200ms                                                 │
│   - Throughput: 20-40 queries/second                                   │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ SYNC PERFORMANCE                                                         │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Initial Sync (100GB, 2M emails):                                     │
│   - Time: 3-5 hours (with GPU)                                       │
│   - Throughput: 400-700 emails/minute                                │
│   - Embedding generation: 5000-8000 chunks/minute                     │
│                                                                           │
│  Incremental Sync (daily changes, 1000 emails):                          │
│   - Time: 5-10 minutes                                                 │
│   - Throughput: 100-200 emails/minute                                 │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ REPORT GENERATION PERFORMANCE                                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│  Excel Report (10K emails):                                              │
│   - Time: 30-60 seconds                                                 │
│   - File size: 2-5 MB                                                  │
│                                                                           │
│  PowerPoint Report (50 slides):                                            │
│   - Time: 2-5 minutes                                                   │
│   - File size: 5-10 MB                                                 │
│                                                                           │
│  Large Excel Report (100K emails):                                         │
│   - Time: 5-10 minutes                                                  │
│   - File size: 20-50 MB                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Optimization Strategies for Large Mailboxes

1. **Incremental Indexing**
   - Only index new/changed emails
   - Use email provider's sync tokens
   - Reduce re-indexing by 95%

2. **Smart Chunking**
   - Adaptive chunk sizes based on email length
   - Short emails: 300 tokens
   - Long emails: 700 tokens
   - Reduce chunk count by 20-30%

3. **Vector Index Optimization**
   - Use HNSW index with M=16-32
   - Balance between accuracy and speed
   - Rebuild index weekly for optimal performance

4. **Database Partitioning**
   - Partition emails by date (monthly)
   - Partition vector collections by user
   - Improve query performance by 50-70%

5. **Connection Pooling**
   - PostgreSQL: 20-50 connections
   - Redis: 50-100 connections
   - ChromaDB: 10-20 connections
   - Reduce connection overhead

6. **Query Batching**
   - Batch multiple queries when possible
   - Use async processing
   - Improve throughput by 2-3x

7. **Memory Management**
   - Limit concurrent embeddings to 1000
   - Use streaming for large result sets
   - Implement memory limits per query

---

## Performance Considerations

### Optimization Strategies

### Optimization Strategies

1. **Caching**
   - Cache frequent queries in Redis
   - Cache embeddings for repeated access
   - Cache email metadata

2. **Batch Processing**
   - Process emails in batches during sync
   - Batch embedding generation
   - Batch database writes

3. **Async Operations**
   - Use async I/O for API calls
   - Background job queue for report generation
   - Async email sync

4. **Indexing**
   - Proper database indexes on frequently queried fields
   - Vector database optimization
   - Full-text search indexes

5. **Pagination**
   - Paginate large result sets
   - Cursor-based pagination for efficiency

### Scalability

- Horizontal scaling with load balancers
- Separate read/write database replicas
- Distributed caching with Redis Cluster
- Vector database sharding for large datasets

---

## Monitoring & Logging

### Metrics to Track

- API response times
- Query processing time
- Email sync status
- Vector database query performance
- Report generation time
- Error rates
- User activity

### Logging Strategy

- Structured logging (JSON format)
- Log levels: DEBUG, INFO, WARNING, ERROR
- Request/response logging
- Error stack traces
- User action tracking

---

## Cost Estimates (Optional Reference)

### Infrastructure Costs
- **Development**: Free (local)
- **Production**:
  - Backend hosting: $50-150/month
  - Frontend hosting (Vercel/Netlify): $0-20/month
  - Database (managed PostgreSQL): $15-50/month
  - Redis (managed): $15-30/month
  - Storage: $5-20/month

### API Costs
- **OpenAI GPT-4**: ~$0.03-0.06 per 1K tokens
- **OpenAI Embeddings**: ~$0.0001 per 1K tokens
- **Gmail/Outlook API**: Free tiers available

---

## LLM Configuration Management

The system supports multiple LLM providers with runtime configuration:

### Supported Providers

1. **OpenAI**
   - Models: GPT-4, GPT-4-turbo, GPT-3.5-turbo
   - Embeddings: text-embedding-3-small, text-embedding-3-large
   - Default endpoint: https://api.openai.com/v1

2. **Anthropic**
   - Models: Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Haiku
   - Default endpoint: https://api.anthropic.com

3. **Azure OpenAI**
   - Models: Azure-hosted GPT models
   - Custom endpoint configuration
   - API key management

4. **Ollama (Local Models)**
   - Models: Llama 2, Mistral, Gemma, etc.
   - Default endpoint: http://localhost:11434
   - No API key required

### Configuration API Endpoints

```bash
# List available LLM providers
GET /api/v1/llm/providers

# Get current configuration
GET /api/v1/llm/config

# Update LLM configuration
POST /api/v1/llm/config
{
  "provider": "openai",
  "model_name": "gpt-4-turbo",
  "api_endpoint": "https://api.openai.com/v1",
  "api_key": "sk-...",
  "embedding_model": "text-embedding-3-small",
  "is_default": true
}

# Test LLM connection
POST /api/v1/llm/test-connection
{
  "provider": "openai",
  "api_endpoint": "https://api.openai.com/v1",
  "api_key": "sk-..."
}

# Switch between configured providers
PUT /api/v1/llm/switch/{config_id}

# Delete a configuration
DELETE /api/v1/llm/config/{config_id}
```

### Configuration Storage

- API keys are encrypted using AES-256 before storage
- Each user can have multiple LLM configurations
- One configuration can be marked as default
- Configuration changes are logged for audit purposes

### Runtime Behavior

- The system uses the default configuration for all operations
- Users can specify a different configuration per request
- Fallback logic if the primary provider fails
- Automatic retry with exponential backoff

### Environment Variables (Optional)

For system-wide defaults:
```bash
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://...
OLLAMA_BASE_URL=http://localhost:11434
```

---

## Next Steps

1. Review and approve this architecture plan
2. Set up development environment
3. Begin Phase 1 implementation
4. Iterate through phases based on feedback

---

## Questions for Review

1. What's your expected email volume (number of emails)?
2. Do you have any specific compliance requirements (GDPR, HIPAA)?
3. Should reports be stored indefinitely or with a retention policy?
4. Do you need multi-tenancy support (multiple organizations)?
5. Should the system support scheduled automatic report generation?
6. Any specific design preferences for web UI (dark mode, color scheme)?
