"""
Integration test for a multi-turn HITL flow with partial tool failure.

This test simulates the exact flow described by the user:
1.  User provides an incomplete query ("Plan a family trip...").
2.  AI asks for departure city and dates (First HITL).
3.  User provides only the departure city.
4.  AI asks again for dates (Second HITL).
5.  User provides dates.
6.  AI calls tools, but one tool (hotels) fails.
7.  AI returns a mixed response with successful flight data and a hotel error message.
8.  The graph should end gracefully without triggering the master error_node.
"""
import pytest
from unittest.mock import patch, MagicMock

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from agents.agent import Agent, AgentState
from langgraph.graph import END

@pytest.mark.integration
class TestMultiTurnHITL:

    @pytest.fixture
    def thread_id(self):
        """Fixture to generate a consistent test thread ID."""
        return "test-multi-turn-thread-123"

    @patch('agents.agent.ChatOpenAI')
    def test_multi_turn_hitl_with_partial_failure(self, MockChatOpenAI, thread_id):
        """
        Tests a complete multi-turn HITL flow where one of the tools fails,
        ensuring the graph still completes gracefully.
        """
        # --- Setup ---
        agent = Agent()
        config = {'configurable': {'thread_id': thread_id}}
        
        # 1. Mock the initial LLM call to ask for more info
        clarification_1 = AIMessage(
            content="To plan your trip, could you please provide your departure city and travel dates?"
        )

        # 2. Mock the second LLM call to ask for dates again
        clarification_2 = AIMessage(
            content="I still need your travel dates. Could you please provide them?"
        )

        # 3. Mock the third LLM call to make tool calls
        tool_calls = [
            {
                'name': 'flights_finder', 'id': 'call_flights',
                'args': {'params': {'departure_airport': 'EWR', 'arrival_airport': 'HNL', 'outbound_date': '2025-11-05', 'return_date': '2025-11-10', 'adults': 2, 'children': 2}}
            },
            {
                'name': 'hotels_finder', 'id': 'call_hotels',
                'args': {'params': {'q': 'Honolulu', 'check_in_date': '2025-11-05', 'check_out_date': '2025-11-10', 'adults': 2, 'children': 2}}
            }
        ]
        tool_calling_message = AIMessage(content="", tool_calls=tool_calls)

        # 4. Mock the final LLM call to synthesize a mixed success/error response
        final_mixed_response = AIMessage(
            content="I found flights, but unfortunately, there was an error searching for hotels."
        )

        # Set up the sequence of mock LLM responses by patching the agent's llm directly
        agent._tools_llm.invoke = MagicMock(side_effect=[
            clarification_1,
            clarification_2,
            tool_calling_message,
            final_mixed_response,
        ])

        # --- Simulation ---

        # Step 1: Initial user query (incomplete)
        messages = [HumanMessage(content="Plan a family trip to Hawaii for 2 adults and 2 kids")]
        
        # The graph should interrupt, waiting for input
        agent.graph.invoke({'messages': messages}, config)
        state = agent.graph.get_state(config)
        assert state.next == ('hitl_node',), "Flow should be interrupted for the first clarification."

        # Step 2: User provides partial info (departure city)
        messages.append(clarification_1)
        messages.append(HumanMessage(content="we will depart from New Jersey"))
        
        # The graph should interrupt again, as it still needs dates
        agent.graph.invoke({'messages': messages}, config)
        state = agent.graph.get_state(config)
        assert state.next == ('hitl_node',), "Flow should be interrupted for the second clarification."
        
        # Step 3: User provides the final piece of info (dates)
        messages.append(clarification_2)
        messages.append(HumanMessage(content="nov 5-10"))

        # Mock the tool responses: one success, one failure
        with patch('agents.tools.flights_finder.flights_finder') as mock_flights, \
             patch('agents.tools.hotels_finder.hotels_finder') as mock_hotels:

            mock_flights.return_value = "Successfully found 3 flights."
            mock_hotels.return_value = "Error: The hotel API is currently down."

            # This invocation should run the tools and produce the final response
            final_result = agent.graph.invoke({'messages': messages}, config)
        
        # --- Verification ---

        # The final message should be the mixed success/error message from the LLM
        assert final_result['messages'][-1].content == final_mixed_response.content

        # Crucially, the graph should have reached the END, not the error_node
        final_state = agent.graph.get_state(config)
        assert final_state.next == (), "Graph should complete gracefully even with partial tool failure."

        # Check the history to ensure the error message from the error_node was NOT added
        full_message_history = [m.content for m in final_state.values['messages']]
        assert "Please try rephrasing your question" not in " ".join(full_message_history)
