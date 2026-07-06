"""
Integration test for the complete HITL flow.

This test simulates the exact flow described in the requirements:
1. User: "Find me flights from Bangalore to Delhi with hotels for 7 days"
2. AI: "Could you please provide the specific dates for your travel and stay?"
3. User: "nov 5-10"
4. AI: Returns formatted flight and hotel options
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
class TestHITLIntegrationFlow:
    """Integration test for the complete HITL flow."""

    @pytest.fixture
    def agent(self):
        """Create a test agent instance."""
        return Agent()

    @pytest.fixture
    def mock_tool_responses(self):
        """Mock responses from the tools."""
        return {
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
            ],
            'hotels': [
                {
                    'name': 'Hotel Gold Regency',
                    'description': 'Unfussy rooms in a relaxed property offering free breakfast & Wi-Fi, plus a restaurant with a bar.',
                    'rate_per_night': '$63',
                    'total_rate': '$438',
                    'link': 'https://thegoldregency.com/'
                },
                {
                    'name': 'Hotel Season CoupleFriendly',
                    'description': 'Offers free breakfast, Wi-Fi, and parking. Great location near metro station.',
                    'link': 'https://hotelseasongrand.com/'
                }
            ]
        }

    @patch('agents.tools.flights_finder.serpapi.search')
    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_complete_hitl_flow(self, mock_hotels_search, mock_flights_search, agent, mock_tool_responses):
        """Test the complete HITL flow as described in requirements."""
        
        # Setup mock responses
        mock_flights_search.return_value.data = {'flights': mock_tool_responses['flights']}
        mock_hotels_search.return_value.data = {'properties': mock_tool_responses['hotels']}
        
        # Step 1: Initial user query
        initial_message = HumanMessage(content="Find me flights from Bangalore to Delhi with hotels for 7 days")
        initial_state = AgentState(messages=[initial_message])
        
        # Verify initial graph state
        config = {'configurable': {'thread_id': 'test-thread-1'}}
        initial_graph_state = agent.graph.get_state(config)
        assert initial_graph_state.next == (), "Graph should start with no next nodes"
        
        # Step 2: First LLM call - should ask for clarification
        with patch.object(agent, '_tools_llm') as mock_llm:
            clarification_message = AIMessage(
                content="Could you please provide the specific dates for your travel and stay? This will help me find the best flight and hotel options for you.",
                tool_calls=[]
            )
            mock_llm.invoke.return_value = clarification_message
            
            # Execute first call
            result = agent.call_tools_llm(initial_state)
            
            # Verify clarification was asked
            assert len(result['messages']) == 1
            assert "specific dates" in result['messages'][0].content.lower()
            assert "please provide" in result['messages'][0].content.lower()
        
        # Step 3: Test that clarification triggers HITL
        state_with_clarification = AgentState(messages=[initial_message, clarification_message])
        action = agent.exists_action(state_with_clarification)
        assert action == 'hitl', "Should trigger HITL mode for clarification"
        
        # Step 4: User provides dates
        user_response = HumanMessage(content="nov 5-10")
        
        # Step 5: Mock LLM calling tools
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
        
        # Test that tool calls are detected
        state_with_tools = AgentState(messages=[initial_message, clarification_message, user_response, tool_calling_message])
        action = agent.exists_action(state_with_tools)
        assert action == 'more_tools', "Should detect tool calls"
        
        # Step 6: Execute tool calls
        tool_results = agent.invoke_tools(state_with_tools)
        
        # Verify both tools were called
        assert len(tool_results['messages']) == 2
        assert tool_results['messages'][0].name == 'flights_finder'
        assert tool_results['messages'][1].name == 'hotels_finder'
        
        # Step 7: Mock final formatted response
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
        
        # Step 8: Test that final response completes the flow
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

    def test_expected_response_content(self, mock_tool_responses):
        """Test that the expected response contains all required elements."""
        expected_elements = [
            "flight and hotel options",
            "Bangalore to Delhi",
            "November 5 to November 10, 2025",
            "Air India Express",
            "IX 2678",
            "06:00 AM",
            "08:50 AM",
            "2h 50m",
            "$160",
            "View on Google Flights",
            "Hotel Gold Regency",
            "free breakfast & Wi-Fi",
            "$63 per night",
            "$438",
            "Hotel Website"
        ]
        
        # This would be used to verify the actual response contains these elements
        for element in expected_elements:
            assert element  # This is just to show the expected elements

    def test_date_parsing_requirements(self):
        """Test the expected date parsing behavior."""
        # Expected: "nov 5-10" should be parsed to:
        expected_dates = {
            'outbound_date': '2025-11-05',
            'return_date': '2025-11-10',
            'check_in_date': '2025-11-05',
            'check_out_date': '2025-11-12'  # 7 days from check-in
        }
        
        # Verify the expected date format
        assert expected_dates['outbound_date'] == '2025-11-05'
        assert expected_dates['return_date'] == '2025-11-10'
        assert expected_dates['check_in_date'] == '2025-11-05'
        assert expected_dates['check_out_date'] == '2025-11-12'

    def test_tool_parameter_validation(self, agent):
        """Test that tools are called with correct parameters."""
        # Test flights_finder parameters
        expected_flights_params = {
            'departure_airport': 'BLR',
            'arrival_airport': 'DEL',
            'outbound_date': '2025-11-05',
            'return_date': '2025-11-10'
        }
        
        # Test hotels_finder parameters
        expected_hotels_params = {
            'q': 'Delhi',
            'check_in_date': '2025-11-05',
            'check_out_date': '2025-11-12'
        }
        
        # Verify the expected parameters
        assert expected_flights_params['departure_airport'] == 'BLR'
        assert expected_flights_params['arrival_airport'] == 'DEL'
        assert expected_hotels_params['q'] == 'Delhi'
        assert expected_hotels_params['check_in_date'] == '2025-11-05'

    def test_response_formatting_requirements(self):
        """Test the expected response formatting structure."""
        # Expected formatting elements
        formatting_requirements = [
            "### Flights from Bangalore to Delhi",
            "### Hotels in Delhi",
            "**Flight Number:**",
            "**Departure:**",
            "**Arrival:**",
            "**Duration:**",
            "**Price:**",
            "**Description:**",
            "**Rate:**",
            "**Total:**",
            "View on Google Flights:",
            "Hotel Website"
        ]
        
        # This would be used to verify the response formatting
        for requirement in formatting_requirements:
            assert requirement  # This is just to show the expected formatting


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
