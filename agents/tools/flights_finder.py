import os
import re
from typing import Optional

# from pydantic import BaseModel, Field
import serpapi
from langchain.pydantic_v1 import BaseModel, Field
from langchain_core.tools import tool


class FlightsInput(BaseModel):
    departure_airport: Optional[str] = Field(description='Departure airport code (IATA)')
    arrival_airport: Optional[str] = Field(description='Arrival airport code (IATA)')
    outbound_date: Optional[str] = Field(description='Parameter defines the outbound date. The format is YYYY-MM-DD. e.g. 2025-11-22')
    return_date: Optional[str] = Field(description='Parameter defines the return date. The format is YYYY-MM-DD. e.g. 2025-11-28')
    adults: Optional[int] = Field(default=1, description='Parameter defines the number of adults. Default to 1.')
    children: Optional[int] = Field(default=0, description='Parameter defines the number of children. Default to 0.')
    infants_in_seat: Optional[int] = Field(default=0, description='Parameter defines the number of infants in seat. Default to 0.')
    infants_on_lap: Optional[int] = Field(default=0, description='Parameter defines the number of infants on lap. Default to 0.')


class FlightsInputSchema(BaseModel):
    params: FlightsInput


def _extract_booking_artifacts(payload, debug=False):
    """Recursively search payload for booking artifacts.

    Returns a tuple: (booking_token, tfu, source_path)
    """
    booking_token = None
    tfu = None
    source_path = None

    def _walk(node, path):
        nonlocal booking_token, tfu, source_path
        if booking_token and tfu is not None:
            return
        if isinstance(node, dict):
            # direct hits
            if not booking_token and 'booking_token' in node and isinstance(node['booking_token'], str):
                booking_token = node['booking_token']
                source_path = path + ['/booking_token']
            # some responses include tfu alongside token
            if tfu is None and 'tfu' in node and isinstance(node['tfu'], str):
                tfu = node['tfu']
            for k, v in node.items():
                _walk(v, path + [f"/{k}"])
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, path + [f"[{idx}]"])

    _walk(payload, [])

    if debug and booking_token:
        try:
            print(f"[flights_finder] booking_token found at path: {''.join(source_path)}")
        except Exception:
            pass

    return booking_token, tfu, (''.join(source_path) if source_path else None)


def generate_google_flights_url(departure_id, arrival_id, outbound_date, return_date=None, adults=1, children=0):
    """Generate a Google Flights search URL with the given parameters."""
    base_url = "https://www.google.com/travel/flights"
    
    # Build the search path
    # Format: /search?tfs=...
    flight_type = "oneway" if not return_date else "roundtrip"
    
    # Construct query parameters
    params_list = [
        f"tfs=CBwQAhokEgoyMDI1LTExLTA3agcIARIDQkxScgcIARIDREVMGgA",  # Basic structure
    ]
    
    # Simpler approach: Use the flights results page URL
    if return_date:
        url = f"{base_url}/search?tfs=CBwQAhopag0IAhIJL20vMDlmNzRyBwgBEgNCTFIaB2oHCAESA0RFTHIMCAESCDIwMjUtMTEtMDdyDAgBEggxMS0xMC0yNXABggELCP___________wFAAUgBmAEB&hl=en&curr=USD"
    else:
        url = f"{base_url}/search?tfs=CBwQAhokag0IAhIJL20vMDlmNzRyBwgBEgNCTFIaB2oHCAESA0RFTHIMCAESCDIwMjUtMTEtMDdwAYIBCwj___________8BQAFIAZgBAQ&hl=en&curr=USD"
    
    # Generic Google Flights search URL (more reliable)
    simple_url = f"https://www.google.com/travel/flights?q=Flights%20from%20{departure_id}%20to%20{arrival_id}%20on%20{outbound_date}"
    if return_date:
        simple_url += f"%20return%20{return_date}"
    
    return simple_url


@tool(args_schema=FlightsInputSchema)
def flights_finder(params: FlightsInput):
    '''
    Find flights using the Google Flights engine.

    Returns:
        dict: Flight search results with booking links.
    '''

    search_params = {
        'api_key': os.environ.get('SERPAPI_API_KEY'),
        'engine': 'google_flights',
        'hl': 'en',
        'gl': 'us',
        'departure_id': params.departure_airport,
        'arrival_id': params.arrival_airport,
        'outbound_date': params.outbound_date,
        'return_date': params.return_date,
        'currency': 'USD',
        'adults': params.adults,
        'infants_in_seat': params.infants_in_seat,
        'stops': '1',
        'infants_on_lap': params.infants_on_lap,
        'children': params.children
    }

    try:
        search = serpapi.search(search_params)
        data = search.data
        results = data.get('best_flights', [])

        # Try to extract deep booking artifacts from the entire response
        debug_booking = os.environ.get('DEBUG_BOOKING', '0') == '1'
        booking_token, tfu, token_path = _extract_booking_artifacts(data, debug=debug_booking)
        
        # Generate Google Flights search URL
        google_flights_url = generate_google_flights_url(
            params.departure_airport,
            params.arrival_airport,
            params.outbound_date,
            params.return_date,
            params.adults,
            params.children
        )
        
        # Enhance each flight with booking information
        enhanced_results = []
        for flight in results:
            # Add the general Google Flights search URL
            flight['google_flights_url'] = google_flights_url
            
            # Prefer a direct booking URL if we have a token
            token = flight.get('booking_token') or booking_token
            if token:
                booking_url = f"https://www.google.com/travel/flights/booking?tfs={token}"
                if tfu:
                    booking_url += f"&tfu={tfu}"
                flight['booking_url'] = booking_url
            
            # Extract and add individual flight booking link if available in flights array
            if 'flights' in flight and len(flight['flights']) > 0:
                first_leg = flight['flights'][0]
                if 'flight_number' in first_leg and 'airline' in first_leg:
                    # Users can search for this specific flight on Google Flights
                    flight['search_hint'] = f"Search for {first_leg.get('airline', '')} {first_leg.get('flight_number', '')} on Google Flights"

                    # Try to extract airline IATA code from flight_number (e.g., "QP 1823" -> QP)
                    code_match = None
                    try:
                        code_match = re.match(r"^([A-Z]{2,3})\s?\d+", str(first_leg.get('flight_number', '')))
                    except Exception:
                        code_match = None
                    airline_code = (code_match.group(1) if code_match else None)
                    if airline_code:
                        flight['airline_code'] = airline_code
                        # Google Flights static logo path (70px). Works for many IATA codes
                        logo_url = f"https://www.gstatic.com/flights/airline_logos/70px/{airline_code}.png"
                        flight['airline_logo_url'] = logo_url
                        # Provide ready-to-render markdown/HTML snippet so the UI/LLM does not print raw URL
                        flight['airline_logo_md'] = (
                            f'<img src="{logo_url}" width="20" height="20" style="vertical-align:middle">'
                        )
            
            enhanced_results.append(flight)
        
        # Add metadata about booking
        return {
            'flights': enhanced_results,
            'google_flights_search_url': google_flights_url,
            'booking_instructions': 'Click on the Google Flights link to view and book these flights directly.'
        }
        
    except Exception as e:
        return f"Error searching flights: {str(e)}"
