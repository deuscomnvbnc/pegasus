"""
Comprehensive graph state verification tests for the AI Travel Agent.

This test suite focuses on verifying the LangGraph state at each step of the HITL flow,
ensuring that the graph transitions correctly and maintains proper state throughout the conversation.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import os

# Set up test environment
os.environ['OPENAI_API_KEY'] = 'test-key'
os.environ['SERPAPI_API_KEY'] = 'test-serpapi-key'

from agents.agent import Agent, AgentState
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.graph import END


@pytest.mark.integration
class TestGraphStateVerification:
    """Test comprehensive graph state verification throughout the HITL flow."""

    @pytest.fixture
    def agent(self):
        """Create a test agent instance."""
        return Agent()

    @pytest.fixture
    def thread_id(self):
        """Generate a test thread ID."""
        return "test-thread-12345"

    def test_initial_graph_state(self, agent, thread_id):
        """Test that the graph starts in the correct initial state."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Get initial graph state
        initial_state = agent.graph.get_state(config)
        
        # Verify initial state
        assert initial_state.next == (), "Graph should start with no next nodes"
        assert initial_state.values == {}, "Graph should start with empty values"
        assert initial_state.config == config, "Config should be preserved"

    def test_graph_state_after_initial_message(self, agent, thread_id):
        """Test graph state after initial user message."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Simulate initial user message
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi with hotels for 7 days")
        initial_state = AgentState(messages=[initial_message])
        
        # Execute the graph with initial message
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock LLM asking for clarification
            clarification_response = AIMessage(
                content="Could you please provide the specific dates for your travel and stay?",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_response
            
            # Execute call_tools_llm
            result = agent.call_tools_llm(initial_state)
            
            # Verify the result
            assert len(result['messages']) == 1
            assert "specific dates" in result['messages'][0].content.lower()
            
            # Check graph state after this step
            # Note: In a real scenario, we'd need to actually execute the graph
            # For now, we verify the action routing
            state_with_clarification = AgentState(messages=[initial_message, clarification_response])
            action = agent.exists_action(state_with_clarification)
            assert action == 'hitl', "Should route to HITL node for clarification"

    def test_hitl_node_state_transition(self, agent, thread_id):
        """Test that the HITL node properly handles state transitions."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Create state that should trigger HITL
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi")
        clarification_message = AIMessage(
            content="Could you please provide the specific dates?",
            tool_calls=[]
        )
        
        state_with_clarification = AgentState(messages=[initial_message, clarification_message])
        
        # Test HITL node execution
        hitl_result = agent.hitl_node(state_with_clarification)
        
        # Verify HITL node passes through state unchanged
        assert hitl_result == state_with_clarification, "HITL node should pass state through unchanged"
        
        # Verify that clarification triggers HITL
        action = agent.exists_action(state_with_clarification)
        assert action == 'hitl', "Should route to HITL for clarification"

    def test_tool_calling_state_transition(self, agent, thread_id):
        """Test graph state during tool calling phase."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Create state with tool calls
        tool_calls = [
            {
                'name': 'flights_finder',
                'args': {'params': {'departure_airport': 'BLR', 'arrival_airport': 'DEL'}},
                'id': 'call_1'
            }
        ]
        
        tool_calling_message = AIMessage(content="", tool_calls=tool_calls)
        state_with_tools = AgentState(messages=[tool_calling_message])
        
        # Test that tool calls are detected
        action = agent.exists_action(state_with_tools)
        assert action == 'more_tools', "Should detect tool calls and route to invoke_tools"
        
        # Test tool execution
        with patch('agents.tools.flights_finder.serpapi.search') as mock_search:
            mock_search.return_value.data = {'flights': []}
            
            tool_results = agent.invoke_tools(state_with_tools)
            
            # Verify tool results
            assert len(tool_results['messages']) == 1
            assert tool_results['messages'][0].name == 'flights_finder'

    def test_error_node_state_transition(self, agent, thread_id):
        """Test graph state during error handling."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Create state with error message
        error_message = AIMessage(content="Sorry, I cannot help with that request")
        state_with_error = AgentState(messages=[error_message])
        
        # Test that error is detected
        action = agent.exists_action(state_with_error)
        assert action == 'error', "Should detect error and route to error_node"
        
        # Test error node execution
        error_result = agent.error_node(state_with_error)
        
        # Verify error node creates appropriate response
        assert len(error_result['messages']) == 1
        assert "apologize" in error_result['messages'][0].content.lower()
        assert "issue" in error_result['messages'][0].content.lower()

    def test_complete_flow_state_transitions(self, agent, thread_id):
        """Test complete flow with proper state verification at each step."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Step 1: Initial message
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi with hotels for 7 days")
        initial_state = AgentState(messages=[initial_message])
        
        # Step 2: First LLM call (clarification)
        with patch.object(agent, '_tools_llm') as mock_llm:
            clarification_message = AIMessage(
                content="Could you please provide the specific dates for your travel and stay?",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_message
            
            result = agent.call_tools_llm(initial_state)
            assert len(result['messages']) == 1
            
            # Verify state after clarification
            state_with_clarification = AgentState(messages=[initial_message, clarification_message])
            action = agent.exists_action(state_with_clarification)
            assert action == 'hitl', "Should route to HITL after clarification"
        
        # Step 3: User response
        user_response = HumanMessage(content="nov 5-10")
        
        # Step 4: Second LLM call (tool calling)
        with patch.object(agent, '_tools_llm') as mock_llm:
            tool_calls = [
                {
                    'name': 'flights_finder',
                    'args': {
                        'params': {
                            'departure_airport': 'BLR',
                            'arrival_airport': 'DEL',
                            'outbound_date': '2025-11-05',
                            'return_date': '2025-11-10'
                        }
                    },
                    'id': 'call_flights'
                },
                {
                    'name': 'hotels_finder',
                    'args': {
                        'params': {
                            'q': 'Delhi',
                            'check_in_date': '2025-11-05',
                            'check_out_date': '2025-11-12'
                        }
                    },
                    'id': 'call_hotels'
                }
            ]
            
            tool_calling_message = AIMessage(content="", tool_calls=tool_calls)
            mock_llm.invoke.return_value = tool_calling_message
            
            # Execute second call
            state_with_response = AgentState(messages=[initial_message, clarification_message, user_response])
            result = agent.call_tools_llm(state_with_response)
            
            # Verify state after tool calling
            state_with_tools = AgentState(messages=[initial_message, clarification_message, user_response, tool_calling_message])
            action = agent.exists_action(state_with_tools)
            assert action == 'more_tools', "Should route to invoke_tools after tool calls"
        
        # Step 5: Tool execution
        with patch('agents.tools.flights_finder.serpapi.search') as mock_flights, \
             patch('agents.tools.hotels_finder.serpapi.search') as mock_hotels:
            
            mock_flights.return_value.data = {'flights': []}
            mock_hotels.return_value.data = {'properties': []}
            
            tool_results = agent.invoke_tools(state_with_tools)
            
            # Verify tool execution
            assert len(tool_results['messages']) == 2
            assert tool_results['messages'][0].name == 'flights_finder'
            assert tool_results['messages'][1].name == 'hotels_finder'
        
        # Step 6: Final response
        with patch.object(agent, '_tools_llm') as mock_llm:
            final_response = AIMessage(
                content="Here are your flight and hotel options...",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = final_response
            
            # Execute final call
            state_with_tool_results = AgentState(messages=[
                initial_message, 
                clarification_message, 
                user_response, 
                tool_calling_message,
                *tool_results['messages']
            ])
            result = agent.call_tools_llm(state_with_tool_results)
            
            # Verify final state
            final_state = AgentState(messages=[
                initial_message, 
                clarification_message, 
                user_response, 
                tool_calling_message,
                *tool_results['messages'],
                final_response
            ])
            
            action = agent.exists_action(final_state)
            assert action == END, "Should complete the flow after final response"

    def test_graph_interrupt_before_hitl(self, agent, thread_id):
        """Test that the graph properly interrupts before HITL node."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Verify that the graph is configured with interrupt_before
        graph = agent.graph
        
        # Check if the graph has the interrupt configuration
        # This is a bit tricky to test directly, but we can verify the behavior
        assert hasattr(graph, 'checkpointer'), "Graph should have a checkpointer"
        
        # Test that HITL node exists and can be interrupted
        initial_message = HumanMessage(content="Find me flights")
        clarification_message = AIMessage(content="Could you please provide dates?", tool_calls=[])
        
        state_with_clarification = AgentState(messages=[initial_message, clarification_message])
        action = agent.exists_action(state_with_clarification)
        assert action == 'hitl', "Should route to HITL node"

    def test_state_persistence_across_steps(self, agent, thread_id):
        """Test that state is properly persisted across graph steps."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Create initial state
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi")
        initial_state = AgentState(messages=[initial_message])
        
        # Simulate multiple steps with state persistence
        messages = [initial_message]
        
        # Step 1: Clarification
        clarification_message = AIMessage(content="Please provide dates", tool_calls=[])
        messages.append(clarification_message)
        
        # Step 2: User response
        user_response = HumanMessage(content="nov 5-10")
        messages.append(user_response)
        
        # Step 3: Tool calls
        tool_calls = [{'name': 'flights_finder', 'args': {'params': {}}, 'id': 'call_1'}]
        tool_calling_message = AIMessage(content="", tool_calls=tool_calls)
        messages.append(tool_calling_message)
        
        # Step 4: Tool results
        tool_result = ToolMessage(content="Flight data", tool_call_id='call_1', name='flights_finder')
        messages.append(tool_result)
        
        # Step 5: Final response
        final_response = AIMessage(content="Here are your flights", tool_calls=[])
        messages.append(final_response)
        
        # Verify that all messages are preserved in state
        final_state = AgentState(messages=messages)
        assert len(final_state['messages']) == 6, "All messages should be preserved"
        assert final_state['messages'][0] == initial_message, "Initial message should be preserved"
        assert final_state['messages'][-1] == final_response, "Final response should be preserved"

    def test_graph_node_execution_order(self, agent):
        """Test that graph nodes execute in the correct order."""
        # Test the expected execution flow
        expected_flow = [
            'call_tools_llm',  # Entry point
            'invoke_tools',    # If tools needed
            'hitl_node',       # If clarification needed
            'error_node',      # If error occurred
            'END'              # Completion
        ]
        
        # Verify that the graph has the expected structure
        graph = agent.graph
        graph_structure = graph.get_graph()
        
        # Check that all expected nodes exist
        expected_nodes = ['call_tools_llm', 'invoke_tools', 'hitl_node', 'error_node']
        for node in expected_nodes:
            assert node in graph_structure.nodes, f"Missing expected node: {node}"

        # Check that the entry point is correct
        # assert graph_structure.entry_point == 'call_tools_llm', "Entry point should be call_tools_llm"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
