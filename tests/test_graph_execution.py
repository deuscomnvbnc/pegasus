"""
Test actual graph execution with state verification.

This test suite executes the actual LangGraph and verifies state at each step,
providing the most comprehensive verification of the HITL flow.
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
class TestGraphExecution:
    """Test actual graph execution with comprehensive state verification."""

    @pytest.fixture
    def agent(self):
        """Create a test agent instance."""
        return Agent()

    @pytest.fixture
    def thread_id(self):
        """Generate a test thread ID."""
        return "test-execution-thread-12345"

    @patch('agents.tools.flights_finder.serpapi.search')
    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_complete_graph_execution_with_state_verification(self, mock_hotels_search, mock_flights_search, agent, thread_id):
        """Test complete graph execution with state verification at each step."""
        
        # Setup mock responses
        mock_flights_search.return_value.data = {
            'flights': [
                {
                    'airline': 'Air India Express',
                    'flight_number': 'IX 2678',
                    'departure_airport': 'BLR',
                    'arrival_airport': 'DEL',
                    'departure_time': '06:00 AM',
                    'arrival_time': '08:50 AM',
                    'duration': '2h 50m',
                    'price': '$160',
                    'google_flights_url': 'https://www.google.com/travel/flights'
                }
            ]
        }
        
        mock_hotels_search.return_value.data = {
            'properties': [
                {
                    'name': 'Hotel Gold Regency',
                    'description': 'Unfussy rooms in a relaxed property',
                    'rate_per_night': '$63',
                    'total_rate': '$438',
                    'link': 'https://thegoldregency.com/'
                }
            ]
        }
        
        config = {'configurable': {'thread_id': thread_id}}
        
        # Step 1: Initial graph state
        initial_state = agent.graph.get_state(config)
        assert initial_state.next == (), "Graph should start with no next nodes"
        assert initial_state.values == {}, "Graph should start with empty values"
        
        # Step 2: Execute graph with initial message
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi with hotels for 7 days")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock first LLM call - asking for clarification
            clarification_response = AIMessage(
                content="Could you please provide the specific dates for your travel and stay? This will help me find the best flight and hotel options for you.",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_response
            
            # Execute the graph
            result = agent.graph.invoke(
                {'messages': [initial_message]},
                config=config
            )
            
            # Verify the result
            assert 'messages' in result
            assert len(result['messages']) >= 1
            
            # Check graph state after first execution
            state_after_first = agent.graph.get_state(config)
            print(f"Graph state after first execution: next={state_after_first.next}")
            
            # The graph should be interrupted at hitl_node
            assert 'hitl_node' in state_after_first.next, "Graph should be interrupted at hitl_node"
        
        # Step 3: Resume graph with user response
        user_response = HumanMessage(content="nov 5-10")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock second LLM call - calling tools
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
            
            tool_calling_response = AIMessage(content="", tool_calls=tool_calls)
            
            # Mock final response after tool execution
            final_response = AIMessage(content="Here are your flight and hotel options.")
            
            # Set up side_effect to handle multiple calls
            mock_llm.invoke.side_effect = [tool_calling_response, final_response]
            
            # Resume the graph
            result = agent.graph.invoke(
                {'messages': [user_response]},
                config=config
            )
            
            # Verify the result
            assert 'messages' in result
            assert len(result['messages']) > 0 # Should have multiple messages
            
            # Check graph state after second execution
            state_after_second = agent.graph.get_state(config)
            print(f"Graph state after second execution: next={state_after_second.next}")
            
            # The graph should be complete
            assert state_after_second.next == (), "Graph should be complete after final response"
        
        # Step 4: Check final graph state
        final_state = agent.graph.get_state(config)
        print(f"Final graph state: next={final_state.next}")
        
        # Verify that the graph has completed
        assert final_state.next == (), "Graph should be complete"
        
        # Verify that we have the expected messages
        assert len(final_state.values.get('messages', [])) >= 4, "Should have at least 4 messages"
        
        # Verify the final response contains expected content
        final_messages = final_state.values.get('messages', [])
        final_response = final_messages[-1]
        
        if hasattr(final_response, 'content'):
            assert "flight" in final_response.content.lower() or "hotel" in final_response.content.lower(), "Final response should contain flight or hotel information"

    def test_graph_state_transitions(self, agent, thread_id):
        """Test specific graph state transitions."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Test 1: Initial state
        initial_state = agent.graph.get_state(config)
        assert initial_state.next == (), "Initial state should have no next nodes"
        
        # Test 2: After clarification request
        clarification_message = AIMessage(
            content="Could you please provide the specific dates?",
            tool_calls=[]
        )
        
        # Simulate the state after clarification
        state_with_clarification = AgentState(messages=[clarification_message])
        action = agent.exists_action(state_with_clarification)
        assert action == 'hitl', "Clarification should trigger HITL"
        
        # Test 3: After tool calls
        tool_calls = [{'name': 'flights_finder', 'args': {'params': {}}, 'id': 'call_1'}]
        tool_calling_message = AIMessage(content="", tool_calls=tool_calls)
        state_with_tools = AgentState(messages=[tool_calling_message])
        action = agent.exists_action(state_with_tools)
        assert action == 'more_tools', "Tool calls should trigger more_tools"
        
        # Test 4: After error
        error_message = AIMessage(content="Sorry, I cannot help with that")
        state_with_error = AgentState(messages=[error_message])
        action = agent.exists_action(state_with_error)
        assert action == 'error', "Error should trigger error_node"
        
        # Test 5: After completion
        completion_message = AIMessage(content="Here are your results", tool_calls=[])
        state_with_completion = AgentState(messages=[completion_message])
        action = agent.exists_action(state_with_completion)
        assert action == END, "Completion should trigger END"

    def test_graph_interrupt_resume_cycle(self, agent, thread_id):
        """Test the complete interrupt-resume cycle."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Step 1: Start with initial message
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock clarification response
            clarification_response = AIMessage(
                content="Could you please provide the specific dates?",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_response
            
            # Execute graph - should interrupt at hitl_node
            result = agent.graph.invoke(
                {'messages': [initial_message]},
                config=config
            )
            
            # Check that graph is interrupted
            state_after_interrupt = agent.graph.get_state(config)
            assert 'hitl_node' in state_after_interrupt.next, "Graph should be interrupted at hitl_node"
        
        # Step 2: Resume with user response
        user_response = HumanMessage(content="nov 5-10")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock tool calling response and final response
            tool_calls = [{'name': 'flights_finder', 'args': {'params': {}}, 'id': 'call_1'}]
            tool_calling_response = AIMessage(content="", tool_calls=tool_calls)
            final_response = AIMessage(content="Here are your flight options.")
            
            mock_llm.invoke.side_effect = [tool_calling_response, final_response]
            
            # Resume graph
            result = agent.graph.invoke(
                {'messages': [user_response]},
                config=config
            )
            
            # Check that graph continues processing and completes
            state_after_resume = agent.graph.get_state(config)
            print(f"State after resume: {state_after_resume.next}")
            
            # Graph should be complete
            assert state_after_resume.next == (), "Graph should be complete after final response"

    def test_graph_error_handling(self, agent, thread_id):
        """Test graph error handling and state transitions."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Test error scenario
        error_message = HumanMessage(content="This is an invalid request that should cause an error")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock error response
            error_response = AIMessage(
                content="Sorry, I cannot help with that request",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = error_response
            
            # Execute graph
            result = agent.graph.invoke(
                {'messages': [error_message]},
                config=config
            )
            
            # Check that error is handled
            state_after_error = agent.graph.get_state(config)
            print(f"State after error: {state_after_error.next}")
            
            # Graph should either be at error_node or complete
            assert state_after_error.next in [(), ('error_node',)], "Graph should handle error appropriately"

    def test_graph_memory_persistence(self, agent, thread_id):
        """Test that graph state is properly persisted in memory."""
        config = {'configurable': {'thread_id': thread_id}}
        
        # Step 1: Execute first part of conversation
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            clarification_response = AIMessage(
                content="Could you please provide the specific dates?",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_response
            
            # Execute graph
            result = agent.graph.invoke(
                {'messages': [initial_message]},
                config=config
            )
            
            # Check state persistence
            state_after_first = agent.graph.get_state(config)
            assert 'messages' in state_after_first.values, "Messages should be persisted"
            assert len(state_after_first.values['messages']) >= 1, "Should have at least 1 message"
        
        # Step 2: Resume with user response
        user_response = HumanMessage(content="nov 5-10")
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            tool_calls = [{'name': 'flights_finder', 'args': {'params': {}}, 'id': 'call_1'}]
            tool_calling_response = AIMessage(content="", tool_calls=tool_calls)
            final_response = AIMessage(content="Here are your flight options.")

            mock_llm.invoke.side_effect = [tool_calling_response, final_response]
            
            # Resume graph
            result = agent.graph.invoke(
                {'messages': [user_response]},
                config=config
            )
            
            # Check that all messages are persisted
            final_state = agent.graph.get_state(config)
            assert 'messages' in final_state.values, "Messages should still be persisted"
            assert len(final_state.values['messages']) >= 2, "Should have at least 2 messages"
            
            # Verify message order is preserved
            messages = final_state.values['messages']
            assert isinstance(messages[0], HumanMessage), "First message should be user message"
            assert isinstance(messages[1], AIMessage), "Second message should be AI clarification"
            assert isinstance(messages[2], HumanMessage), "Third message should be user response"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
