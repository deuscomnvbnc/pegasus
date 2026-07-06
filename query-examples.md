# Query Examples & Expected Workflows

This document outlines the expected behavior for different types of user queries and the corresponding graph workflows.

## Example 1: Simple query for all information

**User Query**: "Give me flights and hotels from Bangalore to Delhi, from Nov 5-10."

**Expected Flow**:
```
User: "Give me flights and hotels from Bangalore to Delhi, from Nov 5-10."
  ↓
call_tools_llm → Has tool_calls (flights_finder, hotels_finder)
  ↓
invoke_tools → Execute both tools → Get results
  ↓
call_tools_llm → Analyze results → No tool_calls → Final response
  ↓
END → UI shows: "✅ Complete!" + Email UI (Successful end state)
```

**UI Status**: 
- During processing: "🔍 Searching for flights and hotels..."
- Final state: "✅ Complete!" + Email button appears

---

## Example 2: HITL (Human-in-the-Loop) - Clarification needed

**User Query**: "Give me flights from Bangalore to Delhi, from Nov 5-10."

**Expected Flow**:
```
User: "Give me flights from Bangalore to Delhi, from Nov 5-10."
  ↓
call_tools_llm → No tool_calls → Ask if user wants hotels as well
  ↓
[INTERRUPT] → UI shows: "❓ Awaiting your input"
  ↓
User responds: "Yes, also find hotels"
  ↓
call_tools_llm → Has tool_calls (flights_finder, hotels_finder)
  ↓
invoke_tools → Execute both tools → Get results
  ↓
call_tools_llm → Analyze results → No tool_calls → Final response
  ↓
END → UI shows: "✅ Complete!" + Email UI (Successful end state)
```

**UI Status**:
- During question: "❓ Awaiting your input"
- During processing: "🔍 Searching for flights and hotels..."
- Final state: "✅ Complete!" + Email button appears

---

## Example 3: HITL multiple prompts (Complex clarification)

**User Query**: "Give me flights from Bangalore to Delhi"

**Expected Flow**:
```
User: "Give me flights from Bangalore to Delhi"
  ↓
call_tools_llm → No tool_calls → Ask user for dates
  ↓
[INTERRUPT] → UI shows: "❓ Awaiting your input"
  ↓
User responds: "Nov 5-10"
  ↓
call_tools_llm → No tool_calls → Ask if user wants hotels as well
  ↓
[INTERRUPT] → UI shows: "❓ Awaiting your input"
  ↓
User responds: "Yes, also find hotels"
  ↓
call_tools_llm → Has tool_calls (flights_finder, hotels_finder)
  ↓
invoke_tools → Execute both tools → Get results
  ↓
call_tools_llm → Analyze results → No tool_calls → Final response
  ↓
END → UI shows: "✅ Complete!" + Email UI (Successful end state)
```

**UI Status**:
- During questions: "❓ Awaiting your input"
- During processing: "🔍 Searching for flights and hotels..."
- Final state: "✅ Complete!" + Email button appears

---

## Example 4: Unexpected user input

**User Query**: "What is the meaning of life?"

**Expected Flow**:
```
User: "What is the meaning of life?"
  ↓
call_tools_llm → No tool_calls → Tell user that these type of questions are not supported
  ↓
END → UI shows: "❌ Error: These type of questions are not supported" (Failed end state)
```

**UI Status**:
- Final state: "❌ Error: These type of questions are not supported"

---

## Current Issues with Implementation

### Problem 1: No HITL Support
The current graph doesn't support Human-in-the-Loop scenarios. Once the LLM decides to ask a question, the graph immediately ends instead of waiting for user input.

### Problem 2: No Interrupt Mechanism
There's no way to pause the graph execution to wait for user clarification.

### Problem 3: No Multi-turn Conversations
The graph can't handle multiple back-and-forth interactions within a single conversation thread.

### Problem 4: No Error Handling
The graph doesn't distinguish between successful completions and error states.

## Required Graph Architecture Changes

1. **Add HITL Node**: A node that can pause execution and wait for user input
2. **Add Interrupt Mechanism**: Ability to pause graph execution at specific points
3. **Add Error Handling**: Proper error states and error message routing
4. **Add Multi-turn Support**: Ability to continue conversation after user input
5. **Update Conditional Logic**: Route to HITL node when clarification is needed

## Expected New Graph Flow

```
call_tools_llm → [Decision] → invoke_tools OR hitl_node OR END
     ↑              ↓
     └──────────────┘
invoke_tools → call_tools_llm
hitl_node → [User Input] → call_tools_llm
```

This would enable:
- ✅ HITL scenarios with proper interrupts
- ✅ Multi-turn conversations
- ✅ Error handling and user feedback
- ✅ Flexible conversation flows
