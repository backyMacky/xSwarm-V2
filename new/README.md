# AI Business Analyzer Pro - Volibear edition

<div align="center">
  <img src="https://img.shields.io/badge/Status-Pro-blue?style=for-the-badge" alt="Status: Pro">
  <img src="https://img.shields.io/badge/Python-3.9+-blue?style=for-the-badge&logo=python" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Framework-Flask-green?style=for-the-badge&logo=flask" alt="Framework: Flask">
  <img src="https://img.shields.io/badge/AI-OpenAI_GPT-purple?style=for-the-badge&logo=openai" alt="AI: OpenAI GPT">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License: MIT">
  <img src="https://img.shields.io/badge/Vector_DB-Weaviate_|_Airweave-orange?style=for-the-badge" alt="Vector DB: Weaviate | Airweave">
</div>

<div align="center">
  <h3>A comprehensive business analysis platform powered by AI agent collaboration</h3>
</div>

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Core Components](#-core-components)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Agent System](#-agent-system)
- [Vector Database Connectors](#-vector-database-connectors)
- [User Interface](#-user-interface)
- [API Documentation](#-api-documentation)
- [Documentation](#-documentation)
- [Contributing](#-contributing)
- [License](#-license)
- [Utility Modules](#-utility-modules)

## 🔍 Overview

AI Business Analyzer Pro is a sophisticated platform that leverages multiple AI agents to provide comprehensive business analysis, strategic insights, and recommendations. The system orchestrates collaborative agent workflows to analyze business opportunities, market conditions, financial viability, risks, and implementation strategies.

The platform combines web scraping, financial data analysis, OpenAI's GPT models, and a customizable agent framework to deliver detailed reports and actionable insights.

## ✨ Features

- **Multi-Agent Collaboration** - Orchestrates multiple specialized AI agents to work together on analysis tasks
- **Domain-Specific Expertise** - Customizable agents with specialized knowledge in finance, risk assessment, strategy, ethics, and more
- **Real-Time Analysis** - WebSocket-based real-time progress tracking and results delivery
- **Web Intelligence** - Smart web scraping with domain filtering and content quality assessment
- **Financial Data Integration** - Financial market data integration for stock and company analysis
- **Customizable Analysis Modes** - Support for various analysis types including project briefs, negotiations, reports, and more
- **Agent Management Dashboard** - Administrative interface to manage, update, and create custom agents
- **Monitoring & Logging** - Comprehensive activity tracking, logs, and system monitoring
- **Cross-Domain Knowledge** - Validation and synthesis of information across web, financial, and agent knowledge domains
- **Unified State Management** - Centralized state tracking and caching for improved performance
- **Advanced Content Sanitization** - Robust HTML sanitization with fallback mechanisms for content security
- **Automatic Documentation Generation** - Self-documenting API features with caching for efficiency

## 🏗 Architecture

The AI Business Analyzer follows a modular architecture with several key components:

```mermaid
flowchart TB
    subgraph ABA["AI Business Analyzer Pro"]
        subgraph FL["Framework Layer"]
            FE["Frontend Interface"]
            FS["Flask Server & WebSockets"]
            AF["Agents Framework"]
            SVC["Services & APIs"]
        end
        
        subgraph CL["Core Layer"]
            CC["Core Components"]
        end
        
        subgraph SL["Services Layer"]
            CS["Config System"]
            WS["Web Scraper & Cache"]
            FD["Financial Data"]
            AI["AI Integration"]
        end
        
        FL --> CL
        CL --> SL
        
        FE <--> FS
        FS <--> AF
        AF <--> SVC
        
        CS <--> CC
        WS <--> CC
        FD <--> CC
        AI <--> CC
    end
```

### Data Flow Architecture

```mermaid
flowchart LR
    UI[User Input] --> AP[Analysis Pipeline]
    AP --> AC[Agent Collaboration]
    AC --> RG[Result Generation]
    
    AP --> WS[Web Scraper]
    AP --> FA[Financial APIs]
    AC --> DA[Data Analysis]
    
    WS --> AC
    FA --> AC
    DA --> RG
    
    classDef primary fill:#d0e8ff,stroke:#3080e8,stroke-width:2px
    classDef secondary fill:#f0f0f0,stroke:#cccccc,stroke-width:1px
    
    class UI,AP,AC,RG primary
    class WS,FA,DA secondary
```

### Agent Collaboration System

```mermaid
flowchart TD
    Start(Start Analysis) --> LoadAgents[Load Agent Definitions]
    LoadAgents --> FilterAgents[Filter Selected Agents]
    
    subgraph AgentSetup[Agent Setup Process]
        FilterAgents --> ValidateAgents[Validate Agent Configuration]
        ValidateAgents --> InitAgents[Initialize Agent Instances]
        InitAgents --> ConfigureLLM[Configure LLM Parameters]
    end
    
    ConfigureLLM --> SetupGroupChat[Setup Group Chat]
    
    subgraph CollaborationProcess[Agent Collaboration Process]
        SetupGroupChat --> InitiateChat[Initiate Multi-Agent Chat]
        
        subgraph MessageFlow[Message Flow]
            InitiateChat --> FirstAgent[First Agent Response]
            FirstAgent --> NextAgent[Next Agent Input/Response]
            NextAgent --> Deliberation{Continued Deliberation?}
            Deliberation -- Yes --> NextAgent
            Deliberation -- No --> FinalizeDiscussion[Finalize Discussion]
        end
        
        FinalizeDiscussion --> ExtractInsights[Extract Key Insights]
    end
    
    ExtractInsights --> FormatResults[Format Results]
    FormatResults --> SaveResults[Save Analysis Results]
    SaveResults --> End(End Analysis)
    
    subgraph AgentTypes[Agent Types]
        KeywordAnalyst[Keyword Analyst]
        WebResearcher[Web Researcher]
        DataScientist[Data Scientist]
        LegalAdvisor[Legal Advisor]
        Strategist[Strategic Visionary]
        RiskAnalyst[Risk Mitigator]
        EthicalGuardian[Ethical Guardian]
        Assistant[Central Coordinator]
    end
    
    InitAgents -.-> AgentTypes
    
    subgraph SpecializedAgents[Specialized Agent Categories]
        Analysis[Analysis Agents]
        Strategy[Strategy Agents]
        Ethical[Ethical & Legal Agents]
        Creative[Creative Agents]
        Negotiation[Negotiation Agents]
    end
    
    AgentTypes -.-> SpecializedAgents
    
    classDef process fill:#f9f7f7,stroke:#333,stroke-width:1px;
    classDef setup fill:#dbe2ef,stroke:#333,stroke-width:1px;
    classDef collaboration fill:#3f72af,stroke:#333,stroke-width:1px,color:white;
    classDef agentNode fill:#f9a826,stroke:#333,stroke-width:1px;
    classDef agentCategory fill:#a7c5eb,stroke:#333,stroke-width:1px;
    classDef endpoint fill:#c7ffc7,stroke:#333,stroke-width:1px;
    
    class Start,End endpoint;
    class LoadAgents,FilterAgents,FormatResults,SaveResults process;
    class AgentSetup,ValidateAgents,InitAgents,ConfigureLLM setup;
    class CollaborationProcess,SetupGroupChat,InitiateChat,MessageFlow,FirstAgent,NextAgent,Deliberation,FinalizeDiscussion,ExtractInsights collaboration;
    class KeywordAnalyst,WebResearcher,DataScientist,LegalAdvisor,Strategist,RiskAnalyst,EthicalGuardian,Assistant agentNode;
    class AgentTypes,SpecializedAgents,Analysis,Strategy,Ethical,Creative,Negotiation agentCategory;
```

## 📂 Project Structure

```mermaid
classDiagram
    class Application {
        app.py
        core.py
        requirements.txt
    }
    
    class Agents {
        agent_factory.py
        agent_function_handler.py
        librarian_agent.py
    }
    
    class Services {
        domain_cache.py
        financial_data_retriever.py
        keyword_analyzer.py
        openai_assistant.py
        webscraper.py
    }
    
    class Analysis {
        business_analyzer.py
        progress_monitor.py
    }
    
    class Templates {
        html_template.py
        agent_management_template.py
        domain_monitoring.py
        monitoring_template.py
    }
    
    class Static {
        css/
        js/
        img/
    }
    
    class Storage {
        logs/
        conversations/
        state/
        financial_cache/
        scraper_cache/
        scraper_logs/
    }
    
    class Documentation {
        docs/
    }
    
    Application --> Agents
    Application --> Services
    Application --> Analysis
    Application --> Templates
    Application --> Static
    Application --> Storage
    Application --> Documentation
```

Traditional directory structure:

```
ai-business-analyzer/
├── app.py                    # Main application entry point
├── core.py                   # Core configuration and utilities
├── requirements.txt          # Project dependencies
├── agents/                   # AI agent definitions
│   ├── agent_factory.py      # Factory for creating agents
│   ├── agent_function_handler.py
│   └── librarian_agent.py    # Specialized agent for research
├── services/                 # Service integrations
│   ├── domain_cache.py       # Domain-aware caching system
│   ├── financial_data_retriever.py # Financial data service
│   ├── keyword_analyzer.py   # Text analysis and keyword extraction service
│   ├── openai_assistant.py   # OpenAI API integration
│   └── webscraper.py         # Web content retrieval
├── analysis/                 # Analysis components
│   ├── business_analyzer.py  # Main analysis orchestrator
│   └── progress_monitor.py   # Progress tracking system
├── templates/                # HTML templates
│   ├── html_template.py      # Main UI template
│   ├── agent_management_template.py # Agent management UI
│   ├── domain_monitoring.py  # Domain monitoring UI
│   └── monitoring_template.py # System monitoring UI
├── static/                   # Static assets
│   ├── css/
│   ├── js/
│   └── img/
├── logs/                     # Application logs
├── conversations/            # Saved conversation histories
├── state/                    # Application state data
└── financial_cache/          # Financial data cache
└── scraper_cache/            # Web scraper cache
└── scraper_logs/             # Web scraper logs
└── docs/                     # Documentation
```

## 🧩 Core Components

### System Architecture Diagram

```mermaid
graph TB
    subgraph Core["Core System"]
        Config["Configuration System"]
        Auth["Authentication"]
        Cache["Cache Manager"]
        State["State Manager"]
    end
    
    subgraph Communication["Communication Layer"]
        WebSockets["WebSocket Server"]
        REST["REST API"]
        Progress["Progress Monitor"]
        Events["Unified Event System"]
    end
    
    subgraph Intelligence["Intelligence Services"]
        AF["Agent Factory"]
        KA["Keyword Analyzer"]
        WS["Web Scraper"]
        FDR["Financial Data Retriever"]
        Content["Content Processors"]
    end
    
    subgraph UI["User Interface"]
        Dashboard["Main Dashboard"]
        AgentMgmt["Agent Management"]
        Monitor["System Monitor"]
        DomainMgmt["Domain Management"]
    end
    
    Core --> Communication
    Communication --> Intelligence
    Communication --> UI
    
    Config -.-> AF
    Config -.-> WS
    Config -.-> FDR
    
    WebSockets -.-> Progress
    Progress -.-> Events
    
    State -.-> Cache
    State -.-> Content
    
    classDef core fill:#e1bee7,stroke:#8e24aa,stroke-width:2px
    classDef comm fill:#bbdefb,stroke:#1976d2,stroke-width:2px
    classDef intel fill:#c8e6c9,stroke:#388e3c,stroke-width:2px
    classDef frontend fill:#ffecb3,stroke:#ffa000,stroke-width:2px
    
    class Config,Auth,Cache,State core
    class WebSockets,REST,Progress,Events comm
    class AF,KA,WS,FDR,Content intel
    class Dashboard,AgentMgmt,Monitor,DomainMgmt frontend
```

### Keyword Analyzer

The `KeywordAnalyzer` class provides sophisticated text analysis and keyword extraction capabilities:

```mermaid
graph TB
    Text[Text Input] --> Preprocess[Text Preprocessing]
    Preprocess --> Method{Extraction Method}
    Method -- Traditional --> NLP[NLTK-based Extraction]
    Method -- Chat --> GPT[OpenAI GPT-based Extraction]
    Method -- Combined --> Both[Traditional + Chat]
    NLP --> Score[Keyword Scoring]
    GPT --> Valid[Validation]
    Both --> Merge[Merge Results]
    Score --> Results[Final Keywords]
    Valid --> Results
    Merge --> Results
    
    classDef process fill:#f9f7f7,stroke:#333,stroke-width:1px;
    classDef decision fill:#dbe2ef,stroke:#333,stroke-width:1px;
    classDef output fill:#3f72af,stroke:#333,stroke-width:1px,color:white;
    
    class Text,Preprocess,NLP,GPT,Score,Valid,Merge process;
    class Method decision;
    class Results output;
```

**Key Features:**
- **Multiple Extraction Methods**:
  - Traditional: Uses NLTK for tokenization, stopword filtering, and frequency-based keyword scoring
  - Chat-based: Leverages OpenAI API to extract contextually relevant keywords
  - Combined: Merges traditional and chat-based results for optimal keyword selection
- **Business-specific Patterns**: Boosts keywords relevant to business domains (industry, technology, metrics, etc.)
- **Text Preprocessing**: Clean text, expand abbreviations, and normalize content
- **Intent Analysis**: Provides additional insights like top themes, keyword density, and text statistics
- **Context-Aware Extraction**: Optimizes keyword extraction based on analysis mode (project, negotiation, report, etc.)

The `KeywordAnalyzer` is a critical component that powers semantic understanding throughout the system.

### Core Configuration System

The system uses a flexible configuration system defined in `core.py` that controls all aspects of the application, from API keys to agent behavior. It includes:

- Environment variable management
- Client-specific settings with persistence
- Configurable web scraping parameters
- Financial API integration settings
- Security controls

### Agent Framework

The heart of the system is the `AgentFactory` that creates, manages, and coordinates specialized AI agents:

```mermaid
classDiagram
    class AgentFactory {
        +AGENT_FILE: str
        +DEFAULT_VERSION: str
        +REQUIRED_FIELDS: Dict
        +load_and_validate_agents()
        +validate_agent(agent)
        +get_agent(agent_name, version)
        +create_agent(agent_def, config)
        +save_agents(agents)
    }
    
    class Agent {
        +name: str
        +version: str
        +metadata: Dict
        +system_message: str
        +function_map: Dict
    }
    
    class LibrarianAgent {
        +client: OpenAI
        +assistant_id: str
        +vector_store_ids: List[str]
        +break_down_brief_to_questions()
        +process_message()
    }
    
    AgentFactory --> Agent: creates
    Agent <|-- LibrarianAgent
```

### WebSocket Communication

The application uses Flask-SocketIO for real-time communication:

- Progress updates during analysis
- Incremental result delivery
- Connection management
- Client-specific contexts

# Vector Database Connectors

## Overview

The Vector Database Connector system provides a unified interface for interacting with various vector databases including Weaviate, Airweave, and other vector search engines. This enables semantic search capabilities, enhances retrieval augmented generation (RAG), and powers the LibrarianAgent's research functionality.

![Vector DB Connector Architecture](https://img.shields.io/badge/Architecture-Modular-blue)
![Supported Databases](https://img.shields.io/badge/Databases-Weaviate_|_Airweave-orange)

## Supported Vector Databases

- **Weaviate**: A scalable vector search engine with semantic search capabilities
- **Airweave**: Custom vector database with similar API to Weaviate

## Key Features

- **Unified Interface**: Consistent API across different vector database backends
- **Automatic Registration**: Seamless integration with OpenAI Assistants API
- **Flexible Configuration**: Environment variable or programmatic setup
- **Context Manager Support**: Clean resource management
- **Comprehensive Logging**: Detailed operation tracking
- **Health Checking**: Database connectivity verification
- **Extensibility**: Easily add support for additional vector databases

## Configuration

Vector databases can be configured in two ways:

### 1. Environment Variables

```bash
# Weaviate configuration
WEAVIATE_CONFIG='{"url": "http://localhost:8080", "api_key": "your-api-key", "auto_register": true}'

# Airweave configuration
AIRWEAVE_CONFIG='{"url": "http://localhost:8081", "api_key": "your-api-key", "auto_register": true}'

# Vector store IDs (can be used directly or populated automatically)
VECTOR_STORE_IDS=vs_id1,vs_id2
```

### 2. Programmatic Configuration

```python
from services.vector_db import get_connector

# Configure Weaviate
weaviate_config = {
    "url": "http://localhost:8080",
    "api_key": "your-api-key"
}
weaviate_connector = get_connector("weaviate", weaviate_config)

# Connect to Weaviate
if weaviate_connector.connect():
    # Create a collection
    weaviate_connector.create_collection(
        collection_name="Articles",
        dimension=1536,
        description="Collection of article embeddings",
        properties=[
            {
                "name": "title",
                "dataType": ["string"]
            },
            {
                "name": "content",
                "dataType": ["text"]
            }
        ]
    )
    
    # Insert vectors
    weaviate_connector.insert(
        collection_name="Articles",
        vectors=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
        metadata=[
            {"title": "Article 1", "content": "Content of article 1"},
            {"title": "Article 2", "content": "Content of article 2"}
        ]
    )
    
    # Search for similar vectors
    results = weaviate_connector.search(
        collection_name="Articles",
        query_vector=[0.1, 0.2, ...],
        limit=5,
        filter_dict={"title": "Article"}
    )
```

## Integration with LibrarianAgent

The LibrarianAgent automatically detects and uses configured vector databases:

```python
from agents.librarian_agent import LibrarianAgent

# LibrarianAgent will automatically use configured vector databases
librarian = LibrarianAgent(
    name="librarian",
    llm_config=llm_config,
    system_message=system_message,
    openai_assistant=openai_assistant,
    assistant_id=assistant_id,
    vector_store_ids=vector_store_ids,  # Can be empty if using auto_register
    config=config  # Config object with VECTOR_DB_CONFIG
)

# Enable file search with all vector stores
librarian.enable_file_search()

# Use the librarian to search across vector stores
results = librarian.search(
    query="What are the key strategies for market expansion?",
    vector_store_type="weaviate",
    collection="StrategicDocuments",
    limit=5
)
```

## Architecture

The connector system follows a modular architecture:

```mermaid
classDiagram
    class VectorDBConnector {
        <<abstract>>
        +connect() bool
        +disconnect() bool
        +create_collection(name, dimension) bool
        +delete_collection(name) bool
        +list_collections() List[str]
        +insert(collection, vectors, metadata) List[str]
        +search(collection, query_vector, limit) List[Dict]
        +delete(collection, ids) bool
        +get_vector_store_id(collection) str
        +health_check() Dict
    }
    
    class WeaviateConnector {
        +connect() bool
        +search() List[Dict]
        +_register_with_openai() str
    }
    
    class AirweaveConnector {
        +connect() bool
        +search() List[Dict]
        +_register_with_openai() str
    }
    
    class Factory {
        +get_connector(db_type, config) VectorDBConnector
        +get_vector_store_ids(config) List[str]
        +parse_vector_store_ids(ids_str) List[str]
    }
    
    VectorDBConnector <|-- WeaviateConnector
    VectorDBConnector <|-- AirweaveConnector
    Factory ..> VectorDBConnector : creates
```

## Adding New Vector Database Support

To add support for a new vector database:

1. Create a new connector class that inherits from `VectorDBConnector`
2. Implement all required abstract methods
3. Add the connector to the factory function in `factory.py`
4. Update the environment variable handling in `core.py`

Example:

```python
# 1. Create a new connector class
class NewDBConnector(VectorDBConnector):
    # Implement all required methods
    ...

# 2. Add to factory.py
def get_connector(db_type: str, config: Dict[str, Any]) -> VectorDBConnector:
    if db_type == 'weaviate':
        return WeaviateConnector(config)
    elif db_type == 'airweave':
        return AirweaveConnector(config)
    elif db_type == 'newdb':
        return NewDBConnector(config)
    else:
        raise ValueError(f"Unsupported vector database type: {db_type}")
```

## Advanced Usage Examples

See `examples/vector_db.py` for more advanced usage patterns, including:

- Complex filtering
- Batch operations
- OpenAI integration
- Cross-database querying

### Web Intelligence

The `WebScraper` service provides:

```mermaid
flowchart LR
    URL[URL] --> DC{Domain Check}
    DC -->|Allowed| CH{Cache Hit?}
    DC -->|Blocked| RE[Return Empty]
    
    CH -->|Yes| RC[Return Cached]
    CH -->|No| FP[Fetch Page]
    
    FP --> VC{Valid Content?}
    VC -->|Yes| EX[Extract Content]
    VC -->|No| RE
    
    EX --> KW[Extract Keywords]
    KW --> SC[Store Cache]
    SC --> RT[Return Text]
    
    classDef process fill:#d1c4e9,stroke:#673ab7,stroke-width:2px
    classDef decision fill:#ffcdd2,stroke:#e57373,stroke-width:2px
    classDef result fill:#c8e6c9,stroke:#66bb6a,stroke-width:2px
    
    class URL,FP,EX,KW,SC process
    class DC,CH,VC decision
    class RE,RC,RT result
```

### Financial Data Integration

The `FinancialDataRetriever` service offers:

```mermaid
classDiagram
    class FinancialDataRetriever {
        +api_key: str
        +cache_dir: str
        +cache_duration: timedelta
        +scrape_url(url)
        +get_company_overview(symbol)
        +get_sector_performance(sector)
        +get_news_sentiment(focus_areas)
        +get_financial_metrics(focus_area)
    }
    
    class StockData {
        +symbol: str
        +price: float
        +change: float
        +volume: int
    }
    
    class CompanyOverview {
        +name: str
        +sector: str
        +industry: str
        +financials: Dict
    }
    
    class NewsSentiment {
        +articles: List
        +sentiment_score: float
        +sentiment_label: str
    }
    
    FinancialDataRetriever --> StockData: retrieves
    FinancialDataRetriever --> CompanyOverview: retrieves
    FinancialDataRetriever --> NewsSentiment: analyzes
```

## 🔌 Vector Database Connectors

The system includes a modular vector database connector system that supports multiple vector database backends:

### Supported Vector Databases

- **Weaviate**: A scalable vector search engine with semantic search capabilities
- **Airweave**: Custom vector database with similar API to Weaviate

### Configuration

Vector databases can be configured through environment variables:

```bash
# Weaviate configuration
WEAVIATE_CONFIG='{"url": "http://localhost:8080", "api_key": "your-api-key", "auto_register": true}'

# Airweave configuration
AIRWEAVE_CONFIG='{"url": "http://localhost:8081", "api_key": "your-api-key", "auto_register": true}'

# Vector store IDs (can be used directly or populated automatically)
VECTOR_STORE_IDS=vs_id1,vs_id2
```

### Usage with LibrarianAgent

The LibrarianAgent automatically detects and uses configured vector databases:

```python
from agents.librarian_agent import LibrarianAgent

# LibrarianAgent will automatically use configured vector databases
librarian = LibrarianAgent(
    name="librarian",
    llm_config=llm_config,
    system_message=system_message,
    openai_assistant=openai_assistant,
    assistant_id=assistant_id,
    vector_store_ids=vector_store_ids,  # Can be empty if using auto_register
    config=config  # Config object with VECTOR_DB_CONFIG
)

# Enable file search with all vector stores
librarian.enable_file_search()
```

### Example

See `examples/vector_db_example.py` for a complete example of using the vector database connectors.

## 🤖 Agent System

The Agent System is a core component of the AI Business Analyzer Pro, orchestrating multiple AI agents to collaborate on business analysis tasks.

### Agent Factory

The `AgentFactory` class provides centralized management of AI agents:

- Dynamic loading and validation of agent definitions from JSON configuration
- Creation of agent instances with appropriate configuration
- Management of agent versions and capabilities
- Support for agent updates and specializations

### Librarian Agent

The `LibrarianAgent` is a specialized research-focused agent that serves as the knowledge orchestrator within the multi-agent system:

```mermaid
graph TD
    Brief[Project Brief] --> BDQ[Break Down Questions]
    BDQ --> Questions[Research Questions]
    
    Questions --> Thread[Create Thread]
    Thread --> ParallelProcess[Parallel Processing]
    
    ParallelProcess --> VectorDB[Vector Database Search]
    ParallelProcess --> OAIGPT[OpenAI Assistant]
    
    VectorDB --> Evidence[Evidence Collection]
    OAIGPT --> Evidence
    
    Evidence --> Format[Format Response]
    Format --> Citations[Add Citations]
    Citations --> Final[Final Response]
    
    classDef process fill:#f9f7f7,stroke:#333,stroke-width:1px;
    classDef resource fill:#dbe2ef,stroke:#333,stroke-width:1px;
    classDef output fill:#3f72af,stroke:#333,stroke-width:1px,color:white;
    
    class Brief,BDQ,Questions,Thread,ParallelProcess,Format,Citations process;
    class VectorDB,OAIGPT,Evidence resource;
    class Final output;
```

**Key Capabilities:**
- **Question Decomposition**: Breaks down complex briefs into focused research questions
- **Vector Database Integration**: Interfaces with Weaviate and Airweave for semantic search
- **Evidence-Based Responses**: Provides responses with proper citations and evidence
- **Parallel Processing**: Efficiently processes multiple research questions simultaneously
- **Metrics Tracking**: Monitors and logs the research process with detailed metrics

The LibrarianAgent is central to the system's ability to conduct comprehensive research and provide evidence-backed business analysis.

## 🖥 User Interface

### User Interface Architecture

```mermaid
graph TB
    subgraph Main["Main Dashboard"]
        Brief["Project Brief Input"]
        FocusAreas["Focus Area Selection"]
        AgentGrid["Agent Selection Grid"]
        ModeSelect["Analysis Mode Selection"]
        Settings["Settings Configuration"]
        RunAnalysis["Run Analysis Button"]
    end
    
    subgraph AgentMgmt["Agent Management"]
        AgentList["Agent Directory"]
        AgentForm["Agent Edit Form"]
        VersionControl["Version Management"]
        FunctionMap["Function Mapping"]
        Validation["Agent Validation"]
    end
    
    subgraph DomainMon["Domain Monitoring"]
        TrustedDomains["Trusted Domains List"]
        BlockedDomains["Blocked Domains List"]
        CacheStats["Domain Cache Statistics"]
        AccessPatterns["Access Patterns"]
    end
    
    subgraph SysMon["System Monitoring"]
        PerformanceMetrics["System Performance"]
        Logs["Recent Analysis Logs"]
        AgentStatus["Agent Status"]
        CachePerformance["Cache Performance"]
    end
    
    Main --> AgentMgmt
    Main --> DomainMon
    Main --> SysMon
    
    classDef mainUI fill:#bbdefb,stroke:#1976d2,stroke-width:2px
    classDef agentUI fill:#c8e6c9,stroke:#388e3c,stroke-width:2px
    classDef domainUI fill:#ffecb3,stroke:#ffa000,stroke-width:2px
    classDef sysUI fill:#e1bee7,stroke:#8e24aa,stroke-width:2px
    
    class Brief,FocusAreas,AgentGrid,ModeSelect,Settings,RunAnalysis mainUI
    class AgentList,AgentForm,VersionControl,FunctionMap,Validation agentUI
    class TrustedDomains,BlockedDomains,CacheStats,AccessPatterns domainUI
    class PerformanceMetrics,Logs,AgentStatus,CachePerformance sysUI
```

### Main Dashboard

The main interface includes:

```mermaid
graph LR
    User(User) --> |1. Enter| Brief[Project Brief]
    User --> |2. Select| Mode[Analysis Mode]
    User --> |3. Choose| Focus[Focus Areas]
    User --> |4. Select| Agents[AI Agents]
    User --> |5. Click| Run[Run Analysis]
    
    Run --> |Processes| Analysis{Analysis Process}
    Analysis --> |Display| Results[Results Dashboard]
    
    Brief --> Analysis
    Mode --> Analysis
    Focus --> Analysis
    Agents --> Analysis
    
    classDef user fill:#f9a825,stroke:#f57f17,stroke-width:2px
    classDef input fill:#bbdefb,stroke:#1976d2,stroke-width:2px
    classDef process fill:#c8e6c9,stroke:#388e3c,stroke-width:2px
    classDef output fill:#e1bee7,stroke:#8e24aa,stroke-width:2px
    
    class User user
    class Brief,Mode,Focus,Agents input
    class Analysis process
    class Run,Results output
```

### Agent Management

The Agent Management interface allows:

```mermaid
flowchart LR
    start([Start])
    view[View Agents List]
    create[Create New Agent]
    edit[Edit Existing Agent]
    
    subgraph form[Agent Form]
        basic[Basic Information]
        metadata[Metadata & Tags]
        functions[Functions Configuration]
        system[System Message]
    end
    
    validate{Validate Agent}
    save[Save Agent]
    error[Display Error]
    finish([Complete])
    
    start --> view
    view --> create
    view --> edit
    
    create --> form
    edit --> form
    
    basic --> metadata
    metadata --> functions
    functions --> system
    
    system --> validate
    validate -->|Valid| save
    validate -->|Invalid| error
    
    error --> form
    save --> finish
    
    classDef process fill:#c8e6c9,stroke:#388e3c,stroke-width:2px
    classDef decision fill:#ffcdd2,stroke:#e57373,stroke-width:2px
    classDef formElements fill:#bbdefb,stroke:#1976d2,stroke-width:2px
    
    class view,create,edit,save process
    class validate decision
    class basic,metadata,functions,system formElements
```

### Domain Monitoring

The Domain Monitoring dashboard shows:

- Trusted domains list
- Blocked domains list
- Domain cache statistics
- Access patterns

### System Monitoring

The Monitoring dashboard provides:

```mermaid
pie title System Resource Allocation
    "Agent Processing" : 45
    "Web Scraping" : 25
    "Financial Data" : 15
    "UI Rendering" : 10
    "Other" : 5
```

## 📚 API Documentation

### WebSocket API

The application uses WebSocket for real-time communication:

```javascript
// Connect to the WebSocket
const socket = io();

// Submit form data
socket.emit('submit_form', formData, (acknowledgement) => {
    console.log('Server acknowledged:', acknowledgement);
});

// Listen for progress updates
socket.on('analysis_progress', (data) => {
    console.log('Progress update:', data);
});

// Listen for results
socket.on('form_response', (data) => {
    console.log('Analysis complete:', data);
});
```

### REST API Endpoints

The system also provides RESTful endpoints:

- `/api/agents` - CRUD operations for agents
- `/api/settings` - Get/update application settings
- `/api/monitor/stats` - System monitoring statistics
- `/api/domains/trusted` - Manage trusted domains
- `/api/domains/blocked` - Manage blocked domains
- `/api/logs/<log_id>` - Access application logs stored in the storage/logs directory

## 📚 Documentation

The project documentation is organized as follows:

### Module Documentation

The following core modules are documented:

**Services:**
- [business_analyzer](docs/modules/business_analyzer.md)
- [domain_cache](docs/modules/domain_cache.md)
- [financial_data_retriever](docs/modules/financial_data_retriever.md)
- [keyword_analyzer](docs/modules/keyword_analyzer.md)
- [openai_assistant](docs/modules/openai_assistant.md)
- [prompt_manager](docs/modules/prompt_manager.md)
- [webscraper](docs/modules/webscraper.md)
- [openai](docs/modules/openai.md)

**Agents:**
- [agent_factory](docs/modules/agent_factory.md)
- [agent_functions](docs/modules/agent_functions.md)
- [librarian_agent](docs/modules/librarian_agent.md)

**Utils:**
- [doc_generator](docs/modules/doc_generator.md)
- [event_system](docs/modules/event_system.md)
- [markdown_converter](docs/modules/markdown_converter.md)
- [progressmonitor](docs/modules/progressmonitor.md)
- [state_manager](docs/modules/state_manager.md)
- [textmanipulation](docs/modules/textmanipulation.md)

**Vector Databases:**
- [base](docs/modules/base.md)
- [factory](docs/modules/factory.md)
- [weaviate_connector](docs/modules/weaviate_connector.md)
- [airweave_connector](docs/modules/airweave_connector.md)

**Core:**
- [core](docs/modules/core.md)

### Conceptual Documentation

- [Business Logic](docs/concepts/business_logic.md)

### Automated Documentation Updates

Documentation is automatically generated and updated with:

1. **Git Pre-commit Hook**: Documentation is updated before each commit
2. **Scheduled Updates**: Documentation can be scheduled to update regularly

To manually update documentation, run:

```bash
python docs/create_basic_docs.py
```

This ensures documentation stays in sync with the codebase. Documentation follows a modular
approach where each Python module has its own documentation file.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔧 Utility Modules

The system includes several utility modules that provide essential functionality across different components:

### Text Manipulation

The `textmanipulation.py` module provides functions for processing and transforming text:

- Extracting and processing lists from unstructured text
- Converting markdown content to HTML with custom styling
- Formatting agent names for consistent display in the UI
- Handling special text patterns and structures

### Markdown Conversion

The `markdown_converter.py` module offers advanced markdown-to-HTML conversion:

```mermaid
graph TD
    MD[Markdown Input] --> Parser[Markdown Parser]
    Parser --> Elements[Parse Elements]
    Elements --> Format[Apply Formatting]
    Format --> Style[Add Tailwind Classes]
    Style --> Output[HTML Output]
    
    classDef input fill:#bbdefb,stroke:#1976d2,stroke-width:2px;
    classDef process fill:#e1bee7,stroke:#8e24aa,stroke-width:2px;
    classDef output fill:#c8e6c9,stroke:#388e3c,stroke-width:2px;
    
    class MD input;
    class Parser,Elements,Format,Style process;
    class Output output;
```

### Content Sanitization

The system includes robust HTML content sanitization:

```mermaid
graph TD
    Input[HTML Content] --> Cache{Cache Check}
    Cache -->|Hit| Return[Return Cached]
    Cache -->|Miss| Process[Process Content]
    
    Process --> DOM[Parse DOM]
    DOM --> Filter[Filter Elements]
    Filter --> Clean[Clean Attributes]
    Clean --> Store[Store in Cache]
    Store --> Output[Return Clean HTML]
    
    Process -->|Error| Fallback[Basic Escaping]
    Fallback --> Store
    
    classDef input fill:#bbdefb,stroke:#1976d2,stroke-width:2px;
    classDef process fill:#c8e6c9,stroke:#388e3c,stroke-width:2px;
    classDef cache fill:#e1bee7,stroke:#8e24aa,stroke-width:2px;
    classDef output fill:#ffecb3,stroke:#ffa000,stroke-width:2px;
    
    class Input,Output output;
    class Process,DOM,Filter,Clean,Fallback process;
    class Cache,Store cache;
    class Return output;
```

### Business Analyzer Core

The `BusinessAnalyzer` class is the central orchestration component that:

- Manages agent collaboration through the `setup_agents` and related methods
- Handles web content retrieval and processing with `gather_web_articles`
- Provides content security through sanitization functions
- Generates documentation with the `generate_api_documentation` method
- Implements unified caching strategies for improved performance
- Orchestrates the entire analysis process via the `run_analysis` method

Recent enhancements include:
- Unified state management for tracking analysis progress
- Improved content sanitization with robust error handling
- Consolidated caching strategy for DOM parsing and template rendering
- Automatic API documentation generation with cached results
- Unified event system for logging and progress monitoring

These utilities ensure consistent handling of data and presentation throughout the application.

---

<div align="center">
  <p>Made with ❤️ by Martin Bacigal & Harun Nsungi</p>
  <p>Support development: <a href="https://www.buymeacoffee.com/bloombrine">Buy me a coffee</a></p>
</div>
