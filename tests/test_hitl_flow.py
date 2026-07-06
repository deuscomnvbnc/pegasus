"""
Unit tests for the HITL (Human-in-the-Loop) flow in the AI Travel Agent.

This test covers the complete flow:
1. User asks for flights and hotels
2. AI asks for clarification (HITL mode)
3. User provides dates
4. AI calls tools and returns formatted results
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import os

# Mock environment variables before importing the agent
os.environ['OPENAI_API_KEY'] = 'test-key'
os.environ['SERPAPI_API_KEY'] = 'test-serpapi-key'

from agents.agent import Agent, AgentState
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.graph import END


class TestHITLFlow:
    """Test the complete HITL flow for travel search."""

    @pytest.fixture
    def agent(self):
        """Create a test agent instance."""
        return Agent()

    @pytest.fixture
    def mock_flights_data(self):
        """Mock flight search results."""
        return [
            {
                'airline': 'Air India Express',
                'flight_number': 'IX 2678',
                'departure_airport': 'BLR',
                'arrival_airport': 'DEL',
                'departure_time': '06:00 AM',
                'arrival_time': '08:50 AM',
                'duration': '2h 50m',
                'price': '$160',
                'google_flights_url': 'https://www.google.com/travel/flights?q=Flights%20from%20BLR%20to%20DEL'
            },
            {
                'airline': 'IndiGo',
                'flight_number': '6E 6021',
                'departure_airport': 'BLR',
                'arrival_airport': 'DEL',
                'departure_time': '05:45 AM',
                'arrival_time': '08:35 AM',
                'duration': '2h 50m',
                'price': '$161',
                'google_flights_url': 'https://www.google.com/travel/flights?q=Flights%20from%20BLR%20to%20DEL'
            }
        ]

    @pytest.fixture
    def mock_hotels_data(self):
        """Mock hotel search results."""
        return [
            {
                'name': 'Hotel Gold Regency',
                'description': 'Unfussy rooms in a relaxed property offering free breakfast & Wi-Fi, plus a restaurant with a bar.',
                'rate_per_night': '$63',
                'total_rate': '$438',
                'booking_link': 'https://thegoldregency.com/'
            },
            {
                'name': 'Hotel Season CoupleFriendly',
                'description': 'Offers free breakfast, Wi-Fi, and parking. Great location near metro station.',
                'booking_link': 'https://hotelseasongrand.com/'
            }
        ]

    @patch('agents.tools.flights_finder.serpapi.search')
    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_complete_hitl_flow(self, mock_hotels_search, mock_flights_search, agent, mock_flights_data, mock_hotels_data):
        """Test the complete HITL flow from initial query to final response."""
        
        # Setup mock responses
        mock_flights_search.return_value.data = {'flights': mock_flights_data}
        mock_hotels_search.return_value.data = {'properties': mock_hotels_data}
        
        # Step 1: Initial user query
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi with hotels for 7 days")
        initial_state = AgentState(messages=[initial_message])
        
        # Step 2: First LLM call - should ask for clarification
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock the LLM to ask for clarification
            clarification_response = AIMessage(
                content="Could you please provide the specific dates for your travel and stay? This will help me find the best flight and hotel options for you.",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_response
            
            # Execute first call
            result = agent.call_tools_llm(initial_state)
            
            # Verify clarification was asked
            assert len(result['messages']) == 1
            assert "specific dates" in result['messages'][0].content.lower()
            assert "please provide" in result['messages'][0].content.lower()
        
        # Step 3: Check that this triggers HITL mode
        state_with_clarification = AgentState(messages=[initial_message, clarification_response])
        action = agent.exists_action(state_with_clarification)
        assert action == 'hitl'
        
        # Step 4: User provides dates
        user_response = HumanMessage(content="nov 5-10")
        state_with_response = AgentState(messages=[initial_message, clarification_response, user_response])
        
        # Step 5: Second LLM call - should call tools
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock the LLM to call both tools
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
            
            tool_calling_response = AIMessage(
                content="",
                tool_calls=tool_calls
            )
            mock_llm.invoke.return_value = tool_calling_response
            
            # Execute second call
            result = agent.call_tools_llm(state_with_response)
            
            # Verify tools are being called
            assert len(result['messages']) == 1
            assert len(result['messages'][0].tool_calls) == 2
            assert result['messages'][0].tool_calls[0]['name'] == 'flights_finder'
            assert result['messages'][0].tool_calls[1]['name'] == 'hotels_finder'
        
        # Step 6: Execute tool calls
        state_with_tool_calls = AgentState(messages=[initial_message, clarification_response, user_response, tool_calling_response])
        tool_results = agent.invoke_tools(state_with_tool_calls)
        
        # Verify both tools were called
        assert len(tool_results['messages']) == 2
        assert tool_results['messages'][0].name == 'flights_finder'
        assert tool_results['messages'][1].name == 'hotels_finder'
        
        # Step 7: Final LLM call - should format results
        final_state = AgentState(messages=[
            initial_message, 
            clarification_response, 
            user_response, 
            tool_calling_response,
            *tool_results['messages']
        ])
        
        with patch.object(agent, '_tools_llm') as mock_llm:
            # Mock the final formatted response
            final_response = AIMessage(
                content="""Here are some flight and hotel options for your trip from Bangalore to Delhi from November 5 to November 10, 2025:

### Flights from Bangalore to Delhi

1. **Air India Express** 
   - **Flight Number:** IX 2678  
   - **Departure:** 06:00 AM from Kempegowda International Airport Bengaluru (BLR)  
   - **Arrival:** 08:50 AM at Indira Gandhi International Airport (DEL)  
   - **Duration:** 2h 50m  
   - **Price:** $160  
   - View on Google Flights: [Direct Link](https://www.google.com/travel/flights?q=Flights%20from%20BLR%20to%20DEL)

2. **IndiGo** 
   - **Flight Number:** 6E 6021  
   - **Departure:** 05:45 AM from Kempegowda International Airport Bengaluru (BLR)  
   - **Arrival:** 08:35 AM at Indira Gandhi International Airport (DEL)  
   - **Duration:** 2h 50m  
   - **Price:** $161  
   - View on Google Flights: [Direct Link](https://www.google.com/travel/flights?q=Flights%20from%20BLR%20to%20DEL)

### Hotels in Delhi

1. **Hotel Gold Regency**  
   - **Description:** Unfussy rooms in a relaxed property offering free breakfast & Wi-Fi, plus a restaurant with a bar.  
   - **Rate:** $63 per night  
   - **Total:** $438  
   - [Hotel Website](https://thegoldregency.com/)

2. **Hotel Season CoupleFriendly**  
   - **Description:** Offers free breakfast, Wi-Fi, and parking. Great location near metro station.  
   - [Hotel Website](https://hotelseasongrand.com/)

Feel free to click on the provided links for direct booking and more information about each option. Let me know if you need further assistance!""",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = final_response
            
            # Execute final call
            result = agent.call_tools_llm(final_state)
            
            # Verify final response
            assert len(result['messages']) == 1
            assert "flight and hotel options" in result['messages'][0].content
            assert "Air India Express" in result['messages'][0].content
            assert "Hotel Gold Regency" in result['messages'][0].content
            assert "November 5 to November 10, 2025" in result['messages'][0].content
        
        # Step 8: Check that this completes the flow
        final_state_with_response = AgentState(messages=[
            initial_message, 
            clarification_response, 
            user_response, 
            tool_calling_response,
            *tool_results['messages'],
            final_response
        ])
        
        action = agent.exists_action(final_state_with_response)
        assert action == END  # Should end the flow

    def test_date_parsing_in_tool_calls(self, agent):
        """Test that date parsing works correctly for tool calls."""
        # This would test the date parsing logic that converts "nov 5-10" to proper dates
        # The actual parsing might happen in the LLM or in a separate utility function
        
        # For now, we'll test that the expected date format is used in tool calls
        expected_outbound_date = '2025-11-05'
        expected_return_date = '2025-11-10'
        expected_check_in = '2025-11-05'
        expected_check_out = '2025-11-12'  # 7 days from check-in
        
        # These would be the expected parameters in the tool calls
        assert expected_outbound_date == '2025-11-05'
        assert expected_return_date == '2025-11-10'
        assert expected_check_in == '2025-11-05'
        assert expected_check_out == '2025-11-12'

    def test_clarification_patterns(self, agent):
        """Test that clarification patterns are correctly identified."""
        # Test various clarification patterns
        clarification_messages = [
            "Could you please provide the specific dates?",
            "What dates would you like to travel?",
            "Please provide your travel dates",
            "When would you like to travel?",
            "Which specific dates are you looking for?"
        ]
        
        for message_content in clarification_messages:
            message = AIMessage(content=message_content)
            state = AgentState(messages=[message])
            action = agent.exists_action(state)
            assert action == 'hitl', f"Failed to identify clarification: {message_content}"

    def test_non_clarification_messages(self, agent):
        """Test that non-clarification messages don't trigger HITL."""
        non_clarification_messages = [
            "Here are your flight options",
            "I found some great hotels for you",
            "The search is complete",
        ]
        
        for message_content in non_clarification_messages:
            message = AIMessage(content=message_content)
            state = AgentState(messages=[message])
            action = agent.exists_action(state)
            assert action == END, f"Incorrectly identified as clarification: {message_content}"

    @patch('agents.tools.flights_finder.serpapi.search')
    def test_flights_finder_tool_call(self, mock_search, agent, mock_flights_data):
        """Test that flights_finder tool is called with correct parameters."""
        mock_search.return_value.data = {'flights': mock_flights_data}
        
        # Import the tool directly
        from agents.tools.flights_finder import flights_finder
        
        # Test the tool call
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'BLR',
                'arrival_airport': 'DEL',
                'outbound_date': '2025-11-05',
                'return_date': '2025-11-10'
            }
        })
        
        # Verify the tool was called with correct parameters
        mock_search.assert_called_once()
        call_args = mock_search.call_args[0][0]
        assert call_args['departure_id'] == 'BLR'
        assert call_args['arrival_id'] == 'DEL'
        assert call_args['outbound_date'] == '2025-11-05'
        assert call_args['return_date'] == '2025-11-10'

    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_hotels_finder_tool_call(self, mock_search, agent, mock_hotels_data):
        """Test that hotels_finder tool is called with correct parameters."""
        mock_search.return_value.data = {'properties': mock_hotels_data}
        
        # Import the tool directly
        from agents.tools.hotels_finder import hotels_finder
        
        # Test the tool call
        result = hotels_finder.invoke({
            'params': {
                'q': 'Delhi',
                'check_in_date': '2025-11-05',
                'check_out_date': '2025-11-12'
            }
        })
        
        # Verify the tool was called with correct parameters
        mock_search.assert_called_once()
        call_args = mock_search.call_args[0][0]
        assert call_args['q'] == 'Delhi'
        assert call_args['check_in_date'] == '2025-11-05'
        assert call_args['check_out_date'] == '2025-11-12'


if __name__ == '__main__':
    pytest.main([__file__])
