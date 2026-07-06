# AI Travel Agent Tests

This directory contains comprehensive unit and integration tests for the AI Travel Agent.

## Test Structure

### Unit Tests (`test_travel_agent.py`)
- **Clarification Detection**: Tests that the agent correctly identifies when to ask for clarification
- **Tool Call Detection**: Tests that tool calls are properly detected and routed
- **Error Handling**: Tests error detection and handling
- **Individual Tool Testing**: Tests flights_finder and hotels_finder tools in isolation
- **Graph Structure**: Tests that the LangGraph is properly configured

### Integration Tests (`test_integration_flow.py`)
- **Complete HITL Flow**: Tests the full Human-in-the-Loop workflow
- **Tool Integration**: Tests that tools are called with correct parameters
- **Response Formatting**: Tests that the final response is properly formatted
- **Date Parsing**: Tests the expected date parsing behavior

### Complex Integration Tests (`test_hitl_flow.py`)
- **End-to-End Flow**: Tests the complete conversation flow from start to finish
- **State Management**: Tests session state and message handling
- **Tool Mocking**: Comprehensive mocking of external API calls

### Graph State Verification Tests (`test_graph_state_verification.py`)
- **Graph State Transitions**: Tests that the LangGraph transitions correctly between nodes
- **HITL Node Behavior**: Tests the Human-in-the-Loop node state handling
- **Tool Execution State**: Tests state during tool calling and execution
- **Error Handling State**: Tests state transitions during error scenarios
- **Memory Persistence**: Tests that state is properly persisted across graph steps

### Graph Execution Tests (`test_graph_execution.py`)
- **Actual Graph Execution**: Tests the real LangGraph execution with state verification
- **Interrupt-Resume Cycle**: Tests the complete interrupt and resume functionality
- **State Persistence**: Tests that state is maintained across graph executions
- **Error Recovery**: Tests graph behavior during error scenarios

## Test Requirements

The tests are designed to verify the following flow:

1. **User Query**: "Find me flights from Bangalore to Delhi with hotels for 7 days"
2. **AI Clarification**: "Could you please provide the specific dates for your travel and stay?"
3. **User Response**: "nov 5-10"
4. **AI Processing**: Calls both flights_finder and hotels_finder tools
5. **Final Response**: Returns formatted flight and hotel options

## Running Tests

### Prerequisites
```bash
pip install -r requirements-test.txt
```

### Run All Tests
```bash
python run_tests.py
```

### Run Specific Test Types
```bash
# Unit tests only
python run_tests.py --unit

# Integration tests only
python run_tests.py --integration

# Graph state verification tests only
python run_tests.py --graph

# With verbose output
python run_tests.py --verbose

# With coverage report
python run_tests.py --coverage
```

### Run Individual Test Files
```bash
# Unit tests
pytest tests/test_travel_agent.py -v

# Integration tests
pytest tests/test_integration_flow.py -v

# Complex integration tests
pytest tests/test_hitl_flow.py -v

# Graph state verification tests
pytest tests/test_graph_state_verification.py -v

# Graph execution tests
pytest tests/test_graph_execution.py -v
```

## Test Configuration

### Environment Variables
Tests automatically set up the following environment variables:
- `OPENAI_API_KEY`: test-openai-key
- `SERPAPI_API_KEY`: test-serpapi-key
- `SENDGRID_API_KEY`: test-sendgrid-key
- `FROM_EMAIL`: test@example.com
- `TO_EMAIL`: user@example.com

### Mocking
- **SerpAPI**: All external API calls are mocked
- **OpenAI**: LLM responses are mocked for predictable testing
- **SendGrid**: Email functionality is mocked

## Test Coverage

The tests cover:
- ✅ HITL flow interruption and resumption
- ✅ Tool calling with correct parameters
- ✅ Response formatting and structure
- ✅ Date parsing logic
- ✅ Error handling and edge cases
- ✅ Graph state management and transitions
- ✅ Session state persistence
- ✅ LangGraph node execution order
- ✅ Graph interrupt-resume cycles
- ✅ Memory persistence across graph steps
- ✅ Error recovery and state handling

## Expected Test Results

When running the integration test, you should see:
1. Clarification request is properly identified
2. HITL mode is triggered correctly
3. Tool calls are made with correct parameters
4. Final response contains all required elements
5. Flow completes successfully

## Debugging Tests

If tests fail, check:
1. Environment variables are set correctly
2. Mock responses match expected format
3. Tool parameters are correct
4. Response formatting includes all required elements

## Adding New Tests

When adding new tests:
1. Follow the existing naming conventions
2. Use appropriate fixtures for setup
3. Mock external dependencies
4. Test both success and failure cases
5. Include clear docstrings explaining what is being tested
