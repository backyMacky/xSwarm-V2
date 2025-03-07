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
- [Contributing](#-contributing)
- [License](#-license)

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
        cache/
        domain_cache/
        financial_cache/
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
│   ├── keyword_analyzer.py   # Text analysis service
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
├── cache/                    # Cache storage
│   ├── domain_cache/         # Domain-specific cache
│   └── financial_cache/      # Financial data cache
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
    end
    
    subgraph Communication["Communication Layer"]
        WebSockets["WebSocket Server"]
        REST["REST API"]
        Progress["Progress Monitor"]
    end
    
    subgraph Intelligence["Intelligence Services"]
        AF["Agent Factory"]
        KA["Keyword Analyzer"]
        WS["Web Scraper"]
        FDR["Financial Data Retriever"]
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
    
    classDef core fill:#e1bee7,stroke:#8e24aa,stroke-width:2px
    classDef comm fill:#bbdefb,stroke:#1976d2,stroke-width:2px
    classDef intel fill:#c8e6c9,stroke:#388e3c,stroke-width:2px
    classDef frontend fill:#ffecb3,stroke:#ffa000,stroke-width:2px
    
    class Config,Auth,Cache core
    class WebSockets,REST,Progress comm
    class AF,KA,WS,FDR intel
    class Dashboard,AgentMgmt,Monitor,DomainMgmt frontend
```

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

## 🚀 Installation

1. **Clone the repository:**

```bash
git clone https://github.com/your-org/ai-business-analyzer.git
cd ai-business-analyzer
```

2. **Create and activate a virtual environment:**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**

```bash
pip install -r requirements.txt
```

4. **Set up environment variables:**

Create a `.env` file with the required credentials and API keys:

```
OPENAI_API_KEY=your_openai_api_key
GOOGLE_API_KEY=your_google_api_key
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_id
FINANCIAL_API_KEY=your_financial_api_key
SECRET_KEY=your_flask_secret_key
ASSISTANT_ID=your_openai_assistant_id
VECTOR_STORE_IDS=your_vector_store_ids
```

5. **Run the application:**

```bash
python app.py
```

The application will be available at `http://localhost:5000`.

## ⚙️ Configuration

The configuration system supports multiple levels of customization:

### Environment Variables

Core settings that should be set in the environment or `.env` file:

- `OPENAI_API_KEY` - Your OpenAI API key
- `MODEL` - The OpenAI model to use (default: "gpt-4o-mini")
- `GOOGLE_API_KEY` - Google API key for web search
- `GOOGLE_SEARCH_ENGINE_ID` - Custom Search Engine ID
- `FINANCIAL_API_KEY` - Alpha Vantage API key for financial data

### Runtime Settings

Settings that can be changed during runtime:

- Temperature (creativity level)
- Maximum analysis rounds
- Web search enablement
- Financial API usage
- Citation inclusion

### Agent Configuration

Agents are defined in `agents.json` with fields:

- `name` - Unique agent identifier
- `version` - Semantic version (e.g., "1.0")
- `metadata` - Description, tags, capabilities
- `system_message` - Agent's base instructions
- `function_map` - Available specialized functions

## 🤖 Agent System

The AI Business Analyzer uses a multi-agent approach where specialized agents collaborate on analysis tasks.

### Agent Ecosystem

```mermaid
mindmap
  root((AI Agents))
    Analysis
      Keyword Analyst
      Data Scientist
      Librarian Agent
    Business
      Strategic Visionary
      Risk Mitigator
      Financial Agent
    Legal & Ethics
      Legal Advisor
      Ethical Guardian
    Cultural & Persuasive
      Cultural Liaison
      Persuasion Specialist
    Negotiation
      Deal Doctor
      Leverage Guru
      Time Tactician
    Psychological
      Mood Mapper
      Success Sculptor
      Motivation Machine
```

### Available Agents

The system includes various agents with different expertise:

```mermaid
graph TD
    KA[Keyword Analyst] --> KE[Key themes extraction]
    WR[Web Researcher] --> WI[Web information gathering]
    DS[Data Scientist] --> DA[Data analysis]
    LA[Legal Advisor] --> LC[Legal considerations]
    LB[Librarian Agent] --> MD[Metadata management]
    SV[Strategic Visionary] --> LS[Long-term strategies]
    RM[Risk Mitigator] --> RV[Risk identification]
    EG[Ethical Guardian] --> EC[Ethical considerations]
    CL[Cultural Liaison] --> CI[Cross-cultural insights]
    PS[Persuasion Specialist] --> PM[Persuasive messaging]
    
    classDef analysis fill:#bbdefb,stroke:#2196f3,stroke-width:2px;
    classDef strategy fill:#c8e6c9,stroke:#4caf50,stroke-width:2px;
    classDef ethics fill:#e1bee7,stroke:#9c27b0,stroke-width:2px;
    classDef cultural fill:#ffecb3,stroke:#ffc107,stroke-width:2px;
    
    class KA,WR,DS,LB analysis
    class SV,RM strategy
    class LA,EG ethics
    class CL,PS cultural
```

### Agent Communication

Agents communicate through a structured conversation framework:

```mermaid
sequenceDiagram
    participant User
    participant KA as Keyword Analyst
    participant WR as Web Researcher
    participant DS as Data Scientist
    participant Agents as Other Agents
    participant CA as Central Assistant
    
    User->>KA: Project Brief
    KA->>KA: Extract Focus Areas
    KA->>WR: Request Web Research
    KA->>DS: Request Data Analysis
    
    par Web Research
        WR->>WR: Search and Validate
    and Data Analysis
        DS->>DS: Analyze and Visualize
    end
    
    WR-->>CA: Web Findings
    DS-->>CA: Data Insights
    
    CA->>Agents: Request Specialized Analysis
    Agents-->>CA: Domain-Specific Insights
    
    CA->>CA: Synthesize Findings
    CA->>User: Final Analysis
```

### Custom Agents

Create custom agents in the Agent Management interface by defining:

```mermaid
classDiagram
    class CustomAgent {
        +name: string
        +version: string
        +metadata: object
        +system_message: string
        +function_map: object
    }
    
    class Metadata {
        +description: string
        +tags: string[]
        +tasks: string[]
        +capabilities: string[]
    }
    
    class FunctionMap {
        +function_name: Function
    }
    
    class Function {
        +description: string
        +parameters: object
        +return: string
        +implementation: string
    }
    
    CustomAgent *-- Metadata
    CustomAgent *-- FunctionMap
    FunctionMap *-- Function
```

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
- `/api/logs/<log_id>` - Access application logs

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

<div align="center">
  <p>Made with ❤️ by Martin Bacigal & Harun Nsungi</p>
  <p>Support development: <a href="https://www.buymeacoffee.com/bloombrine">Buy me a coffee</a></p>
</div>
