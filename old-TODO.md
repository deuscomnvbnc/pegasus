# TODO: Streaming Output & Modern UI Implementation

## Overview
This document outlines tasks for implementing major improvements:
1. **✅ Streaming Output**: Replace `invoke()` with `stream()` for real-time response updates - **COMPLETE**
2. **⏳ Output Quality**: Add booking links and inline logos for better UX - **NEW (High Priority)**
3. **⏳ Modern UI**: Redesign using Streamlit's chat interface pattern - **Pending**

## 📊 Progress Summary

### ✅ Completed Features
- **Feature 1: Streaming Output** - All 7 tasks complete
  - Real-time status updates
  - Progressive result display
  - Email generation streaming
  - Error handling

### ✅ Recently Completed
- **Feature 1.5: Output Quality Improvements** (COMPLETED - 100% complete)
  - ✅ Direct booking links for flights
  - ✅ Inline airline logos with smart mapping
  - ✅ Hotel booking links and image thumbnails
  - ✅ Enhanced visual formatting and system prompts

### 🔜 Up Next
- **Feature 2: HITL (Human-in-the-Loop) Workflow Implementation** (NEW - High Priority)
  - Add HITL node to graph
  - Implement interrupt mechanism
  - Support multi-turn conversations
  - Add error handling states
- **Feature 3: Modern UI Implementation**
  - Feedback controls
  - Visual polish
  - Loading states
  - Debug mode

### 🚨 Open P0 Bugfix
- Email button does nothing (diagnosed and documented below) — to be fixed next.

---

## 🧭 P0 UI/UX: Human-in-the-loop (HITL) Streaming Issues

User observations from screenshots during HITL prompts:

- Placeholder input shows "Describe your travel plans..." while model is asking a question
- Status shows "✅ Complete!" even when the agent is waiting for user input
- Email prompt appears before full results are returned (should appear only after final answer with flights/hotels)
- Duplicate assistant content is rendered during processing (two versions of the same text)

### Root Cause Analysis
**Current approach is fundamentally flawed**: The UI is trying to parse message content to determine status, but this is unreliable and doesn't reflect the actual graph state.

**Correct approach**: Use LangGraph's actual state to determine UI status:
- Check `graph.get_state(config)` to get current graph state
- Use the `next` field to see what node is pending
- Map graph states to appropriate UI status messages

### Tasks
- [x] Remove placeholder text from chat input (completed)
- [x] Fix status detection for flight details (completed) 
- [x] Fix HITL status detection (completed - but using wrong approach)
- [ ] **IMPLEMENT PROPER GRAPH STATE DETECTION** (NEW - High Priority)
  - Replace message content parsing with `graph.get_state(config)` checking
  - Map graph states to UI status: `complete`, `awaiting_email_approval`, `processing`
  - Use `current_state.next` to determine what the graph is waiting for
- [ ] Decouple email sending from graph completely (NEW - High Priority)
  - Email sending should be stateless operation, separate from graph execution
  - Remove `interrupt_before=['email_sender']` from graph compilation
  - Handle email sending as standalone function call from UI
  - Graph should complete after travel results, not pause for email approval
- [ ] Delay email UI until final result is produced
  - Show email input/button only when graph state is `complete`
  - No more checking message content for questions
- [ ] Deduplicate assistant message rendering during streaming
  - Ensure only one source renders content (either the streaming placeholder OR final write), not both
  - Filter or coalesce identical content updates; avoid writing the same chunk twice

### Acceptance Criteria (Updated)
- **Graph state determines UI status**: Use `graph.get_state(config)` instead of parsing message content
- **Status mapping**: 
  - Graph `complete` → "✅ Complete!"
  - Graph `awaiting_email_approval` → "❓ Awaiting your input" 
  - Graph `processing` → Processing status during tool calls
- **Email decoupling**: Email sending is completely separate from graph execution
- **Email UI timing**: Show email button only when graph state is `complete`
- **No content parsing**: UI status based on graph state, not message content analysis
- **Clean message rendering**: Each assistant message appears once; no duplicate paragraphs

---

## 🤖 Feature 2: HITL (Human-in-the-Loop) Workflow Implementation

### Problem Analysis
The current graph architecture doesn't support Human-in-the-Loop scenarios. Based on the query examples in `query-examples.md`, we need to implement:

1. **Multi-turn conversations** - Ability to ask clarifying questions
2. **Interrupt mechanism** - Pause graph execution for user input
3. **HITL node** - Dedicated node for handling user interactions
4. **Error handling** - Proper error states and user feedback

### Current Limitations
- ❌ Graph ends immediately after LLM asks a question
- ❌ No way to pause execution for user input
- ❌ No multi-turn conversation support
- ❌ No error handling for unsupported queries

### Required Tasks

#### Task 2.1: Add HITL Node to Graph
- [ ] Create `hitl_node` that handles user interaction
- [ ] Add interrupt mechanism to pause graph execution
- [ ] Implement state preservation during interrupts
- [ ] Add user input validation and processing

#### Task 2.2: Update Conditional Edge Logic
- [ ] Modify `exists_action` to route to HITL when questions are asked
- [ ] Add routing logic: `call_tools_llm` → `invoke_tools` OR `hitl_node` OR `END`
- [ ] Handle different conversation states (question, answer, complete, error)

#### Task 2.3: Implement Multi-turn Conversation Support
- [ ] Add conversation state tracking
- [ ] Handle user responses to clarifying questions
- [ ] Support multiple back-and-forth interactions
- [ ] Maintain context across conversation turns

#### Task 2.4: Add Error Handling States
- [ ] Detect unsupported queries (non-travel related)
- [ ] Add error node for handling invalid inputs
- [ ] Implement graceful error messages
- [ ] Route to error state when appropriate

#### Task 2.5: Update UI for HITL Support
- [ ] Modify status detection for HITL states
- [ ] Show "❓ Awaiting your input" during interrupts
- [ ] Handle user input during graph pauses
- [ ] Resume graph execution after user responds

### Expected New Graph Architecture

```
call_tools_llm → [Decision] → invoke_tools OR hitl_node OR error_node OR END
     ↑              ↓
     └──────────────┘
invoke_tools → call_tools_llm
hitl_node → [User Input] → call_tools_llm
error_node → END
```

### Implementation Priority
1. **P0**: Add HITL node and interrupt mechanism
2. **P1**: Update conditional logic and routing
3. **P2**: Add error handling and validation
4. **P3**: Enhance UI for HITL support

---

## 🏗️ Architectural Changes Required

### 1. Graph State-Based UI Status Detection

**Current (Wrong)**:
```python
# Parsing message content to guess status
if '?' in content and 'flight' not in content:
    status = "awaiting input"
```

**New (Correct)**:
```python
# Using actual graph state
current_state = graph.get_state(config)
if current_state.next == ['email_sender']:
    status = "awaiting_email_approval"
elif not current_state.next:
    status = "complete"
else:
    status = "processing"
```

### 2. Email Decoupling Architecture

**Current Architecture**:
```
Graph: call_tools_llm → invoke_tools → call_tools_llm → [INTERRUPT] → email_sender
UI: Waits for graph to complete email sending
```

**New Architecture**:
```
Graph: call_tools_llm → invoke_tools → call_tools_llm → END (complete)
UI: Handles email sending independently as stateless operation
```

**Benefits**:
- ✅ Graph completes cleanly after travel results
- ✅ Email sending is stateless and independent
- ✅ UI can handle email errors without affecting graph state
- ✅ Simpler state management
- ✅ Better separation of concerns

---

## 🚨 P0 Bugfix: Email button does nothing (Highest Priority)

### Problem
- After results are shown, entering an email and clicking "Email These Results" appears to do nothing.

### Likely Root Cause
- The agent graph is compiled with `interrupt_before=['email_sender']` in `agents/agent.py`.
- The `send_email()` function in `app.py` calls `agent.graph.stream(None, config=..., stream_mode="values")` but does not resume past the interrupt.
- Result: the graph halts before `email_sender` and never sends the email.

### Tasks
- [ ] Update `send_email()` to resume the graph after interrupt using one of (or keep decoupled and ensure UI callback executes reliably):
  - Call `agent.graph.invoke(None, config=...)` to continue past `email_sender` directly, or
  - Use `agent.graph.stream(..., stream_mode="values")` to reach the interrupt and then call `agent.graph.invoke(None, config=...)` to resume, or
  - Remove/adjust `interrupt_before=['email_sender']` if no manual confirmation is needed.
- [ ] Verify `FROM_EMAIL`, `TO_EMAIL`, and `EMAIL_SUBJECT` are correctly set before resume.
- [ ] Add success/error feedback in UI after send attempt.
- [ ] Log/sendgrid response code for debugging.
- [x] Add unit tests for email flow (`tests/test_email.py`).

### Acceptance Criteria
- Clicking the button sends an email (SendGrid 2xx) and shows a success message.
- Errors are surfaced with actionable messages (missing API key, invalid email, etc.).
- Works both locally and on Fly.io.

---

## 🎯 Feature 1: Implement Streaming Output

### Understanding LangGraph Streaming
LangGraph supports streaming at multiple levels:
- Node-level streaming (yields after each node execution)
- Token-level streaming (yields tokens as LLM generates them)
- Event streaming (detailed execution events)

### Tasks

#### Task 1.1: Update Agent Graph Invocation
- [x] Replace `graph.invoke()` with `graph.stream()` in `app.py`
- [x] Update `process_query()` function to handle streaming responses
- [x] Handle streaming format: `stream()` yields state updates, not final result
- [x] Test both initial query and email resume flows

**Files to modify**: `app.py` (lines 99)

**Current code**:
```python
result = st.session_state.agent.graph.invoke({'messages': messages}, config=config)
```

**New approach**:
```python
for chunk in st.session_state.agent.graph.stream({'messages': messages}, config=config):
    # Process each chunk
```

#### Task 1.2: Implement Streamlit Write Stream
- [x] Use `st.write_stream()` for real-time display (implemented with st.status() and placeholder)
- [x] Create generator function that yields chunks from LangGraph
- [x] Handle different chunk types (node updates, LLM tokens, tool calls)
- [x] Ensure final state is captured correctly

**Reference from example**:
```python
response = st.write_stream(response_gen)
```

#### Task 1.3: Handle Multi-Node Streaming
- [x] Display updates as agent moves through nodes
- [x] Show when tools are being called
- [x] Display tool results as they come in
- [x] Format each node's output appropriately

**Streaming flow**:
```
User query
  ↓ [stream: "Analyzing query..."]
call_tools_llm node
  ↓ [stream: "Calling flights_finder..."]
invoke_tools node
  ↓ [stream: "Searching flights..."]
  ↓ [stream: Flight results]
call_tools_llm node
  ↓ [stream: "Calling hotels_finder..."]
invoke_tools node
  ↓ [stream: "Searching hotels..."]
  ↓ [stream: Hotel results]
call_tools_llm node
  ↓ [stream: Final formatted response]
```

#### Task 1.4: Add Status Indicators
- [x] Show spinner during each processing phase
- [x] Display status messages ("Searching flights...", "Finding hotels...", etc.)
- [x] Use `st.status()` for collapsible detailed logs
- [x] Add progress indication

**Implementation ideas**:
```python
with st.status("Searching for travel options...") as status:
    for chunk in stream:
        if 'invoke_tools' in chunk:
            status.update(label="Calling external APIs...")
        if 'call_tools_llm' in chunk:
            status.update(label="Processing results...")
```

#### Task 1.5: Stream Email Generation
- [x] Apply streaming to email_sender node
- [x] Show HTML generation in real-time
- [x] Display "Converting to email format..." status
- [x] Stream email sending confirmation

#### Task 1.6: Handle Streaming Errors
- [x] Catch exceptions during streaming
- [x] Display partial results if stream interrupted
- [x] Provide retry mechanism (via error message with retry hint)
- [x] Clean up state on streaming errors

#### Task 1.7: Optimize Token-Level Streaming
- [x] Configure LLM for streaming mode
- [x] Use `stream_mode="updates"` or `stream_mode="values"` (using "values")
- [x] Test different streaming modes for best UX
- [x] Balance between granularity and performance

**LangGraph streaming modes**:
- `"values"`: Yields full state after each node
- `"updates"`: Yields only state updates
- `"messages"`: Yields individual messages
- `"events"`: Detailed event stream

**Recommended**: Start with `"values"` or `"updates"`

---

## 🔗 Feature 1.5: Flight & Hotel Output Improvements ✅

### Issue Identified
Current flight results lack actionable booking links and airline logos are not displayed inline with airline names.

**Example Current Output Problem**:
```
Akasa Air
Departure: 2025-11-07 at 08:10...
Price: $146 USD
Akasa Air Logo  ← Logo appears at bottom, not near name
(No direct booking link)
```

### Tasks

#### Task 1.5.1: Add Direct Flight Booking Links ✅
- [x] Research Google Flights deep linking capabilities
- [x] Investigate if SerpAPI provides booking URLs in response
- [x] Check if we can generate Google Flights search URLs with specific flight parameters
- [x] Test deep link format: `https://www.google.com/travel/flights/booking?...`
- [x] Implement link generation in flights_finder tool
- [x] Update system prompt to ensure LLM includes booking links
- [x] Add "Book Now" or "View on Google Flights" link for each flight
- [x] Verify links open correct flight details page (not just search results)

**Implementation Summary**:
- ✅ Created `generate_google_flights_url()` function to build search URLs
- ✅ Enhanced flights_finder to add `google_flights_url` to each flight result
- ✅ Added support for `booking_token` if provided by SerpAPI
- ✅ Updated TOOLS_SYSTEM_PROMPT with explicit booking link instructions
- ✅ Returns structured data with booking_instructions for LLM

**Priority**: P1 (High) - Critical for user experience  
**Status**: ✅ COMPLETE

#### Task 1.5.2: Display Airline Logos Inline with Airline Names ✅
- [x] Research SerpAPI response to confirm logo URLs are available
- [x] Update output format to show logo immediately after airline name
- [x] Modify system prompt to format as: `[Airline Logo] Airline Name` or `Airline Name [Logo]`
- [x] Test logo rendering in Streamlit markdown
- [x] Consider using HTML img tags for better control
- [x] Ensure logos are properly sized (small icon, not full size)
- [x] Handle cases where logo URL is missing/broken

**Implementation Summary**:
- ✅ Enhanced `flights_finder` to extract airline codes (QP, 6E, AI) from flight numbers
- ✅ Added `airline_logo_md` field with ready-to-render HTML snippets (20×20px)
- ✅ Updated system prompt to use actual HTML snippets instead of placeholders
- ✅ Added UI-side post-processor to handle placeholder replacement and smart airline mapping
- ✅ Airline logos now appear inline next to airline names

**Priority**: P2 (Medium) - Visual enhancement  
**Status**: ✅ COMPLETE

#### Task 1.5.3: Apply Same Improvements to Hotels ✅
- [x] Add direct booking links for hotels
- [x] Research hotel booking URL patterns (Google Hotels, hotel websites)
- [x] Display hotel logos/images inline with hotel names
- [x] Test with various hotel chains

**Implementation Summary**:
- ✅ Enhanced `hotels_finder` to add `booking_link` (uses SerpAPI link or Google Hotels search fallback)
- ✅ Added `image_url` extraction from photos/thumbnail fields
- ✅ Added `image_md` field with ready-to-render HTML snippets (64×64px)
- ✅ Updated system prompt to use hotel image snippets
- ✅ Added UI-side post-processor to constrain hotel image sizes
- ✅ Hotel images now appear as small thumbnails next to hotel names

**Priority**: P2 (Medium)  
**Status**: ✅ COMPLETE

#### Task 1.5.4: Update System Prompts ✅
- [x] Update TOOLS_SYSTEM_PROMPT in agent.py to emphasize booking links
- [x] Add explicit instruction: "Always include direct booking links for flights and hotels"
- [x] Add formatting instruction for inline logos
- [x] Test prompt changes with various queries

**Implementation Summary**:
- ✅ Updated `TOOLS_SYSTEM_PROMPT` with explicit booking link instructions
- ✅ Added instructions to prioritize `booking_url` over `google_flights_url` for flights
- ✅ Added instructions to use `airline_logo_md` and `image_md` snippets exactly as provided
- ✅ Added fallback instructions for constructing HTML img tags when snippets aren't available
- ✅ Added pricing display requirements for both flights and hotels

**Priority**: P1 (High) - Critical for consistent output  
**Status**: ✅ COMPLETE

---

## 🎨 Feature 2: Modern Streamlit UI Implementation

### Reference: Streamlit Demo AI Assistant
URL: https://raw.githubusercontent.com/streamlit/demo-ai-assistant/refs/heads/main/streamlit_app.py

### Key UI Patterns to Adopt

#### Task 2.1: Implement Chat Message Interface
- [ ] Replace text area with `st.chat_input()`
- [ ] Use `st.chat_message()` for message bubbles
- [ ] Separate user and assistant messages visually
- [ ] Remove old input widget code

**Current**: Text area widget  
**New**: Chat input at bottom with message history above

**Reference code**:
```python
# Display messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input at bottom
user_message = st.chat_input("Ask a follow-up...")
```

#### Task 2.2: Redesign Landing Page
- [ ] Create welcome screen for first-time users
- [ ] Add example suggestions using `st.pills()`
- [ ] Show placeholder suggestions before first query
- [ ] Hide suggestions after first interaction

**Example suggestions**:
```python
SUGGESTIONS = {
    "✈️ Weekend getaway": "Find me flights and hotels for a weekend trip to Miami",
    "🏨 Business travel": "I need a hotel in Chicago for a conference next week",
    "🌴 Family vacation": "Plan a family trip to Hawaii for 2 adults and 2 kids",
}
```

**Reference pattern**:
```python
if not has_message_history:
    selected_suggestion = st.pills(
        label="Try these examples",
        options=SUGGESTIONS.keys(),
        key="selected_suggestion",
    )
```

#### Task 2.3: Add Restart/Clear Conversation
- [ ] Add "Restart" button in title row
- [ ] Clear conversation history
- [ ] Reset agent state
- [ ] Return to welcome screen

**Reference code**:
```python
def clear_conversation():
    st.session_state.messages = []
    st.session_state.travel_info = None
    st.session_state.thread_id = None

st.button("Restart", icon=":material/refresh:", on_click=clear_conversation)
```

#### Task 2.4: Implement Feedback Controls
- [ ] Add "How did I do?" feedback widget
- [ ] Use `st.feedback()` with star rating
- [ ] Add optional text feedback
- [ ] Include option to attach chat history
- [ ] Store feedback (future: send to analytics)

**Reference pattern**:
```python
with st.popover("How did I do?"):
    with st.form(key=f"feedback-{message_index}"):
        rating = st.feedback(options="stars")
        details = st.text_area("More information (optional)")
        st.form_submit_button("Send feedback")
```

#### Task 2.5: Update Visual Design
- [ ] Remove custom CSS (use Streamlit defaults)
- [ ] Use modern Streamlit components
- [ ] Add material icons
- [ ] Improve spacing and layout
- [ ] Use `st.container()` with vertical_alignment

**Remove**:
- Custom CSS styling
- Manual HTML div wrappers
- Old-style widgets

**Add**:
- Native Streamlit chat components
- Material icons (`:material/icon_name:`)
- Built-in styling options

#### Task 2.6: Implement Better Session Management
- [ ] Initialize messages list properly
- [ ] Track message history for display
- [ ] Separate display messages from agent state
- [ ] Handle session cleanup better

**Message structure**:
```python
st.session_state.messages = [
    {"role": "user", "content": "Find flights to NYC"},
    {"role": "assistant", "content": "Here are flights..."},
]
```

#### Task 2.7: Add Loading States
- [ ] Use `st.spinner()` for different phases
- [ ] Add "Researching..." spinner
- [ ] Add "Thinking..." spinner  
- [ ] Show "Searching flights..." specific status
- [ ] Show "Finding hotels..." specific status

**Progressive loading**:
```python
with st.spinner("Researching flight options..."):
    # Call flights tool
    
with st.spinner("Finding hotels..."):
    # Call hotels tool
    
with st.spinner("Formatting results..."):
    # Final LLM call
```

#### Task 2.8: Redesign Email Workflow
- [ ] Move email form into chat interface
- [ ] Use `st.dialog()` for email form instead of inline
- [ ] Add email button after results
- [ ] Show email preview before sending
- [ ] Confirmation dialog after send

**New email flow**:
```python
@st.dialog("Send Travel Information via Email")
def show_email_dialog():
    with st.form("email_form"):
        sender = st.text_input("From")
        recipient = st.text_input("To")
        subject = st.text_input("Subject", value="Travel Information")
        
        if st.form_submit_button("Send Email"):
            send_email(sender, recipient, subject, thread_id)
            st.rerun()
```

#### Task 2.9: Improve Error Display
- [ ] Use `st.error()` consistently
- [ ] Add contextual error messages
- [ ] Show retry buttons on errors
- [ ] Display partial results when available

#### Task 2.10: Add Debug Mode
- [ ] Implement `?debug=true` query parameter
- [ ] Show agent state in debug mode
- [ ] Display tool calls and parameters
- [ ] Show streaming chunks
- [ ] Use `st.status()` for collapsible debug info

**Reference pattern**:
```python
DEBUG_MODE = st.query_params.get("debug", "false").lower() == "true"

if DEBUG_MODE:
    with st.status("Debug Information") as status:
        st.json(state_dict)
```

---

## 📋 Implementation Plan

### Phase 1: Streaming Implementation (High Priority) ✅ COMPLETED

#### Week 1: Basic Streaming ✅
- [x] Task 1.1: Update graph invocation to use stream()
- [x] Task 1.2: Implement st.write_stream() integration
- [x] Task 1.6: Add error handling for streaming
- [x] Test basic streaming functionality

**Estimated effort**: 4-6 hours  
**Complexity**: Medium  
**Status**: ✅ COMPLETE

#### Week 2: Enhanced Streaming ✅
- [x] Task 1.3: Handle multi-node streaming
- [x] Task 1.4: Add status indicators
- [x] Task 1.5: Stream email generation
- [x] Task 1.7: Optimize streaming modes

**Estimated effort**: 6-8 hours  
**Complexity**: Medium-High  
**Status**: ✅ COMPLETE

### Phase 1.5: Output Quality Improvements (High Priority) ✅ COMPLETED

#### Week 2.5: Flight & Hotel Output Enhancement
- [x] Task 1.5.1: Research and add direct booking links
- [x] Task 1.5.2: Display airline logos inline with names
- [x] Task 1.5.3: Apply same improvements to hotels
- [x] Task 1.5.4: Update system prompts for better formatting

**Estimated effort**: 4-6 hours  
**Complexity**: Medium  
**Status**: ✅ 100% Complete (4/4 tasks done)

### Phase 2: UI Modernization (Medium Priority)

#### Week 3: Core UI Components
- [x] Task 2.1: Implement chat message interface
- [x] Task 2.2: Redesign landing page (welcome + suggestions)
- [x] Task 2.3: Add restart button
- [x] Task 2.6: Better session management

**Estimated effort**: 6-8 hours  
**Complexity**: Medium

#### Week 4: Enhanced UX
- [ ] Task 2.4: Implement feedback controls
- [ ] Task 2.5: Update visual design
- [ ] Task 2.7: Add loading states
- [x] Task 2.8: Redesign email workflow (dialog and inline email box)

**Estimated effort**: 8-10 hours  
**Complexity**: Medium

#### Week 5: Polish & Debug
- [ ] Task 2.9: Improve error display
- [ ] Task 2.10: Add debug mode
- [ ] End-to-end testing
- [ ] Documentation updates

**Estimated effort**: 4-6 hours  
**Complexity**: Low-Medium

---

## 🛠️ Technical Implementation Details

### Streaming Implementation Deep Dive

#### Option 1: Simple Value Streaming
```python
def process_query_streaming(user_input):
    messages = [HumanMessage(content=user_input)]
    config = {'configurable': {'thread_id': thread_id}}
    
    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        
        for chunk in st.session_state.agent.graph.stream(
            {'messages': messages}, 
            config=config,
            stream_mode="values"
        ):
            # Get latest message
            if 'messages' in chunk:
                latest_msg = chunk['messages'][-1].content
                placeholder.markdown(latest_msg)
                full_response = latest_msg
        
        st.session_state.messages.append({
            "role": "assistant", 
            "content": full_response
        })
```

#### Option 2: Update-Based Streaming
```python
for chunk in agent.graph.stream(input, stream_mode="updates"):
    node_name = list(chunk.keys())[0]
    node_output = chunk[node_name]
    
    if node_name == "invoke_tools":
        st.info("🔧 Calling travel APIs...")
    elif node_name == "call_tools_llm":
        st.info("🤔 Processing results...")
```

#### Option 3: Message Streaming (Token-level)
```python
for chunk in agent.graph.stream(input, stream_mode="messages"):
    if isinstance(chunk[0], AIMessage):
        # Stream individual tokens
        for token in chunk[0].content:
            yield token
```

### Modern Chat UI Implementation

#### Message History Display
```python
# At top of app
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Show feedback only for assistant messages
        if message["role"] == "assistant":
            show_feedback_controls(i)
```

#### Chat Input Pattern
```python
# At bottom of app
user_message = st.chat_input("Describe your travel plans...")

if user_message:
    # Add to history
    st.session_state.messages.append({
        "role": "user",
        "content": user_message
    })
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_message)
    
    # Process and stream response
    with st.chat_message("assistant"):
        response = process_with_streaming(user_message)
        
    # Add to history
    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })
```

#### Welcome Screen Pattern
```python
if "messages" not in st.session_state or len(st.session_state.messages) == 0:
    st.title("✈️ AI Travel Agent")
    
    # Show suggestions
    selected = st.pills(
        "Try these examples:",
        options=TRAVEL_SUGGESTIONS.keys()
    )
    
    if selected:
        user_message = TRAVEL_SUGGESTIONS[selected]
        # Process the suggestion
    
    st.stop()  # Don't show chat interface yet
```

---

## 📁 Files to Modify

### Primary Files

#### `app.py` - Major Refactor
**Changes needed**:
- [ ] Remove custom CSS functions
- [ ] Replace `render_ui()` with chat interface
- [ ] Update `process_query()` to stream
- [ ] Implement message history display
- [ ] Add chat input at bottom
- [ ] Implement welcome screen
- [ ] Add restart button
- [ ] Refactor email form to dialog

**Estimated lines changed**: ~70-100 lines

#### `agents/agent.py` - Minor Updates
**Changes needed**:
- [ ] Ensure LLMs support streaming (already do)
- [ ] Test streaming with bound tools
- [ ] Verify checkpoint compatibility with streaming
- [ ] No major changes needed (graph already supports streaming)

**Estimated lines changed**: 0-10 lines

---

## 🔧 Detailed Task Breakdown

### TASK GROUP A: Streaming Foundation ✅ COMPLETED

#### A1: Research LangGraph Streaming ✅
**Description**: Understand how LangGraph streaming works with tools and interrupts

**Subtasks**:
- [x] Read LangGraph streaming documentation
- [x] Test `stream_mode="values"` in notebook
- [x] Test `stream_mode="updates"` in notebook  
- [x] Test `stream_mode="messages"` in notebook
- [x] Understand how streaming works with interrupts
- [x] Document findings

**Time**: 2 hours  
**Priority**: P0 (Blocking)  
**Status**: ✅ COMPLETE

#### A2: Create Streaming Wrapper ✅
**Description**: Build adapter function that converts LangGraph stream to Streamlit stream

**Implementation**:
```python
def stream_agent_response(user_input, thread_id):
    """Generator that yields response chunks for st.write_stream()"""
    
    messages = [HumanMessage(content=user_input)]
    config = {'configurable': {'thread_id': thread_id}}
    
    last_content = ""
    
    for chunk in st.session_state.agent.graph.stream(
        {'messages': messages},
        config=config,
        stream_mode="values"
    ):
        if 'messages' in chunk and len(chunk['messages']) > 0:
            latest_message = chunk['messages'][-1]
            
            if hasattr(latest_message, 'content'):
                current_content = latest_message.content
                
                # Yield only new content
                if current_content != last_content:
                    # Yield diff or full content
                    yield current_content
                    last_content = current_content
```

**Subtasks**:
- [x] Create generator function
- [x] Handle different chunk formats
- [x] Extract content from chunks
- [x] Yield only new content (incremental)
- [x] Test with simple query

**Time**: 3 hours  
**Priority**: P0  
**Status**: ✅ COMPLETE

#### A3: Update process_query() Function ✅
**Description**: Refactor main query processing to use streaming

**Current flow**:
```python
result = agent.graph.invoke(input, config)
st.write(result['messages'][-1].content)
```

**New flow**:
```python
with st.chat_message("assistant"):
    response = st.write_stream(stream_agent_response(user_input, thread_id))
    
st.session_state.messages.append({"role": "assistant", "content": response})
```

**Subtasks**:
- [x] Replace invoke() with stream()
- [x] Integrate st.write_stream() (using st.status() and placeholder)
- [x] Capture final response
- [x] Update session state
- [x] Test end-to-end

**Time**: 2 hours  
**Priority**: P0  
**Status**: ✅ COMPLETE

#### A4: Add Streaming Status Updates ✅
**Description**: Show what the agent is doing during processing

**Implementation**:
```python
def stream_with_status(user_input, thread_id):
    with st.status("Processing your request...", expanded=True) as status:
        for chunk in agent.graph.stream(...):
            # Update status based on current node
            if 'invoke_tools' in chunk:
                status.update(label="🔍 Searching travel options...")
            elif 'call_tools_llm' in chunk:
                status.update(label="🤖 Analyzing results...")
            
            yield chunk
        
        status.update(label="✅ Complete!", state="complete")
```

**Subtasks**:
- [x] Add status container
- [x] Map nodes to user-friendly labels
- [x] Update status during streaming
- [x] Mark complete when done

**Time**: 2 hours  
**Priority**: P1  
**Status**: ✅ COMPLETE

### TASK GROUP B: Chat UI Implementation

#### B1: Remove Old UI Components
**Description**: Clean up old custom CSS and widgets

**Files to modify**: `app.py`

**Remove**:
- [ ] `render_custom_css()` function
- [ ] Custom CSS styles
- [ ] `render_ui()` function
- [ ] Text area widget
- [ ] "Get Travel Information" button
- [ ] Inline email form (move to dialog)

**Time**: 1 hour  
**Priority**: P0

#### B2: Implement Message Display Loop
**Description**: Show conversation history as chat bubbles

**Implementation**:
```python
# Display all previous messages
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Add feedback for assistant messages
        if message["role"] == "assistant" and i == len(st.session_state.messages) - 1:
            show_feedback_controls(i)
```

**Subtasks**:
- [ ] Initialize messages list in session state
- [ ] Create display loop
- [ ] Style user vs assistant differently
- [ ] Handle message with images/links
- [ ] Test with multiple messages

**Time**: 2 hours  
**Priority**: P0

#### B3: Implement Chat Input
**Description**: Replace text area with modern chat input

**Implementation**:
```python
user_message = st.chat_input("Describe your travel plans...")

if user_message:
    # Add user message to history
    st.session_state.messages.append({
        "role": "user",
        "content": user_message
    })
    
    # Immediately display it
    with st.chat_message("user"):
        st.markdown(user_message)
    
    # Generate response
    thread_id = st.session_state.get('thread_id') or str(uuid.uuid4())
    st.session_state.thread_id = thread_id
    
    # Stream response
    with st.chat_message("assistant"):
        response = st.write_stream(stream_agent_response(user_message, thread_id))
    
    # Save to history
    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })
    
    st.rerun()  # Refresh to show new messages
```

**Subtasks**:
- [ ] Add chat_input at bottom
- [ ] Handle input submission
- [ ] Display user message immediately
- [ ] Trigger agent processing
- [ ] Use st.rerun() for clean update

**Time**: 3 hours  
**Priority**: P0

#### B4: Create Welcome/Landing Screen
**Description**: Show suggestions when no messages exist

**Implementation**:
```python
TRAVEL_SUGGESTIONS = {
    "✈️ Quick weekend trip": "Find me flights and hotels for a weekend getaway to Miami",
    "🏨 Business travel": "I need a hotel in San Francisco next Tuesday for 2 nights",
    "🌴 Family vacation": "Plan a trip to Orlando for 2 adults and 2 kids, staying 5 days",
    "💼 International trip": "I'm traveling to London from NYC for a conference next month",
}

if not st.session_state.messages:
    st.title("✈️🌍 AI Travel Agent 🏨🗺️")
    st.markdown("### Plan your next trip with AI")
    
    st.chat_input("Describe your travel plans...", key="initial_question")
    
    selected = st.pills(
        "Or try these examples:",
        options=TRAVEL_SUGGESTIONS.keys(),
        key="selected_suggestion"
    )
    
    st.stop()  # Don't render chat interface yet
```

**Subtasks**:
- [ ] Design suggestion templates
- [ ] Add pills widget
- [ ] Handle suggestion selection
- [ ] Show before first message only
- [ ] Add branding/imagery

**Time**: 2 hours  
**Priority**: P1

#### B5: Implement Restart Functionality
**Description**: Allow users to start new conversation

**Implementation**:
```python
# In title row
with st.container():
    col1, col2 = st.columns([6, 1])
    with col1:
        st.title("✈️ AI Travel Agent")
    with col2:
        if st.session_state.messages:
            st.button(
                "Restart",
                icon=":material/refresh:",
                on_click=clear_conversation,
                use_container_width=True
            )

def clear_conversation():
    st.session_state.messages = []
    st.session_state.travel_info = None
    st.session_state.thread_id = None
    if 'agent' in st.session_state:
        # Optionally reinitialize agent
        pass
```

**Subtasks**:
- [ ] Add restart button to header
- [ ] Implement clear_conversation()
- [ ] Reset all relevant session state
- [ ] Test state cleanup
- [ ] Verify agent restarts cleanly

**Time**: 1.5 hours  
**Priority**: P1

#### B6: Convert Email Form to Dialog
**Description**: Modern popup dialog instead of inline form

**Implementation**:
```python
@st.dialog("✉️ Send Travel Information", width="medium")
def show_email_dialog(travel_content, thread_id):
    st.markdown("### Email Details")
    
    with st.form("email_form"):
        sender = st.text_input("From", placeholder="your@email.com")
        recipient = st.text_input("To", placeholder="recipient@email.com")
        subject = st.text_input("Subject", value="Travel Information")
        
        # Preview section
        with st.expander("Preview email content"):
            st.markdown(travel_content)
        
        if st.form_submit_button("Send Email", type="primary"):
            if sender and recipient and subject:
                send_email(sender, recipient, subject, thread_id)
                st.success("Email sent!")
                time.sleep(1)
                st.rerun()
            else:
                st.error("Please fill all fields")

# Trigger with button
if st.session_state.travel_info:
    if st.button("📧 Email Results", type="secondary"):
        show_email_dialog(st.session_state.travel_info, st.session_state.thread_id)
```

**Subtasks**:
- [ ] Create dialog function
- [ ] Move email form into dialog
- [ ] Add email button to trigger dialog
- [ ] Add preview section
- [ ] Test email sending from dialog
- [ ] Handle dialog closing

**Time**: 2.5 hours  
**Priority**: P1

#### B7: Add Feedback Widget
**Description**: Let users rate responses

**Implementation**:
```python
def show_feedback_controls(message_index):
    with st.popover("💬 Feedback", use_container_width=False):
        with st.form(key=f"feedback-{message_index}", border=False):
            st.caption("How helpful was this response?")
            rating = st.feedback(options="stars")
            
            comments = st.text_area(
                "Additional comments (optional)",
                placeholder="Tell us more..."
            )
            
            if st.form_submit_button("Submit Feedback"):
                # Store feedback
                if 'feedback' not in st.session_state:
                    st.session_state.feedback = []
                
                st.session_state.feedback.append({
                    'message_index': message_index,
                    'rating': rating,
                    'comments': comments,
                    'timestamp': datetime.datetime.now()
                })
                
                st.success("Thank you for your feedback!")
                st.rerun()
```

**Subtasks**:
- [ ] Create feedback function
- [ ] Add popover widget
- [ ] Implement star rating
- [ ] Add comment field
- [ ] Store feedback in session state
- [ ] (Future) Send to analytics backend

**Time**: 2 hours  
**Priority**: P2

#### B8: Implement Debug Mode
**Description**: Show technical details when ?debug=true

**Implementation**:
```python
# At top of app.py
DEBUG_MODE = st.query_params.get("debug", "false").lower() == "true"

# In process_query()
if DEBUG_MODE:
    with st.status("🔍 Debug Information", expanded=False) as debug_status:
        st.write("**Thread ID:**", thread_id)
        st.write("**Current State:**")
        
        for chunk in agent.graph.stream(...):
            node_name = list(chunk.keys())[0] if chunk else "unknown"
            st.write(f"**Node:** {node_name}")
            st.json(chunk)
            
            yield chunk
        
        debug_status.update(label="✅ Debug Complete", state="complete")
else:
    # Normal streaming without debug
    for chunk in agent.graph.stream(...):
        yield chunk
```

**Subtasks**:
- [ ] Add debug query param check
- [ ] Show debug status container
- [ ] Log each streaming chunk
- [ ] Display state transitions
- [ ] Show tool call parameters
- [ ] Make collapsible

**Time**: 2 hours  
**Priority**: P2

---

## 🧪 Testing Tasks

### Testing Streaming

#### Test 1: Basic Streaming
- [ ] Query with flights only
- [ ] Verify chunks appear progressively
- [ ] Check final result is complete
- [ ] Measure streaming latency

#### Test 2: Multi-Tool Streaming
- [ ] Query with flights + hotels
- [ ] Verify both tool calls stream
- [ ] Check intermediate results shown
- [ ] Verify final aggregated response

#### Test 3: Email Streaming
- [ ] Trigger email generation
- [ ] Verify HTML conversion streams
- [ ] Check SendGrid call streams
- [ ] Verify success message

#### Test 4: Error During Streaming
- [ ] Simulate API failure mid-stream
- [ ] Verify graceful error handling
- [ ] Check partial results visible
- [ ] Test retry mechanism

### Testing Output Improvements

#### Test 4.5: Direct Booking Links
- [ ] Verify all flights include booking links
- [ ] Test links actually open to booking page (not just search)
- [ ] Check links work for different airlines
- [ ] Verify hotel booking links work
- [ ] Test on mobile devices

#### Test 4.6: Inline Logos Display
- [ ] Confirm logos appear next to airline names
- [ ] Check logo sizing is appropriate (not too large)
- [ ] Verify logos load correctly
- [ ] Test with missing/broken logo URLs
- [ ] Check rendering in email HTML output

### Testing New UI

#### Test 5: Chat Interface
- [ ] Send multiple messages
- [ ] Verify message history persists
- [ ] Check scroll behavior
- [ ] Test message formatting

#### Test 6: Welcome Screen
- [ ] Fresh session shows suggestions
- [ ] Click suggestion triggers query
- [ ] Welcome screen disappears after first message
- [ ] Suggestions don't reappear

#### Test 7: Restart Button
- [ ] Click restart mid-conversation
- [ ] Verify all state cleared
- [ ] Check welcome screen returns
- [ ] Verify new thread_id generated

#### Test 8: Email Dialog
- [ ] Open email dialog
- [ ] Fill form fields
- [ ] Send email
- [ ] Verify dialog closes
- [ ] Check email received

---

## 📝 Code Snippets & Examples

### Complete Streaming Implementation Example

```python
def process_query_with_streaming(user_input):
    """Process travel query with streaming output."""
    
    if not user_input:
        st.error("Please enter a travel query.")
        return
    
    try:
        # Generate or retrieve thread_id
        thread_id = st.session_state.get('thread_id') or str(uuid.uuid4())
        st.session_state.thread_id = thread_id
        
        # Create message
        messages = [HumanMessage(content=user_input)]
        config = {'configurable': {'thread_id': thread_id}}
        
        # Display assistant message with streaming
        with st.chat_message("assistant"):
            # Status indicator
            with st.status("Processing your travel request...", expanded=False) as status:
                full_response = ""
                placeholder = st.empty()
                
                # Stream through graph
                for chunk in st.session_state.agent.graph.stream(
                    {'messages': messages},
                    config=config,
                    stream_mode="values"
                ):
                    # Update status based on current state
                    if 'messages' in chunk:
                        latest = chunk['messages'][-1]
                        
                        # Check if it's a tool call
                        if hasattr(latest, 'tool_calls') and latest.tool_calls:
                            tools = [t['name'] for t in latest.tool_calls]
                            status.update(label=f"🔧 Calling: {', '.join(tools)}...")
                        
                        # Check if it's content
                        elif hasattr(latest, 'content') and latest.content:
                            status.update(label="✍️ Formatting response...")
                            full_response = latest.content
                            placeholder.markdown(full_response)
                
                status.update(label="✅ Complete!", state="complete")
            
            # Final display (in case placeholder didn't catch it)
            if not full_response:
                if 'messages' in chunk:
                    full_response = chunk['messages'][-1].content
            
            st.session_state.travel_info = full_response
        
        return full_response
        
    except Exception as e:
        st.error(f'Error: {e}')
        return None
```

### Complete New app.py Structure

```python
import os
import uuid
import datetime
import streamlit as st
from langchain_core.messages import HumanMessage
from agents.agent import Agent

# Configuration
st.set_page_config(
    page_title="AI Travel Agent",
    page_icon="✈️",
    layout="centered"
)

DEBUG_MODE = st.query_params.get("debug", "false").lower() == "true"

TRAVEL_SUGGESTIONS = {
    "✈️ Weekend getaway": "Find flights and hotels for a weekend trip to Miami from NYC",
    "🏨 Business trip": "I need a hotel in Chicago next Tuesday for 3 nights",
    "🌴 Family vacation": "Plan a trip to Disney World for 2 adults and 2 kids in August",
    "💼 International travel": "Find flights from LAX to Tokyo next month",
}

# Initialize agent
@st.cache_resource
def get_agent():
    return Agent()

if 'agent' not in st.session_state:
    st.session_state.agent = get_agent()

if 'messages' not in st.session_state:
    st.session_state.messages = []

# Helper functions
def clear_conversation():
    st.session_state.messages = []
    st.session_state.travel_info = None
    st.session_state.thread_id = None

def stream_agent_response(user_input, thread_id):
    # Implementation from above
    pass

@st.dialog("✉️ Send via Email")
def show_email_dialog():
    # Implementation from above
    pass

# Main UI
with st.container():
    col1, col2 = st.columns([5, 1])
    with col1:
        st.title("✈️ AI Travel Agent")
    with col2:
        if st.session_state.messages:
            st.button(
                "Restart",
                icon=":material/refresh:",
                on_click=clear_conversation
            )

# Welcome screen (no messages yet)
if not st.session_state.messages:
    st.markdown("### Plan your next trip with AI assistance")
    st.chat_input("Describe your travel plans...", key="initial_question")
    
    selected = st.pills(
        "Try these examples:",
        options=TRAVEL_SUGGESTIONS.keys(),
        key="selected_suggestion"
    )
    
    st.caption("Powered by OpenAI, Google Flights, and Google Hotels")
    st.stop()

# Display message history
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
user_message = st.chat_input("Ask a follow-up...")

# Handle suggestions from welcome screen
if 'initial_question' in st.session_state and st.session_state.initial_question:
    user_message = st.session_state.initial_question
    st.session_state.initial_question = None

if 'selected_suggestion' in st.session_state and st.session_state.selected_suggestion:
    user_message = TRAVEL_SUGGESTIONS[st.session_state.selected_suggestion]
    st.session_state.selected_suggestion = None

# Process message
if user_message:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": user_message})
    
    with st.chat_message("user"):
        st.markdown(user_message)
    
    # Generate assistant response
    with st.chat_message("assistant"):
        response = process_query_with_streaming(user_message)
    
    if response:
        st.session_state.messages.append({"role": "assistant", "content": response})
        
        # Show email button
        if st.button("📧 Email These Results", type="secondary"):
            show_email_dialog()
    
    st.rerun()
```

---

## 🎯 Priority Matrix

### Must Do (P0) - Core Functionality ✅ STREAMING COMPLETE
1. ✅ Task A1: Research streaming (Blocking)
2. ✅ Task A2: Create streaming wrapper
3. ✅ Task A3: Update process_query()
4. [ ] Task B1: Remove old UI
5. [ ] Task B2: Message display loop
6. [ ] Task B3: Chat input

**Total Time**: ~13 hours  
**Streaming Status**: ✅ 3/3 COMPLETE  
**UI Status**: ⏳ 0/3 Pending  
**Goal**: Get basic streaming + chat UI working

### High Priority (P0.5) - Output Quality ⏳ IN PROGRESS
1. ✅ Task 1.5.1: Add direct booking links for flights
2. [ ] Task 1.5.2: Display airline logos inline
3. [ ] Task 1.5.3: Apply improvements to hotels
4. [ ] Task 1.5.4: Update system prompts

**Total Time**: ~4-6 hours  
**Status**: ⏳ 1/4 Complete (25%)  
**Goal**: Make output actionable and visually complete

### Should Do (P1) - Enhanced UX
7. ✅ Task A4: Streaming status updates
8. [ ] Task B4: Welcome screen
9. [ ] Task B5: Restart button
10. [ ] Task B6: Email dialog

**Total Time**: ~8 hours  
**Streaming Status**: ✅ 1/1 COMPLETE  
**UI Status**: ⏳ 0/3 Pending  
**Goal**: Polish the user experience

### Nice to Have (P2) - Extra Features
11. [ ] Task B7: Feedback widget
12. [ ] Task B8: Debug mode
13. ✅ Task 1.7: Optimize streaming modes

**Total Time**: ~6 hours  
**Streaming Status**: ✅ 1/1 COMPLETE  
**UI Status**: ⏳ 0/2 Pending  
**Goal**: Add power-user features

---

## 📚 Resources & References

### LangGraph Streaming
- [LangGraph Streaming Guide](https://langchain-ai.github.io/langgraph/how-tos/stream-values/)
- [Stream Modes Documentation](https://langchain-ai.github.io/langgraph/concepts/#stream-modes)
- [Streaming with Tools](https://langchain-ai.github.io/langgraph/how-tos/stream-tools/)

### Streamlit Chat UI
- [Chat Elements API](https://docs.streamlit.io/develop/api-reference/chat)
- [st.chat_message](https://docs.streamlit.io/develop/api-reference/chat/st.chat_message)
- [st.chat_input](https://docs.streamlit.io/develop/api-reference/chat/st.chat_input)
- [st.write_stream](https://docs.streamlit.io/develop/api-reference/write-magic/st.write_stream)
- [Chat App Tutorial](https://docs.streamlit.io/develop/tutorials/llms/build-conversational-apps)

### Reference Implementation
- [Streamlit AI Assistant Demo](https://raw.githubusercontent.com/streamlit/demo-ai-assistant/refs/heads/main/streamlit_app.py)

---

## ⚠️ Known Challenges & Solutions

### Challenge 1: Streaming with Interrupts
**Issue**: LangGraph interrupt may complicate streaming  
**Solution**: Stream until interrupt, then handle separately for email  
**Research needed**: Test if stream() respects interrupt_before

### Challenge 2: Message Deduplication
**Issue**: Streaming may show duplicate content  
**Solution**: Track last content, yield only diffs  
**Alternative**: Use placeholder.markdown() to replace

### Challenge 3: Email Resume After Streaming
**Issue**: Email sending happens in second invoke() call  
**Solution**: Keep email sending as invoke(), only stream initial search  
**Alternative**: Stream email generation too

### Challenge 4: State Synchronization
**Issue**: Streamlit reruns may interfere with streaming  
**Solution**: Don't use st.rerun() during streaming  
**Use**: Complete stream, then rerun if needed

### Challenge 5: Tool Call Display
**Issue**: Tool calls aren't text, hard to stream  
**Solution**: Show status updates instead of raw tool calls  
**Display**: "🔍 Searching flights..." during tool execution

---

## ✅ Definition of Done

### Streaming Feature Complete When:
- [ ] User sees progressive updates during search
- [ ] Each phase shows status (searching flights, finding hotels, formatting)
- [ ] No blank screen during processing
- [ ] Final result matches current quality
- [ ] Email generation also streams
- [ ] No errors or crashes
- [ ] Performance is same or better

### UI Redesign Complete When:
- [ ] Chat bubble interface working
- [ ] Message history displays correctly
- [ ] Welcome screen shows on first load
- [ ] Suggestions clickable and work
- [ ] Restart button clears state
- [ ] Email dialog opens and sends
- [ ] All custom CSS removed
- [ ] Mobile responsive (test on phone)
- [ ] No visual glitches

---

## 🚀 Getting Started

### Step 1: Create Feature Branch
```bash
cd ai-travel-agent-main
git checkout -b feature/streaming-and-modern-ui
```

### Step 2: Start with Streaming Prototype
Create `test_streaming.py` to experiment:
```python
import streamlit as st
from agents.agent import Agent
from langchain_core.messages import HumanMessage
import uuid

agent = Agent()
user_input = st.text_input("Test query:")

if st.button("Test Stream"):
    thread_id = str(uuid.uuid4())
    messages = [HumanMessage(content=user_input)]
    config = {'configurable': {'thread_id': thread_id}}
    
    with st.expander("Stream output"):
        for chunk in agent.graph.stream(
            {'messages': messages},
            config=config,
            stream_mode="values"
        ):
            st.write("**Chunk:**")
            st.json(chunk)
```

### Step 3: Incremental Implementation
1. Get streaming working first (Tasks A1-A3)
2. Test thoroughly
3. Then update UI (Tasks B1-B3)
4. Test again
5. Add enhancements (remaining tasks)

---

## 📊 Success Metrics

### Streaming Success
- Response starts appearing in < 2 seconds
- Progressive updates every 1-3 seconds
- Total time similar to current (6-15 seconds)
- Zero streaming errors
- Users report "feels faster"

### UI Success
- Users understand chat interface without instruction
- Message history easy to read
- Welcome suggestions drive engagement
- Restart button used successfully
- Email dialog more intuitive than current form
- Mobile experience improved

---

## 🔄 Migration Strategy

### Approach: Incremental Refactor

**Phase 1**: Add streaming to existing UI
- Keep current UI
- Add streaming behind the scenes
- Verify functionality
- **Rollback point**: Revert if issues

**Phase 2**: Update UI gradually
- Replace one component at a time
- Test after each change
- Keep old code commented out temporarily
- **Rollback point**: Revert individual components

**Phase 3**: Final cleanup
- Remove old code
- Remove custom CSS
- Clean up imports
- Update documentation

### Risk Mitigation
- Commit after each working task
- Keep old `app.py` as `app_backup.py`
- Test with real API keys
- Verify email still works

---

## 📅 Estimated Timeline

### Sprint 1 (Week 1): Streaming
- Day 1-2: Research and prototype streaming (A1, A2)
- Day 3-4: Implement in app (A3)
- Day 5: Testing and debugging

### Sprint 2 (Week 2): Core UI
- Day 1-2: Remove old UI, add chat interface (B1, B2, B3)
- Day 3: Welcome screen and suggestions (B4)
- Day 4: Restart and email dialog (B5, B6)
- Day 5: Testing and polish

### Sprint 3 (Week 3): Enhancements
- Day 1: Streaming status updates (A4)
- Day 2: Feedback widget (B7)
- Day 3: Debug mode (B8)
- Day 4-5: End-to-end testing, bug fixes

**Total**: ~3 weeks for full implementation

---

## 🎓 Learning Resources

### Required Reading
1. LangGraph streaming documentation
2. Streamlit chat elements guide
3. Reference implementation code review

### Optional Reading
- Streamlit performance optimization
- Progressive UI patterns
- Real-time data streaming best practices

---

## 💡 Future Enhancements (Beyond This TODO)

### After Streaming + UI:
- [ ] Add typing indicators
- [ ] Show tool call details in expanders
- [ ] Add copy-to-clipboard for results
- [ ] Export to PDF functionality
- [ ] Voice input support
- [ ] Multi-language support
- [ ] Dark mode toggle
- [ ] Keyboard shortcuts
- [ ] Shareable conversation links

---

## 📞 Support & Questions

### If You Get Stuck

**Streaming Issues**:
- Check LangGraph version compatibility
- Test with simple non-tool query first
- Verify stream_mode parameter
- Look at official examples

**UI Issues**:
- Reference Streamlit chat tutorial
- Check Streamlit version (need 1.38+)
- Test in clean browser session
- Clear cache with Ctrl+Shift+R

**Integration Issues**:
- Test streaming and UI separately first
- Combine after both work independently
- Use debug mode to inspect state
- Add logging at each step

---

## ✨ Expected Final Result

### User Experience After Implementation

**Before** (Current):
```
1. See form and text area
2. Type query, click button
3. Wait 10 seconds (blank screen)
4. All results appear at once
5. See inline email form
6. Fill and send
```

**After** (New):
```
1. See welcome screen with suggestions
2. Type query or click suggestion
3. See immediate "Searching..." update
4. Watch "Finding flights..." appear
5. See flight results stream in
6. Watch "Finding hotels..." appear
7. See hotel results stream in
8. See final formatted response
9. Click "Email Results" button
10. Popup dialog, fill, send
11. All in chat-style interface
```

**Improvement**: Feels responsive, modern, and engaging!

---

## 📋 Checklist Before Starting

- [ ] Understand current codebase
- [ ] Read LangGraph streaming docs
- [ ] Review Streamlit chat API
- [ ] Study reference implementation
- [ ] Set up test environment
- [ ] Create feature branch
- [ ] Back up current working version
- [ ] Have API keys ready for testing

---

## 🎉 Completion Criteria

### All Tasks Complete When:
- [ ] Streaming works for all query types
- [ ] Chat interface fully functional
- [ ] Welcome screen engaging
- [ ] Email dialog works perfectly
- [ ] No regressions in functionality
- [ ] Code is clean and documented
- [ ] All tests passing
- [ ] Documentation updated
- [ ] User feedback positive
- [ ] Ready for production deployment

**Good luck with the implementation! 🚀**

