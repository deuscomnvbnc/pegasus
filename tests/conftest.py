"""
Pytest configuration for AI Travel Agent tests.
"""

import sys
import os
import pytest
from unittest.mock import patch

# Add the project root to the Python path to allow for absolute imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Set up test environment variables
@pytest.fixture(autouse=True)
def setup_test_env():
    """Set up test environment variables."""
    test_env = {
        'OPENAI_API_KEY': 'test-openai-key',
        'SERPAPI_API_KEY': 'test-serpapi-key',
        'SENDGRID_API_KEY': 'test-sendgrid-key',
        'FROM_EMAIL': 'test@example.com',
        'TO_EMAIL': 'user@example.com'
    }
    
    with patch.dict(os.environ, test_env):
        yield


@pytest.fixture
def mock_serpapi():
    """Mock SerpAPI responses for testing."""
    with patch('agents.tools.flights_finder.serpapi.search') as mock_flights, \
         patch('agents.tools.hotels_finder.serpapi.search') as mock_hotels:
        
        # Mock flights response
        mock_flights.return_value.data = {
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
        
        # Mock hotels response
        mock_hotels.return_value.data = {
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
        
        yield mock_flights, mock_hotels


@pytest.fixture
def sample_conversation():
    """Sample conversation data for testing."""
    return {
        'user_query': 'Find me flights from Bangalore to Delhi with hotels for 7 days',
        'ai_clarification': 'Could you please provide the specific dates for your travel and stay? This will help me find the best flight and hotel options for you.',
        'user_response': 'nov 5-10',
        'expected_dates': {
            'outbound_date': '2025-11-05',
            'return_date': '2025-11-10',
            'check_in_date': '2025-11-05',
            'check_out_date': '2025-11-12'
        }
    }
