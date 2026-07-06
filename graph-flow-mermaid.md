# Current Graph Flow - Mermaid Diagram

This document shows the current state machine flow of the AI Travel Agent using Mermaid diagrams.

## Current Graph Architecture

```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    __start__([<p>__start__</p>]):::first
    call_tools_llm(call_tools_llm)
    invoke_tools(invoke_tools)
    __end__([<p>__end__</p>]):::last
    
    __start__ --> call_tools_llm;
    invoke_tools --> call_tools_llm;
    call_tools_llm -. &nbsp;more_tools&nbsp; .-> invoke_tools;
    call_tools_llm -.-> __end__;
    
    classDef default fill:#f2f0ff,line-height:1.2
    classDef first fill-opacity:0
    classDef last fill:#bfb6fc
```

## Detailed Node Flow

```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    Start([User Input]):::start
    LLM{call_tools_llm}
    Tools[invoke_tools]
    Final([Complete]):::final
    
    Start --> LLM
    LLM -->|"Has tool_calls"| Tools
    LLM -->|"No tool_calls"| Final
    Tools --> LLM
    
    classDef start fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef final fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px
    classDef process fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
```

## Current Flow Examples

### Example 1: Simple Query (No Tools Needed)
```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit UI
    participant G as Graph
    participant LLM as GPT-4o
    
    U->>UI: "What dates would you like to travel?"
    UI->>G: Start graph execution
    G->>LLM: call_tools_llm (no tools needed)
    LLM-->>G: Response (no tool_calls)
    G->>G: exists_action() → END
    G-->>UI: Graph complete
    UI->>U: Show "✅ Complete!" + Response
```

### Example 2: Travel Query (Tools Needed)
```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit UI
    participant G as Graph
    participant LLM as GPT-4o
    participant T as Tools (SerpAPI)
    
    U->>UI: "Find flights from NYC to LAX"
    UI->>G: Start graph execution
    G->>LLM: call_tools_llm
    LLM-->>G: Response with tool_calls (flights_finder)
    G->>G: exists_action() → invoke_tools
    G->>T: Execute flights_finder
    T-->>G: Flight results
    G->>LLM: call_tools_llm (with results)
    LLM-->>G: Final response (no tool_calls)
    G->>G: exists_action() → END
    G-->>UI: Graph complete
    UI->>U: Show "✅ Complete!" + Results + Email UI
```

## Current Limitations

### Missing HITL Support
```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    Start([User Input]):::start
    LLM{call_tools_llm}
    Question[LLM asks question]
    Final([Graph Ends]):::final
    User[User Response]
    
    Start --> LLM
    LLM -->|"Needs clarification"| Question
    Question --> Final
    User -.->|"No way to continue"| LLM
    
    classDef start fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef final fill:#ffebee,stroke:#c62828,stroke-width:2px
    classDef missing fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,stroke-dasharray: 5 5
```

**Problem**: When LLM asks a question, the graph immediately ends instead of waiting for user input.

## Conditional Edge Logic

### Current `exists_action` Function
```python
@staticmethod
def exists_action(state: AgentState):
    result = state['messages'][-1]
    if len(result.tool_calls) == 0:
        return END  # Graph completes
    return 'more_tools'  # Go to invoke_tools
```

### Decision Tree
```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    LLM[call_tools_llm]:::process
    Decision{exists_action}
    Tools[invoke_tools]:::process
    Complete[END]:::final
    
    LLM --> Decision
    Decision -->|"len(tool_calls) == 0"| Complete
    Decision -->|"len(tool_calls) > 0"| Tools
    Tools --> LLM
    
    classDef process fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef final fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px
```

## State Transitions

### Message Flow Through Graph
```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph LR;
    HM[HumanMessage]:::user
    SM[SystemMessage]:::system
    AM1[AIMessage with tool_calls]:::ai
    TM[ToolMessage]:::tool
    AM2[AIMessage final response]:::ai
    
    HM --> SM
    SM --> AM1
    AM1 --> TM
    TM --> AM2
    
    classDef user fill:#e3f2fd,stroke:#1976d2
    classDef system fill:#f3e5f5,stroke:#7b1fa2
    classDef ai fill:#e8f5e8,stroke:#388e3c
    classDef tool fill:#fff3e0,stroke:#f57c00
```

## Current Graph State Detection

### UI Status Mapping
```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    State[graph.get_state]:::process
    Check{Check next_nodes}
    Complete[Complete]:::success
    Processing[Processing]:::warning
    
    State --> Check
    Check -->|"next_nodes is empty"| Complete
    Check -->|"next_nodes has items"| Processing
    
    classDef process fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef success fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px
    classDef warning fill:#fff8e1,stroke:#f9a825,stroke-width:2px
```

## Next Steps: Required HITL Implementation

The current graph needs to be enhanced to support Human-in-the-Loop scenarios as outlined in the TODO.md and query-examples.md files.

### Proposed HITL Architecture
```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    Start([User Input]):::start
    LLM{call_tools_llm}
    Tools[invoke_tools]:::process
    HITL[hitl_node]:::hitl
    Error[error_node]:::error
    Final([Complete]):::final
    
    Start --> LLM
    LLM -->|"Has tool_calls"| Tools
    LLM -->|"Needs clarification"| HITL
    LLM -->|"Unsupported query"| Error
    LLM -->|"Final response"| Final
    Tools --> LLM
    HITL -->|"User responds"| LLM
    Error --> Final
    
    classDef start fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef final fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px
    classDef process fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef hitl fill:#e8f5e8,stroke:#388e3c,stroke-width:2px
    classDef error fill:#ffebee,stroke:#c62828,stroke-width:2px
```

This would enable:
- ✅ Multi-turn conversations
- ✅ User clarification requests
- ✅ Error handling for unsupported queries
- ✅ Proper interrupt/resume functionality
