# pylint: disable = invalid-name
import os
import re
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from agents.agent import Agent


def populate_envs(sender_email, receiver_email, subject):
    os.environ['FROM_EMAIL'] = sender_email
    os.environ['TO_EMAIL'] = receiver_email
    os.environ['EMAIL_SUBJECT'] = subject


def send_email(sender_email, receiver_email, subject, thread_id):
    """Generate HTML from the last assistant response and send via SendGrid.

    This function is intentionally decoupled from the LangGraph. It converts
    the latest travel info into HTML with an LLM and sends the email directly.
    """
    try:
        # Ensure we have content to send
        travel_content = st.session_state.get('travel_info') or ''
        if not travel_content:
            st.error('No travel information available to email. Please run a query first.')
            return

        populate_envs(sender_email, receiver_email, subject)

        # Lazy imports to avoid heavy modules at startup
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import SystemMessage
        from agents.agent import EMAILS_SYSTEM_PROMPT
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        # Validate required environment variables
        if not os.environ.get('SENDGRID_API_KEY'):
            st.error('Unable to send email: SENDGRID_API_KEY is not set. Configure it locally or via Fly secrets.')
            return
        if not os.environ.get('FROM_EMAIL'):
            st.error('Unable to send email: FROM_EMAIL is not set.')
            return
        if not os.environ.get('TO_EMAIL'):
            st.error('Unable to send email: TO_EMAIL is not set.')
            return

        with st.status('Preparing email...', expanded=True) as status:
            status.update(label='📧 Converting to HTML format...')

            # Convert markdown-like content to HTML using dedicated system prompt
            email_llm = ChatOpenAI(model='gpt-4o', temperature=0.1)
            messages = [SystemMessage(content=EMAILS_SYSTEM_PROMPT), HumanMessage(content=travel_content)]
            email_response = email_llm.invoke(messages)

            status.update(label='📤 Sending email via SendGrid...')

            message = Mail(
                from_email=os.environ['FROM_EMAIL'],
                to_emails=os.environ['TO_EMAIL'],
                subject=os.environ['EMAIL_SUBJECT'],
                html_content=email_response.content,
            )

            sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
            response = sg.send(message)

            if 200 <= response.status_code < 300:
                status.update(label='✅ Email sent!', state='complete')
                st.success('Email sent successfully!')
                # Optionally keep thread_id; do not clear chat history
            else:
                st.error(f'Failed to send email (status {response.status_code}).')
    except Exception as e:
        st.error(f'Error sending email: {e}')


def initialize_agent():
    if 'agent' not in st.session_state:
        st.session_state.agent = Agent()


def clear_conversation():
    """Reset chat state and thread context."""
    st.session_state.messages = []
    st.session_state.travel_info = None
    st.session_state.thread_id = None
    st.session_state.hitl_mode = False
    st.session_state.hitl_thread_id = None
    st.session_state.clear_status = False


def show_email_button():
    """Email button is currently disabled."""
    print(f"🔍 DEBUG - show_email_button() called (disabled)")
    # Email functionality is disabled
    pass


def get_graph_state_status(thread_id):
    """Determine UI status based on actual graph state, not message content."""
    print(f"🔍 DEBUG - get_graph_state_status() called with thread_id: {thread_id}")
    
    try:
        if not thread_id or 'agent' not in st.session_state:
            print(f"🔍 DEBUG - Missing thread_id or agent, returning 'processing'")
            return "processing"
        
        config = {'configurable': {'thread_id': thread_id}}
        current_state = st.session_state.agent.graph.get_state(config)
        
        # Check what's next in the graph
        next_nodes = current_state.next
        print(f"🔍 DEBUG - Graph state: next_nodes = {next_nodes}")
        
        if not next_nodes:
            # Graph is complete (reached END)
            print(f"🔍 DEBUG - Graph complete (no next_nodes)")
            return "complete"
        elif 'hitl_node' in next_nodes:
            # Graph is interrupted waiting for human input
            print(f"🔍 DEBUG - Graph interrupted (hitl_node in next_nodes)")
            return "interrupted"
        else:
            # Graph is processing (calling tools or formatting)
            print(f"🔍 DEBUG - Graph processing (next_nodes: {next_nodes})")
            return "processing"
            
    except Exception as e:
        # If we can't get graph state, default to processing
        print(f"🔍 DEBUG - Error getting graph state: {e}")
        return "processing"






def get_node_status_message(chunk):
    """Extract user-friendly status message from stream chunk."""
    if 'messages' in chunk and len(chunk['messages']) > 0:
        latest = chunk['messages'][-1]
        
        # Check if it's a tool call
        if hasattr(latest, 'tool_calls') and latest.tool_calls:
            tool_names = [t['name'] for t in latest.tool_calls]
            if 'flights_finder' in tool_names and 'hotels_finder' in tool_names:
                return "🔍 Searching for flights and hotels..."
            elif 'flights_finder' in tool_names:
                return "✈️ Searching for flights..."
            elif 'hotels_finder' in tool_names:
                return "🏨 Searching for hotels..."
            else:
                return f"🔧 Calling tools: {', '.join(tool_names)}..."
        
        # Check if it's a tool result
        if hasattr(latest, 'name') and hasattr(latest, 'content'):
            if latest.name == 'flights_finder':
                return "✅ Flights found, processing results..."
            elif latest.name == 'hotels_finder':
                return "✅ Hotels found, processing results..."
        
        # Check if it's content generation
        if hasattr(latest, 'content') and latest.content and not hasattr(latest, 'tool_calls'):
            return "✍️ Formatting your travel information..."
    
    return "⚙️ Processing..."


def _constrain_inline_images(html: str) -> str:
    """Post-process HTML to constrain inline images for logos/hotel thumbnails.

    - Airline logos (src contains 'airline_logos') → 20x20
    - Other images (e.g., hotel photos) → 64x64, object-fit cover
    """
    if not html:
        return html

    def _rewrite_img(match: re.Match) -> str:
        tag = match.group(0)
        # Extract src
        src_match = re.search(r'src\s*=\s*"([^"]+)"', tag)
        src = src_match.group(1) if src_match else ""

        # Keep airline logos, remove all other images
        if 'airline_logos' in src:
            # Remove existing width/height/style to avoid duplicates
            tag_no_size = re.sub(r'\swidth\s*=\s*"[^"]*"', '', tag)
            tag_no_size = re.sub(r'\sheight\s*=\s*"[^"]*"', '', tag_no_size)
            tag_no_size = re.sub(r'\sstyle\s*=\s*"[^"]*"', '', tag_no_size)
            style = 'vertical-align:middle'
            return re.sub(r'<img', f'<img width="20" height="20" style="{style}"', tag_no_size, count=1)
        else:
            # Remove all hotel and other images completely
            return ''

    return re.sub(r'<img\b[^>]*>', _rewrite_img, html)


def _fix_placeholder_images(html: str) -> str:
    """Replace placeholder text with actual image HTML from tool data."""
    if not html:
        return html
    
    # Replace {airline_logo_md} with actual airline logos based on airline names
    def _replace_airline_logo(match):
        airline_name = match.group(1) if match.group(1) else ""
        
        # Map airline names to IATA codes
        airline_codes = {
            'akasa air': 'QP',
            'indigo': '6E', 
            'air india': 'AI',
            'spicejet': 'SG',
            'vistara': 'UK',
            'goair': 'G8',
            'air asia': 'I5',
            'jet airways': '9W'
        }
        
        # Find matching airline code
        airline_lower = airline_name.lower().strip()
        code = None
        for name, iata_code in airline_codes.items():
            if name in airline_lower:
                code = iata_code
                break
        
        if code:
            return f'<img src="https://www.gstatic.com/flights/airline_logos/70px/{code}.png" width="20" height="20" style="vertical-align:middle">'
        else:
            return '<img src="https://www.gstatic.com/flights/airline_logos/70px/XX.png" width="20" height="20" style="vertical-align:middle">'
    
    # Replace {airline_logo_md} followed by airline name
    html = re.sub(r'\{airline_logo_md\}\s*([A-Za-z\s]+)', _replace_airline_logo, html)
    
    # Replace standalone {airline_logo_md} with generic placeholder
    html = re.sub(r'\{airline_logo_md\}', '<img src="https://www.gstatic.com/flights/airline_logos/70px/XX.png" width="20" height="20" style="vertical-align:middle">', html)
    
    # Remove {image_md} placeholders completely
    html = re.sub(r'\{image_md\}', '', html)
    
    return html






def build_email_dialog():
    @st.dialog('✉️ Send Travel Information', width='medium')
    def show_email_dialog():
        st.markdown('### Email Details')
        with st.form('email_form_dialog'):
            sender = st.text_input('From')
            recipient = st.text_input('To')
            subject = st.text_input('Subject', value='Travel Information')

            with st.expander('Preview email content'):
                st.markdown(st.session_state.get('travel_info') or '')

            submitted = st.form_submit_button('Send Email', type='primary')
            if submitted:
                if sender and recipient and subject:
                    send_email(sender, recipient, subject, st.session_state.thread_id)
                    st.success('Email sent!')
                else:
                    st.error('Please fill all fields')

    return show_email_dialog


def main():
    st.set_option('client.toolbarMode', 'viewer')
    print(f"🔍 DEBUG - main() function called")
    initialize_agent()

    # Initialize chat history
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    # Ensure thread and travel info keys exist
    if 'thread_id' not in st.session_state or not st.session_state.get('thread_id'):
        st.session_state.thread_id = str(uuid.uuid4())
    if 'travel_info' not in st.session_state:
        st.session_state.travel_info = None
    
    print(f"🔍 DEBUG - Session state initialized:")
    print(f"  - messages count: {len(st.session_state.messages)}")
    print(f"  - thread_id: {st.session_state.thread_id}")
    print(f"  - travel_info exists: {bool(st.session_state.get('travel_info'))}")

    # Title row with Restart button when conversation exists
    cols = st.columns([5, 1])
    with cols[0]:
        st.title('✈️ AI Travel Agent')
    with cols[1]:
        if len(st.session_state.messages) > 0:
            st.button('Restart', type='secondary', on_click=clear_conversation)

    # Welcome screen with suggestions if no messages yet
    suggested_text = None
    if len(st.session_state.messages) == 0:
        st.markdown('### Plan your next trip with AI')

        SUGGESTIONS = {
            '✈️ Weekend getaway': 'Find me flights and hotels for a weekend trip to Miami',
            '🏨 Business travel': 'I need a hotel in Chicago for a conference next week',
            '🌴 Family vacation': 'Plan a family trip to Hawaii for 2 adults and 2 kids',
            '🗺️ Explore India': 'Find me flights from Bangalore to Delhi with hotels for 7 days',
        }

        st.caption('Quick suggestions:')
        cols = st.columns(2)
        items = list(SUGGESTIONS.items())
        for i, (label, text) in enumerate(items):
            with cols[i % 2]:
                if st.button(label, key=f'sug-btn-{i}'):
                    suggested_text = text

    # Display existing messages
    for message in st.session_state.messages:
        with st.chat_message(message.get('role', 'assistant')):
            # Allow HTML rendering for images/logos
            st.markdown(message.get('content', ''), unsafe_allow_html=True)

    # Chat input at bottom (always visible) - no placeholder text
    user_message = st.chat_input('')

    # If a suggestion was clicked, treat it as the user's message
    if suggested_text and not user_message:
        user_message = suggested_text

    if user_message:
        # Add and display user message
        st.session_state.messages.append({'role': 'user', 'content': user_message})
        with st.chat_message('user'):
            st.markdown(user_message)

        # Prepare thread id for this interaction (persist between turns)
        thread_id = st.session_state.get('thread_id') or str(uuid.uuid4())
        st.session_state.thread_id = thread_id
        
        # Check if we're in HITL mode and need to resume the graph
        if st.session_state.get('hitl_mode', False):
            # We're in HITL mode, so resume the graph with the user's response
            try:
                config = {'configurable': {'thread_id': st.session_state.hitl_thread_id}}
                
                # Resume the graph from where it was interrupted
                # Pass the user's response as a new message to continue the conversation
                with st.spinner('Processing your response...'):
                    full_response = ""
                    for chunk in st.session_state.agent.graph.stream(
                        {'messages': [HumanMessage(content=user_message)]},
                        config=config,
                        stream_mode='values'
                    ):
                        # Process streaming chunks
                        if 'messages' in chunk and len(chunk['messages']) > 0:
                            latest_message = chunk['messages'][-1]
                            if hasattr(latest_message, 'content') and latest_message.content:
                                fixed = _fix_placeholder_images(latest_message.content)
                                full_response = _constrain_inline_images(fixed)
                
                # Add the final response to messages
                if full_response:
                    st.session_state.messages.append({'role': 'assistant', 'content': full_response})
                    st.session_state.travel_info = full_response
                    print(f"🔍 DEBUG - HITL: Set travel_info (length: {len(full_response)})")
                else:
                    print(f"🔍 DEBUG - HITL: No full_response to set as travel_info")
                
                # Clear HITL mode
                st.session_state.hitl_mode = False
                st.session_state.hitl_thread_id = None
                
                # Set flag to clear status messages
                st.session_state.clear_status = True
                
                # Debug HITL flow completion
                print(f"🔍 DEBUG - HITL flow completed:")
                print(f"  - full_response length: {len(full_response) if full_response else 0}")
                print(f"  - travel_info set: {bool(st.session_state.get('travel_info'))}")
                print(f"  - hitl_mode cleared: {st.session_state.get('hitl_mode', False)}")
                print(f"  - clear_status set: {st.session_state.get('clear_status', False)}")
                
                # Clear any existing status messages immediately
                print(f"🔍 DEBUG - Clearing status messages after HITL completion")
                
                # Rerun to show the updated conversation
                st.rerun()
                
            except Exception as e:
                st.error(f"Error processing your response: {e}")
                st.session_state.hitl_mode = False
                st.session_state.hitl_thread_id = None
                st.rerun()
            
            return  # Exit early after processing HITL response

    # Handle HITL mode - show info message only when waiting for user response
    # Check if we're in HITL mode AND have no user input AND the graph is actually waiting
    if (st.session_state.get('hitl_mode', False) and 
        not user_message and 
        st.session_state.get('thread_id') and
        get_graph_state_status(st.session_state.thread_id) == "interrupted"):
        st.info("🤖 The AI is waiting for your response to continue the conversation.")
        return  # Don't process normal flow when in HITL mode without user input
    
    # Debug HITL mode status
    print(f"🔍 DEBUG - HITL mode check:")
    print(f"  - hitl_mode: {st.session_state.get('hitl_mode', False)}")
    print(f"  - user_message: {user_message}")
    if st.session_state.get('thread_id'):
        graph_status = get_graph_state_status(st.session_state.thread_id)
        print(f"  - graph_status: {graph_status}")
        print(f"  - should_show_waiting: {st.session_state.get('hitl_mode', False) and not user_message and graph_status == 'interrupted'}")
    print(f"  - messages count: {len(st.session_state.messages)}")
    
    # Check if we need to clear status messages
    if st.session_state.get('clear_status', False):
        print(f"🔍 DEBUG - clear_status flag detected, clearing status messages")
        st.session_state.clear_status = False
        # Clear any existing status messages by using empty containers
        st.empty()

    if user_message:
        # Stream assistant response inside a chat bubble
        full_response = ""
        with st.chat_message('assistant'):
            response_placeholder = st.empty()

            try:
                messages = [HumanMessage(content=user_message)]
                config = {'configurable': {'thread_id': thread_id}}

                with st.status('Processing your travel request...', expanded=False) as status:
                    try:
                        # First, try to stream the graph execution
                        for chunk in st.session_state.agent.graph.stream(
                            {'messages': messages},
                            config=config,
                            stream_mode='values'
                        ):
                            # Update status
                            status_msg = get_node_status_message(chunk)
                            status.update(label=status_msg)

                            # Render only AI text content
                            if 'messages' in chunk and len(chunk['messages']) > 0:
                                latest_message = chunk['messages'][-1]

                                is_tool_message = hasattr(latest_message, 'type') and latest_message.type == 'tool'
                                has_tool_calls = hasattr(latest_message, 'tool_calls') and latest_message.tool_calls

                                if hasattr(latest_message, 'content') and latest_message.content and not is_tool_message and not has_tool_calls:
                                    fixed = _fix_placeholder_images(latest_message.content)
                                    full_response = _constrain_inline_images(fixed)
                                    response_placeholder.markdown(full_response, unsafe_allow_html=True)

                        # Check if graph is interrupted (waiting for HITL input)
                        graph_status = get_graph_state_status(thread_id)
                        
                        if graph_status == "interrupted":
                            # Graph is waiting for human input at hitl_node
                            clear_status = st.session_state.get('clear_status', False)
                            print(f"🔍 DEBUG - Status update check: clear_status={clear_status}")
                            if not clear_status:
                                status.update(label='❓ Waiting for your response...', state='running')
                                print(f"🔍 DEBUG - Status updated to waiting")
                            else:
                                # Clear the flag after checking
                                st.session_state.clear_status = False
                                print(f"🔍 DEBUG - Status cleared, flag reset")
                            
                            # Show the clarification question and wait for user input
                            if full_response:
                                st.session_state.messages.append({'role': 'assistant', 'content': full_response})
                                st.session_state.travel_info = full_response
                            
                            # Set a flag to indicate we're in HITL mode
                            st.session_state.hitl_mode = True
                            st.session_state.hitl_thread_id = thread_id
                            
                            # Show input for user response
                            st.info("The AI needs more information to help you. Please provide your response below:")
                            return  # Exit early to show the input
                            
                        elif graph_status == "complete":
                            status.update(label='✅ Complete!', state='complete')
                        else:  # processing
                            # Keep the current processing status from get_node_status_message
                            current_status_msg = get_node_status_message(chunk)
                            status.update(label=current_status_msg, state='running')
                            
                    except Exception as stream_error:
                        # If streaming fails, try invoke instead
                        print(f"Streaming failed, trying invoke: {stream_error}")
                        try:
                            result = st.session_state.agent.graph.invoke(
                                {'messages': messages},
                                config=config
                            )
                            
                            # Process the result
                            if 'messages' in result and len(result['messages']) > 0:
                                latest_message = result['messages'][-1]
                                if hasattr(latest_message, 'content') and latest_message.content:
                                    fixed = _fix_placeholder_images(latest_message.content)
                                    full_response = _constrain_inline_images(fixed)
                                    response_placeholder.markdown(full_response, unsafe_allow_html=True)
                            
                            # Check if we're in HITL mode after invoke
                            graph_status = get_graph_state_status(thread_id)
                            if graph_status == "interrupted":
                                clear_status = st.session_state.get('clear_status', False)
                                print(f"🔍 DEBUG - Status update check (invoke): clear_status={clear_status}")
                                if not clear_status:
                                    status.update(label='❓ Waiting for your response...', state='running')
                                    print(f"🔍 DEBUG - Status updated to waiting (invoke)")
                                else:
                                    # Clear the flag after checking
                                    st.session_state.clear_status = False
                                    print(f"🔍 DEBUG - Status cleared, flag reset (invoke)")
                                if full_response:
                                    st.session_state.messages.append({'role': 'assistant', 'content': full_response})
                                    st.session_state.travel_info = full_response
                                st.session_state.hitl_mode = True
                                st.session_state.hitl_thread_id = thread_id
                                st.info("The AI needs more information to help you. Please provide your response below:")
                                return
                            else:
                                status.update(label='✅ Complete!', state='complete')
                                
                        except Exception as invoke_error:
                            status.update(label='❌ Error occurred', state='error')
                            response_placeholder.markdown(f"Error: {invoke_error}")
                            return

            except Exception as e:
                response_placeholder.markdown(f"Error: {e}")

        # Persist assistant response
        if full_response:
            st.session_state.messages.append({'role': 'assistant', 'content': full_response})
            st.session_state.travel_info = full_response
            print(f"🔍 DEBUG - MAIN: Set travel_info to: {full_response[:100]}...")
        else:
            st.session_state.messages.append({'role': 'assistant', 'content': 'Sorry, I could not generate a response. Please try again.'})
            print(f"🔍 DEBUG - MAIN: No full_response to set as travel_info")

        # Ensure HITL mode is cleared after processing
        if st.session_state.get('hitl_mode', False):
            print(f"🔍 DEBUG - Clearing HITL mode in main flow")
            st.session_state.hitl_mode = False
            st.session_state.hitl_thread_id = None

    # Show email button if graph is complete and travel info is available
    # This should be called regardless of whether there's a user_message
    print(f"🔍 DEBUG - Calling show_email_button() from main flow")
    show_email_button()

    # Custom footer using st.markdown
    footer_html = """
    <style>
    /* Hide Streamlit's default status widget */
    div[data-testid="stStatusWidget"] {
        display: none !important;
    }

    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: white;
        color: black;
        text-align: center;
        padding: 5px;
        font-size: 18px;
        z-index: 999999;
    }
    </style>
    <div class="footer">
        Made by <a href="https://raunaqness.com" target="_blank">Raunaq</a>
    </div>
    """
    st.markdown(footer_html, unsafe_allow_html=True)


if __name__ == '__main__':
    main()
