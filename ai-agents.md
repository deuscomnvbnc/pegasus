# AI Agents Documentation

## Agent Architecture Overview

The AI Travel Agent implements a **graph-based agent architecture** using LangGraph, which provides a structured, stateful approach to multi-step LLM workflows with tool integration.

## Agent Components

### 1. Agent Class Structure

```python
class Agent:
    def __init__(self):
        self._tools: Dict[str, Tool]           # Tool registry
        self._tools_llm: ChatOpenAI            # LLM with bound tools
        self.graph: CompiledStateGraph         # Executable state machine
```

### 2. State Definition

#### AgentState
```python
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
```

**Key Characteristics**:
- **Type**: TypedDict for type safety
- **Messages Field**: Annotated list that accumulates messages
- **Operator**: `operator.add` ensures messages append (don't replace)
- **Message Types Supported**:
  - `HumanMessage`: User inputs
  - `AIMessage`: LLM responses
  - `ToolMessage`: Tool execution results
  - `SystemMessage`: System prompts

**State Evolution Example**:
```
Initial: messages = []
After user input: messages = [HumanMessage("Find flights...")]
After LLM: messages = [..., AIMessage(tool_calls=[...])]
After tools: messages = [..., ToolMessage(content="Flight data")]
```

## Graph Nodes (Processing Units)

### Node 1: `call_tools_llm`

**Purpose**: LLM-based decision making and tool orchestration

**Implementation**:
```python
def call_tools_llm(self, state: AgentState):
    messages = state['messages']
    messages = [SystemMessage(content=TOOLS_SYSTEM_PROMPT)] + messages
    message = self._tools_llm.invoke(messages)
    return {'messages': [message]}
```

**Process Flow**:
1. Retrieves current message history from state
2. Prepends system prompt with travel agency instructions
3. Invokes GPT-4o with bound tools (flights_finder, hotels_finder)
4. LLM analyzes query and decides:
   - Which tools to call (if any)
   - What parameters to pass
   - Whether it has enough information to respond
5. Returns AIMessage (may contain tool_calls)

**LLM Configuration**:
- Model: `gpt-4o`
- Temperature: Default (~0.7)
- Tools: Bound via `.bind_tools(TOOLS)`
- Function Calling: Enabled

**System Prompt Guidance**:
- Act as smart travel agency
- Make multiple calls if needed
- Include links, logos, prices in output
- Use current year for context

### Node 2: `invoke_tools`

**Purpose**: Execute tool calls against external APIs

**Implementation**:
```python
def invoke_tools(self, state: AgentState):
    tool_calls = state['messages'][-1].tool_calls
    results = []
    for t in tool_calls:
        print(f'Calling: {t}')
        if not t['name'] in self._tools:
            print('\n ....bad tool name....')
            result = 'bad tool name, retry'
        else:
            result = self._tools[t['name']].invoke(t['args'])
        results.append(ToolMessage(
            tool_call_id=t['id'], 
            name=t['name'], 
            content=str(result)
        ))
    print('Back to the model!')
    return {'messages': results}
```

**Process Flow**:
1. Extracts tool_calls from last AI message
2. Iterates through each tool call
3. Validates tool name exists in registry
4. Executes tool with provided arguments
5. Wraps results in ToolMessage format
6. Returns all results to state

**Error Handling**:
- Invalid tool names → Instructs LLM to retry
- API errors → Captured in tool functions, returned as strings
- Tool call ID tracking for multi-tool scenarios

**Tool Call Structure**:
```python
{
    'id': 'call_abc123',
    'name': 'flights_finder',
    'args': {
        'params': {
            'departure_airport': 'MAD',
            'arrival_airport': 'AMS',
            'outbound_date': '2024-10-01',
            ...
        }
    }
}
```

### Node 3: `email_sender`

**Purpose**: Convert travel information to HTML and send email

**Implementation**:
```python
def email_sender(self, state: AgentState):
    print('Sending email')
    email_llm = ChatOpenAI(model='gpt-4o', temperature=0.1)
    email_message = [
        SystemMessage(content=EMAILS_SYSTEM_PROMPT), 
        HumanMessage(content=state['messages'][-1].content)
    ]
    email_response = email_llm.invoke(email_message)
    print('Email content:', email_response.content)
    
    message = Mail(
        from_email=os.environ['FROM_EMAIL'], 
        to_emails=os.environ['TO_EMAIL'], 
        subject=os.environ['EMAIL_SUBJECT'],
        html_content=email_response.content
    )
    # Send via SendGrid...
```

**Process Flow**:
1. Creates **separate LLM instance** for email generation
2. Uses specialized email system prompt with HTML examples
3. Converts last AI message (travel info) → HTML
4. Constructs SendGrid email object
5. Sends email and logs response

**Why Separate LLM?**:
- **Lower temperature** (0.1) for consistent formatting
- **Different task**: Transformation vs. reasoning
- **Clean separation** of concerns

**Email Template System**:
- Provides detailed HTML example in prompt
- Includes structure for flights and hotels
- Ensures proper DOCTYPE, images, links

## Graph Edges & Routing

### Conditional Edge: `exists_action`

**Implementation**:
```python
@staticmethod
def exists_action(state: AgentState):
    result = state['messages'][-1]
    if len(result.tool_calls) == 0:
        return 'email_sender'
    return 'more_tools'
```

**Routing Logic**:
```
call_tools_llm → exists_action
                      ↓
              [Check tool_calls]
                      ↓
         ┌────────────┴────────────┐
         │                         │
    Has tools?                 No tools?
         │                         │
         ↓                         ↓
   invoke_tools             email_sender
```

### Static Edges

**Edge**: `invoke_tools → call_tools_llm`
- **Purpose**: Loop back for LLM to process tool results
- **Effect**: Enables multi-turn tool use
- **Example**: LLM can analyze flight results, then request hotel data

**Edge**: `email_sender → END`
- **Purpose**: Terminal state after email sent
- **Effect**: Conversation complete

## Human-in-the-Loop Pattern

### Implementation

```python
self.graph = builder.compile(
    checkpointer=memory, 
    interrupt_before=['email_sender']
)
```

**How It Works**:

1. **First Invocation** (from Streamlit):
   ```python
   result = agent.graph.invoke({'messages': [user_message]}, config)
   # Graph executes until email_sender, then PAUSES
   ```

2. **State Persisted**:
   - Checkpointer saves state with thread_id
   - User sees results in UI
   - Agent awaits approval

3. **Second Invocation** (after approval):
   ```python
   agent.graph.invoke(None, config={'thread_id': same_thread_id})
   # Graph RESUMES from email_sender node
   ```

**Benefits**:
- ✅ User reviews travel options before committing
- ✅ No accidental email sends
- ✅ State preserved across UI interactions
- ✅ Can modify email parameters before sending

## Agent Initialization

### Graph Construction Process

```python
def __init__(self):
    # 1. Setup tools
    self._tools = {t.name: t for t in TOOLS}
    self._tools_llm = ChatOpenAI(model='gpt-4o').bind_tools(TOOLS)
    
    # 2. Create graph builder
    builder = StateGraph(AgentState)
    
    # 3. Add nodes
    builder.add_node('call_tools_llm', self.call_tools_llm)
    builder.add_node('invoke_tools', self.invoke_tools)
    builder.add_node('email_sender', self.email_sender)
    
    # 4. Set entry point
    builder.set_entry_point('call_tools_llm')
    
    # 5. Define edges
    builder.add_conditional_edges(
        'call_tools_llm', 
        Agent.exists_action, 
        {'more_tools': 'invoke_tools', 'email_sender': 'email_sender'}
    )
    builder.add_edge('invoke_tools', 'call_tools_llm')
    builder.add_edge('email_sender', END)
    
    # 6. Compile with checkpoint
    memory = MemorySaver()
    self.graph = builder.compile(
        checkpointer=memory, 
        interrupt_before=['email_sender']
    )
```

### Graph Visualization

The agent prints its own Mermaid diagram on initialization (line 140), which shows the complete state machine structure.

## Tool Integration Architecture

### LangChain Tool Decorator

```python
@tool(args_schema=FlightsInputSchema)
def flights_finder(params: FlightsInput):
    '''Find flights using the Google Flights engine.'''
    # Implementation...
```

**Decorator Benefits**:
- Auto-generates tool schema for LLM
- Type validation via Pydantic
- Standardized error handling
- Seamless LangChain integration

### Tool Schema Generation

From Pydantic models:
```python
FlightsInput → JSON Schema → LLM Tool Description
```

LLM receives:
```json
{
  "name": "flights_finder",
  "description": "Find flights using the Google Flights engine.",
  "parameters": {
    "type": "object",
    "properties": {
      "departure_airport": {
        "type": "string",
        "description": "Departure airport code (IATA)"
      },
      ...
    }
  }
}
```

## Multi-Agent Considerations

### Current: Single Agent
- One state machine
- Two LLM instances (different purposes)
- Shared state

### Could Extend To:
- **Specialist Agents**: Separate agents for flights, hotels, itinerary
- **Hierarchical Structure**: Coordinator agent + specialist agents
- **Parallel Execution**: Multiple agents working simultaneously

## Agent Patterns Demonstrated

### 1. **ReAct Pattern** (Reasoning + Acting)
```
Thought: User wants flights from MAD to AMS
Action: Call flights_finder tool
Observation: [Flight results]
Thought: Now I need hotels in Amsterdam
Action: Call hotels_finder tool
Observation: [Hotel results]
Thought: I have all info, format response
```

### 2. **Tool Use Pattern**
- LLM autonomously decides which tools to call
- Extracts parameters from natural language
- Handles tool results and continues reasoning

### 3. **State Persistence Pattern**
- Checkpointer enables pause/resume
- Thread-based conversation tracking
- Resumable workflows

### 4. **Human-in-the-Loop Pattern**
- Strategic interruption points
- User approval gates
- State preservation across interactions

## Agent Communication Protocol

### Message Flow
```
User → HumanMessage
  ↓
LLM → AIMessage(tool_calls=[...])
  ↓
Tool → ToolMessage(content="Results")
  ↓
LLM → AIMessage(content="Formatted response")
  ↓
[INTERRUPT]
  ↓
User Approval
  ↓
LLM → AIMessage(content="HTML email")
  ↓
Email Service
```

### State Transitions

**State Update Mechanism**:
```python
# Node returns dict of updates
return {'messages': [new_message]}

# operator.add merges into state
state['messages'] = old_messages + [new_message]
```

## Agent Capabilities

### Supported Operations
1. ✅ Natural language query understanding
2. ✅ Multi-step planning (flights first, then hotels)
3. ✅ Parameter extraction from free text
4. ✅ Parallel tool calling (both tools simultaneously)
5. ✅ Result aggregation and formatting
6. ✅ HTML generation with styling
7. ✅ Email delivery with error handling

### Limitations
1. ❌ No booking capability (read-only)
2. ❌ No payment processing
3. ❌ Limited to SerpAPI data availability
4. ❌ Single conversation thread per session
5. ❌ In-memory state (lost on restart)

## Agent Debugging & Observability

### Built-in Debugging
- Print statements at key transition points
- Mermaid diagram output on initialization
- Tool call logging in console

### LangSmith Integration
Environment variables for tracing:
```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=ai_travel_agent
LANGCHAIN_API_KEY=your_key
```

### State Inspection
- Access via `graph.get_state(config)`
- View message history
- Examine checkpoint data

## Agent Evolution & Extensibility

### Adding New Tools
```python
# 1. Define tool function with @tool decorator
@tool(args_schema=ActivitiesInputSchema)
def activities_finder(params: ActivitiesInput):
    # Implementation
    pass

# 2. Add to TOOLS list
TOOLS = [flights_finder, hotels_finder, activities_finder]

# 3. Agent automatically binds new tool
```

### Adding New Nodes
```python
# 1. Add node method to Agent class
def booking_handler(self, state: AgentState):
    # Implementation
    pass

# 2. Register in graph builder
builder.add_node('booking_handler', self.booking_handler)

# 3. Define edges
builder.add_edge('email_sender', 'booking_handler')
```

### Modifying Behavior
- **System Prompts**: Adjust `TOOLS_SYSTEM_PROMPT` or `EMAILS_SYSTEM_PROMPT`
- **LLM Models**: Change from GPT-4o to Claude, etc.
- **Routing Logic**: Modify `exists_action` conditional
- **State Schema**: Extend AgentState with new fields

## Advanced Agent Patterns

### Pattern 1: Tool Chaining
The agent can chain tools based on results:
```
User: "Find cheap flights to Paris and nearby hotels"
  ↓
flights_finder(destination="Paris")
  ↓
[LLM sees Paris airport code is CDG]
  ↓
hotels_finder(location="Paris, near CDG")
```

### Pattern 2: Error Recovery
```python
if not t['name'] in self._tools:
    result = 'bad tool name, retry'
```
- LLM receives error message
- Can correct and retry
- Self-healing behavior

### Pattern 3: Iterative Refinement
The loop structure enables:
```
User Query → Call Tool → Review Results → Call Another Tool → 
Format Response → Present to User
```

## Agent Configuration

### LLM Binding
```python
self._tools_llm = ChatOpenAI(model='gpt-4o').bind_tools(TOOLS)
```

**What `.bind_tools()` Does**:
- Converts tool schemas to OpenAI function format
- Enables function calling API
- LLM receives tool descriptions in every call
- Automatic parameter validation

### Checkpoint Configuration
```python
memory = MemorySaver()
self.graph = builder.compile(
    checkpointer=memory,
    interrupt_before=['email_sender']
)
```

**Checkpointer Features**:
- Saves state after each node execution
- Keyed by thread_id
- Enables time-travel debugging
- Supports pause/resume workflows

## Agent Execution Model

### Synchronous Execution
- Blocks until completion or interrupt
- Sequential node processing
- Streamlit handles async UI updates

### Execution Context
```python
config = {'configurable': {'thread_id': thread_id}}
result = agent.graph.invoke({'messages': messages}, config=config)
```

**Config Object**:
- `thread_id`: Identifies conversation
- Can include: recursion_limit, callbacks, tags

### Invoke vs Stream
Current: `invoke()` (blocking)
Alternative: `stream()` (yields updates)

## Agent State Machine Formal Definition

### States
- **S0**: Initial (no messages)
- **S1**: After user input
- **S2**: After LLM decision
- **S3**: After tool execution
- **S4**: After email generation
- **SF**: Final (end)

### Transitions
```
S0 --[user_input]--> S1
S1 --[call_tools_llm]--> S2
S2 --[has_tools]--> S3
S3 --[invoke_tools]--> S1  (loop)
S2 --[no_tools]--> S4
S4 --[email_sender]--> SF
```

### Interrupts
- At S4 (before email_sender)
- Requires external trigger to continue
- State preserved at checkpoint

## Agent Best Practices Demonstrated

### 1. **Separation of Concerns**
- Tool logic separated from agent logic
- UI layer isolated from business logic
- Different LLMs for different tasks

### 2. **Explicit State Management**
- TypedDict for type safety
- Immutable state updates (functional pattern)
- Clear state schema

### 3. **Error Handling**
- Graceful degradation
- User-friendly error messages
- Retry mechanisms

### 4. **Modularity**
- Tools as independent functions
- Node methods as class methods
- Easy to extend and test

### 5. **User Control**
- Human approval for critical actions
- Transparent decision-making
- Reviewable outputs

## Agent Performance Characteristics

### Execution Time Breakdown
```
User Query (0s)
  ↓
call_tools_llm (1-3s)
  ↓
invoke_tools (2-5s for SerpAPI)
  ↓
call_tools_llm (1-3s to format)
  ↓
[PAUSE for human approval]
  ↓
email_sender (2-4s: LLM + SendGrid)
```

**Total**: ~6-15 seconds (excluding human approval time)

### Optimization Opportunities
- Parallel tool execution (supported by GPT-4o)
- Response streaming for user feedback
- Tool result caching
- Async graph execution

## Agent Monitoring & Debugging

### Debug Outputs
```python
print(self.graph.get_graph().draw_mermaid())  # Graph structure
print(f'Calling: {t}')                         # Tool execution
print('Back to the model!')                    # Flow control
print('Email content:', email_response.content) # Email preview
```

### State Inspection
```python
# Get current state
current_state = graph.get_state(config)

# Access messages
messages = current_state.values['messages']

# View next node
next_node = current_state.next
```

### LangSmith Tracing
When enabled, captures:
- Every LLM call
- Tool invocations
- Latency metrics
- Token usage
- Error traces

## Agent Comparison with Traditional Approaches

### Traditional Chatbot
```
User Input → LLM → Response
```
- No tools
- No state persistence
- Single-turn interactions

### This Agent
```
User Input → State Machine → Tool Calls → Multi-turn Reasoning → 
Approval Gate → Email Generation → Complete
```
- Stateful
- Tool-augmented
- Multi-step workflows
- Human oversight

## Future Agent Enhancements

### Potential Extensions
1. **Multi-Modal Tools**: Image analysis for destination research
2. **Booking Integration**: Actual reservation capability
3. **Budget Optimization**: Price comparison and optimization
4. **Itinerary Planning**: Day-by-day activity scheduling
5. **Real-time Updates**: Flight status monitoring
6. **Multi-Destination**: Complex trip planning
7. **Preference Learning**: Remember user preferences
8. **Collaborative Planning**: Multiple users in one thread

