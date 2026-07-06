# pylint: disable = http-used,print-used,no-self-use

import datetime
import operator
import os
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from agents.tools.flights_finder import flights_finder
from agents.tools.hotels_finder import hotels_finder

_ = load_dotenv()

CURRENT_YEAR = datetime.datetime.now().year


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]


TOOLS_SYSTEM_PROMPT = f"""You are a smart travel agency. Use the tools to look up information.
    You are allowed to make multiple calls (either together or in sequence).
    Only look up information when you are sure of what you want.
    The current year is {CURRENT_YEAR}.
    If you need to look up some information before asking a follow up question, you are allowed to do that!
    
    IMPORTANT - BOOKING LINKS:
    - ALWAYS include direct booking links for flights. The tool provides 'google_flights_url' - you MUST include this link prominently.
    - Format booking links as: "Book this flight: [Direct Link](URL)" or "View on Google Flights: [Link](URL)"
    - If a specific 'booking_url' is provided, use it. Otherwise, use 'google_flights_url'.
    - Make it easy for users to click and book immediately.
    
    IMPORTANT - LOGOS AND FORMATTING:
    - Display airline logos inline with airline names. Use the 'airline_logo_md' field EXACTLY as provided.
      DO NOT print the literal text "{{airline_logo_md}}" - use the actual HTML snippet from that field.
      Example: If airline_logo_md contains "<img src=...>", use that HTML directly in your output.
    - Display hotel information without any images.
      - Do NOT include any images, placeholders, or image URLs for hotels.
      - Simply display hotel names and information as text only.
      - Example format: **Hotel Name**
    - Use markdown images or simple HTML img tag (width 20-24px for airline logos; ~64px for hotel thumbnails).
    
    IMPORTANT - PRICING:
    - Always include the price of the flight and the price of the hotel with currency.
    - For hotels, format as:
      Rate: $581 per night
      Total: $3,488
    
    IMPORTANT - AIRLINE FILTER HINT (optional):
    - When referencing a specific flight, include the airline code (e.g., QP) if provided, to help users filter on Google Flights.
    
    Remember: Users need actionable booking links - this is critical for the user experience!
    """

TOOLS = [flights_finder, hotels_finder]

EMAILS_SYSTEM_PROMPT = """Your task is to convert structured markdown-like text into a valid HTML email body.

- Do not include a ```html preamble in your response.
- The output should be in proper HTML format, ready to be used as the body of an email.
Here is an example:
<example>
Input:

I want to travel to New York from Madrid from October 1-7. Find me flights and 4-star hotels.

Expected Output:

<!DOCTYPE html>
<html>
<head>
    <title>Flight and Hotel Options</title>
</head>
<body>
    <h2>Flights from Madrid to New York</h2>
    <ol>
        <li>
            <strong>American Airlines</strong><br>
            <strong>Departure:</strong> Adolfo Suárez Madrid–Barajas Airport (MAD) at 10:25 AM<br>
            <strong>Arrival:</strong> John F. Kennedy International Airport (JFK) at 12:25 PM<br>
            <strong>Duration:</strong> 8 hours<br>
            <strong>Aircraft:</strong> Boeing 777<br>
            <strong>Class:</strong> Economy<br>
            <strong>Price:</strong> $702<br>
            <img src="https://www.gstatic.com/flights/airline_logos/70px/AA.png" alt="American Airlines"><br>
            <a href="https://www.google.com/flights">Book on Google Flights</a>
        </li>
        <li>
            <strong>Iberia</strong><br>
            <strong>Departure:</strong> Adolfo Suárez Madrid–Barajas Airport (MAD) at 12:25 PM<br>
            <strong>Arrival:</strong> John F. Kennedy International Airport (JFK) at 2:40 PM<br>
            <strong>Duration:</strong> 8 hours 15 minutes<br>
            <strong>Aircraft:</strong> Airbus A330<br>
            <strong>Class:</strong> Economy<br>
            <strong>Price:</strong> $702<br>
            <img src="https://www.gstatic.com/flights/airline_logos/70px/IB.png" alt="Iberia"><br>
            <a href="https://www.google.com/flights">Book on Google Flights</a>
        </li>
        <li>
            <strong>Delta Airlines</strong><br>
            <strong>Departure:</strong> Adolfo Suárez Madrid–Barajas Airport (MAD) at 10:00 AM<br>
            <strong>Arrival:</strong> John F. Kennedy International Airport (JFK) at 12:30 PM<br>
            <strong>Duration:</strong> 8 hours 30 minutes<br>
            <strong>Aircraft:</strong> Boeing 767<br>
            <strong>Class:</strong> Economy<br>
            <strong>Price:</strong> $738<br>
            <img src="https://www.gstatic.com/flights/airline_logos/70px/DL.png" alt="Delta Airlines"><br>
            <a href="https://www.google.com/flights">Book on Google Flights</a>
        </li>
    </ol>

    <h2>4-Star Hotels in New York</h2>
    <ol>
        <li>
            <strong>NobleDen Hotel</strong><br>
            <strong>Description:</strong> Modern, polished hotel offering sleek rooms, some with city-view balconies, plus free Wi-Fi.<br>
            <strong>Location:</strong> Near Washington Square Park, Grand St, and JFK Airport.<br>
            <strong>Rate per Night:</strong> $537<br>
            <strong>Total Rate:</strong> $3,223<br>
            <strong>Rating:</strong> 4.8/5 (656 reviews)<br>
            <strong>Amenities:</strong> Free Wi-Fi, Parking, Air conditioning, Restaurant, Accessible, Business centre, Child-friendly, Smoke-free property<br>
            <img src="https://lh5.googleusercontent.com/p/AF1QipNDUrPJwBhc9ysDhc8LA822H1ZzapAVa-WDJ2d6=s287-w287-h192-n-k-no-v1" alt="NobleDen Hotel"><br>
            <a href="http://www.nobleden.com/">Visit Website</a>
        </li>
        <!-- More hotel entries here -->
    </ol>
</body>
</html>

</example>


"""


class Agent:

    def __init__(self):
        self._tools = {t.name: t for t in TOOLS}
        self._tools_llm = ChatOpenAI(model='gpt-4o').bind_tools(TOOLS)

        builder = StateGraph(AgentState)
        builder.add_node('call_tools_llm', self.call_tools_llm)
        builder.add_node('invoke_tools', self.invoke_tools)
        builder.add_node('hitl_node', self.hitl_node)
        builder.add_node('error_node', self.error_node)
        builder.set_entry_point('call_tools_llm')

        builder.add_conditional_edges('call_tools_llm', Agent.exists_action, {
            'more_tools': 'invoke_tools', 
            'hitl': 'hitl_node', 
            'error': 'error_node', 
            END: END
        })
        builder.add_edge('invoke_tools', 'call_tools_llm')
        builder.add_edge('hitl_node', 'call_tools_llm')
        builder.add_edge('error_node', END)
        memory = MemorySaver()
        self.graph = builder.compile(checkpointer=memory, interrupt_before=['hitl_node'])

        print(self.graph.get_graph().draw_mermaid())

    @staticmethod
    def exists_action(state: AgentState):
        result = state['messages'][-1]
        
        # If there are tool calls, go to invoke_tools
        if len(result.tool_calls) > 0:
            return 'more_tools'
        
        # Check if LLM is asking for clarification or more information
        content = result.content.lower() if result.content else ""
        
        # More specific clarification patterns - only match when actually asking questions
        clarification_patterns = [
            'what dates', 'what time', 'what city', 'what airport',
            'when would you like', 'when do you want', 'when are you',
            'where would you like', 'where do you want', 'which dates',
            'which city', 'which airport', 'how many people',
            'could you please provide', 'can you please provide',
            'please provide', 'please specify', 'please clarify',
            'need more information', 'additional information',
            'more details about', 'which specific'
        ]
        
        # Check if this looks like a clarification request
        is_clarification = any(pattern in content for pattern in clarification_patterns)
        
        # Check if this looks like an error or unsupported query
        error_indicators = [
            'sorry', 'cannot', 'unable', 'not supported', 'not available',
            'error', 'invalid', 'not found', 'not recognized', 'don\'t understand',
            'not sure', 'confused', 'unclear'
        ]
        
        # More nuanced error checking: don't route to error_node if we already have some results.
        # This prevents the generic error message from being appended to a partially successful response.
        has_results = "flight" in content or "hotel" in content or "option" in content
        is_error = any(indicator in content for indicator in error_indicators) and not has_results
        
        # Debug logging
        print(f"🔍 DEBUG - exists_action analysis:")
        print(f"  - content length: {len(content)}")
        print(f"  - is_clarification: {is_clarification}")
        print(f"  - is_error: {is_error}")
        print(f"  - matched patterns: {[p for p in clarification_patterns if p in content]}")
        
        # Route based on content analysis
        if is_error:
            print(f"🔍 DEBUG - Routing to error_node")
            return 'error'
        elif is_clarification:
            print(f"🔍 DEBUG - Routing to hitl_node")
            return 'hitl'
        else:
            # No tools needed and no clarification/error - graph complete
            print(f"🔍 DEBUG - Routing to END")
            return END

    def email_sender(self, state: AgentState):
        print('Sending email')
        email_llm = ChatOpenAI(model='gpt-4o', temperature=0.1)  # Instantiate another LLM
        email_message = [SystemMessage(content=EMAILS_SYSTEM_PROMPT), HumanMessage(content=state['messages'][-1].content)]
        email_response = email_llm.invoke(email_message)
        print('Email content:', email_response.content)

        message = Mail(from_email=os.environ['FROM_EMAIL'], to_emails=os.environ['TO_EMAIL'], subject=os.environ['EMAIL_SUBJECT'],
                       html_content=email_response.content)
        try:
            sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
            response = sg.send(message)
            print(response.status_code)
            print(response.body)
            print(response.headers)
        except Exception as e:
            print(str(e))

    def call_tools_llm(self, state: AgentState):
        messages = state['messages']
        messages = [SystemMessage(content=TOOLS_SYSTEM_PROMPT)] + messages
        message = self._tools_llm.invoke(messages)
        return {'messages': [message]}

    def invoke_tools(self, state: AgentState):
        tool_calls = state['messages'][-1].tool_calls
        results = []
        for t in tool_calls:
            print(f'Calling: {t}')
            if not t['name'] in self._tools:  # check for bad tool name from LLM
                print('\n ....bad tool name....')
                result = 'bad tool name, retry'  # instruct LLM to retry if bad
            else:
                result = self._tools[t['name']].invoke(t['args'])
            results.append(ToolMessage(tool_call_id=t['id'], name=t['name'], content=str(result)))
        print('Back to the model!')
        return {'messages': results}

    def hitl_node(self, state: AgentState):
        """Human-in-the-Loop node for handling clarifications and user input.
        
        This node pauses the graph execution and waits for human input.
        The graph will be resumed with the user's response.
        """
        print('HITL: Waiting for human input...')
        
        # The graph will pause here due to interrupt_before=['hitl_node']
        # When resumed, the user's response will be in the messages
        # We just need to pass through the state
        return state

    def error_node(self, state: AgentState):
        """Error handling node for unsupported queries and error scenarios.
        
        This node provides a graceful error response and ends the conversation.
        """
        print('Error node: Handling unsupported query or error scenario')
        
        # Get the last message to understand what went wrong
        last_message = state['messages'][-1]
        error_content = last_message.content if last_message.content else "I encountered an error processing your request."
        
        # Create a helpful error message
        error_response = f"""I apologize, but I encountered an issue with your request: {error_content}

Please try rephrasing your question or ask for something more specific. I can help you with:
- Finding flights between cities
- Searching for hotels in specific locations
- Planning travel itineraries
- Comparing travel options

What would you like to know about travel planning?"""
        
        from langchain_core.messages import AIMessage
        return {'messages': [AIMessage(content=error_response)]}
