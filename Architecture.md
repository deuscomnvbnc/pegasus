# AI Travel Agent - System Architecture

## Overview

The AI Travel Agent is a stateful, multi-agent LLM application built on LangGraph that orchestrates travel planning through intelligent tool use, human-in-the-loop controls, and automated email generation.

## Technology Stack

### Core Framework
- **LangGraph** (v0.2.0+): State machine orchestration and workflow management
- **LangChain** (v0.2.0+): LLM abstraction layer and tool integration
- **OpenAI GPT-4o**: Dual LLM instances for different purposes

### User Interface
- **Streamlit** (v1.38.0+): Web-based UI framework
- Custom CSS for enhanced UX

### External Services
- **SerpAPI**: Real-time data from Google Flights & Google Hotels
- **SendGrid**: Email delivery service

### Data & State Management
- **MemorySaver**: Conversation persistence by thread_id
- **Session State**: Streamlit session management

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         STREAMLIT UI LAYER                       │
│  ┌────────────┐  ┌─────────────┐  ┌──────────────┐             │
│  │ Text Input │→ │ Display     │→ │ Email Form   │             │
│  │ Widget     │  │ Results     │  │ (Optional)   │             │
│  └────────────┘  └─────────────┘  └──────────────┘             │
└────────────┬───────────────────────────────┬────────────────────┘
             │                               │
             ▼                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LANGGRAPH STATE MACHINE                       │
│                                                                  │
│  ┌──────────────────────────────────────────────────────┐      │
│  │                    AgentState                         │      │
│  │  messages: List[AnyMessage] (user, AI, tool results) │      │
│  └──────────────────────────────────────────────────────┘      │
│                                                                  │
│  ┌─────────────────┐                                            │
│  │ call_tools_llm  │ ← Entry Point                             │
│  │ (GPT-4o #1)     │                                            │
│  └────────┬────────┘                                            │
│           │                                                      │
│           ├─→ [Has tool_calls?]                                 │
│           │          │                                           │
│           │          ├─→ YES → ┌──────────────┐                │
│           │          │         │ invoke_tools │                │
│           │          │         └──────┬───────┘                │
│           │          │                │                         │
│           │          │                └──→ (loop back)          │
│           │          │                                           │
│           │          └─→ NO ──→ ┌──────────────┐               │
│           │                     │ email_sender │ ← INTERRUPT   │
│           │                     │ (GPT-4o #2)  │               │
│           │                     └──────┬───────┘               │
│           │                            │                        │
│           │                            ▼                        │
│           │                          [END]                      │
│  └────────────────────────────────────────────────────────────┘ │
└────────────┬───────────────────────────────┬────────────────────┘
             │                               │
             ▼                               ▼
┌──────────────────────────┐   ┌────────────────────────────────┐
│   TOOL EXECUTION LAYER   │   │   EMAIL GENERATION LAYER       │
│                          │   │                                │
│  ┌────────────────────┐  │   │  ┌──────────────────────────┐ │
│  │ flights_finder     │  │   │  │ HTML Template Engine     │ │
│  │ (SerpAPI)          │  │   │  │ (GPT-4o, temp=0.1)       │ │
│  └────────────────────┘  │   │  └──────────────────────────┘ │
│                          │   │            ▼                   │
│  ┌────────────────────┐  │   │  ┌──────────────────────────┐ │
│  │ hotels_finder      │  │   │  │ SendGrid Email Service   │ │
│  │ (SerpAPI)          │  │   │  └──────────────────────────┘ │
│  └────────────────────┘  │   │                                │
└──────────────────────────┘   └────────────────────────────────┘
```

## Component Architecture

### 1. **State Management Layer**

#### AgentState (TypedDict)
```python
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
```

**Purpose**: Maintains conversation history and enables state transitions

**Message Types**:
- `HumanMessage`: User input
- `AIMessage`: LLM responses (with optional tool_calls)
- `ToolMessage`: Results from tool execution
- `SystemMessage`: Prompts and instructions

#### MemorySaver
- **Function**: Persists state across graph invocations
- **Key**: `thread_id` (UUID generated per conversation)
- **Enables**: Resume from checkpoints, human-in-the-loop patterns

### 2. **Agent Orchestration Layer**

#### LangGraph StateGraph
Defines the execution flow with:
- **Nodes**: Discrete processing steps
- **Edges**: Transitions between nodes
- **Conditional Edges**: Dynamic routing based on state

#### Node Definitions

**Node: `call_tools_llm`**
- **Purpose**: LLM decision-making and tool planning
- **Input**: Current conversation state
- **Process**: 
  1. Prepends system prompt to messages
  2. Invokes GPT-4o with bound tools
  3. LLM decides which tools to call (if any)
- **Output**: AIMessage with optional tool_calls

**Node: `invoke_tools`**
- **Purpose**: Execute tool calls and gather results
- **Input**: Tool call specifications from previous node
- **Process**:
  1. Validates tool names
  2. Executes each tool with provided arguments
  3. Wraps results in ToolMessages
- **Output**: List of ToolMessages
- **Error Handling**: Returns "bad tool name, retry" for invalid tools

**Node: `email_sender`**
- **Purpose**: Generate and send HTML emails
- **Input**: Final travel information
- **Process**:
  1. Creates new GPT-4o instance (temp=0.1)
  2. Converts markdown to HTML via LLM
  3. Sends via SendGrid API
- **Output**: Email delivery status
- **Special**: Requires human approval to execute

### 3. **Tool Execution Layer**

#### flights_finder Tool
```
Input Schema → Parameter Validation → SerpAPI Call → Response Processing
```

**API Integration**:
- Engine: `google_flights`
- Returns: Best flight options with metadata
- Fields: Airline, prices, times, aircraft, booking links

#### hotels_finder Tool
```
Input Schema → Parameter Validation → SerpAPI Call → Top 5 Results
```

**API Integration**:
- Engine: `google_hotels`
- Returns: Top 5 properties by rating
- Fields: Name, rating, amenities, prices, location, images

### 4. **Presentation Layer (Streamlit)**

#### Component Structure
```
main()
├── initialize_agent()      # Singleton agent instance
├── render_custom_css()     # UI styling
├── render_ui()             # Input widget
├── process_query()         # Agent invocation
└── render_email_form()     # Email UI (conditional)
```

#### State Flow
```
User Input → UUID Generation → Agent Invocation → Result Display → 
Optional Email Form → Email Sending → State Cleanup
```

## Data Flow

### Request Flow
```
1. User submits query via Streamlit
   ↓
2. Generate unique thread_id (UUID)
   ↓
3. Create HumanMessage with query
   ↓
4. Invoke agent.graph with config={'thread_id': thread_id}
   ↓
5. LangGraph processes through state machine
   ↓
6. Results displayed in Streamlit
   ↓
7. [Optional] User approves email
   ↓
8. Resume graph with same thread_id
   ↓
9. Email sent via SendGrid
```

### State Machine Execution
```
ENTRY: call_tools_llm
   ↓
[GPT-4o analyzes query]
   ↓
Decision: Need tools?
   ├─→ YES
   │   ↓
   │   invoke_tools (call SerpAPI)
   │   ↓
   │   [Return to call_tools_llm with results]
   │   ↓
   │   [GPT-4o formats response]
   │   ↓
   └─→ NO (tools complete)
       ↓
       email_sender [INTERRUPT - waits for human]
       ↓
       [Human approves]
       ↓
       [Generate HTML via GPT-4o]
       ↓
       [Send via SendGrid]
       ↓
       END
```

## Integration Points

### External APIs

#### SerpAPI Integration
- **Authentication**: API key via environment variable
- **Rate Limiting**: Handled by SerpAPI service
- **Error Handling**: Try-catch in tool functions
- **Data Format**: JSON responses from Google services

#### SendGrid Integration
- **Authentication**: API key via environment variable
- **Email Format**: HTML content type
- **Configuration**: Dynamic sender/receiver from UI form
- **Error Handling**: Exception catching with user feedback

### LLM Integration

#### Primary LLM (Tools)
```python
ChatOpenAI(model='gpt-4o').bind_tools(TOOLS)
```
- **Purpose**: Tool calling and orchestration
- **Temperature**: Default (typically 0.7-1.0)
- **Tools Bound**: flights_finder, hotels_finder

#### Secondary LLM (Email)
```python
ChatOpenAI(model='gpt-4o', temperature=0.1)
```
- **Purpose**: HTML email generation
- **Temperature**: 0.1 (more deterministic)
- **No Tools**: Pure text transformation

## Scalability Considerations

### Current Architecture
- **Stateful**: Each conversation has unique thread_id
- **In-Memory**: MemorySaver stores state in memory
- **Single Instance**: Agent initialized once per session

### Potential Enhancements
- **Persistent Storage**: Replace MemorySaver with database checkpoint
- **Multi-User**: Thread management for concurrent users
- **Tool Expansion**: Easy to add new tools (car rentals, activities, etc.)
- **LLM Flexibility**: Configurable model selection

## Security Architecture

### API Key Management
- Environment variables for all secrets
- `.env` file (gitignored)
- No hardcoded credentials

### Data Privacy
- Conversation data in memory only
- No persistent user data storage
- Email content ephemeral

## Error Handling Strategy

### Tool Layer
- Try-catch blocks for API failures
- Graceful degradation (returns error strings)
- LLM instructed to retry on bad tool names

### UI Layer
- Streamlit error messages for user feedback
- Session state cleanup on email success
- Form validation for email fields

### Agent Layer
- Invalid tool name detection
- State recovery via checkpoints
- Exception propagation to UI

## Performance Characteristics

### Latency Sources
1. **LLM Calls**: 1-3 seconds per call
2. **SerpAPI Calls**: 0.5-2 seconds per search
3. **Email Generation**: 1-2 seconds
4. **SendGrid Delivery**: 0.5-1 second

### Optimization Opportunities
- Parallel tool execution (already supported by LLM)
- Response streaming for user feedback
- Caching frequent searches

## Deployment Architecture

### Requirements
- Python 3.11 or 3.12
- Environment variables:
  - `OPENAI_API_KEY`
  - `SERPAPI_API_KEY`
  - `SENDGRID_API_KEY`
  - `LANGCHAIN_API_KEY` (optional, for tracing)
  - Email configuration (FROM_EMAIL, TO_EMAIL, SUBJECT)

### Runtime
- Streamlit server (default port 8501)
- Single-process application
- Stateful session management

### Monitoring
- LangSmith integration (optional)
- Print statements for debugging
- Streamlit built-in logging

