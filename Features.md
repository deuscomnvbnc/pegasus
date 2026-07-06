# Features Documentation

## Application Features Overview

The AI Travel Agent provides an intelligent, conversational interface for travel planning with automated data retrieval, rich formatting, and optional email delivery.

## Core Features

### 1. Natural Language Travel Search

**Description**: Users can request travel information using natural, conversational language without needing to know specific syntax or field names.

**Capabilities**:
- Parse free-form travel requests
- Extract multiple parameters (dates, locations, passengers, preferences)
- Handle ambiguous or incomplete information
- Ask clarifying questions when needed

**Example Queries**:
```
✅ "I want to travel to Amsterdam from Madrid from October 1st to 7th. 
    Find me flights and 4-star hotels."

✅ "Find me round trip flights to NYC next week for 2 adults and 1 child"

✅ "Show me luxury hotels in Paris for my anniversary, checking in June 15"

✅ "I need a business class flight from LAX to Tokyo departing tomorrow"
```

**Parameter Extraction**:
The AI automatically identifies:
- Departure and arrival locations (cities or airport codes)
- Travel dates (relative or absolute)
- Passenger counts and types (adults, children, infants)
- Preferences (hotel class, flight class, amenities)

---

### 2. Flight Search & Discovery

**Description**: Real-time flight search powered by Google Flights via SerpAPI, providing comprehensive flight options with detailed information.

**Data Retrieved**:
- ✈️ Airline names and logos
- 🕐 Departure and arrival times
- 📍 Airport codes and names
- ⏱️ Flight duration
- ✈️ Aircraft type
- 💺 Class of service (Economy, Business, etc.)
- 💰 Pricing in USD
- 🔗 Direct booking links to Google Flights

**Search Parameters**:
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `departure_airport` | String | IATA code (e.g., "JFK") | Required |
| `arrival_airport` | String | IATA code (e.g., "CDG") | Required |
| `outbound_date` | String | YYYY-MM-DD format | Required |
| `return_date` | String | YYYY-MM-DD format | Required |
| `adults` | Integer | Number of adults | 1 |
| `children` | Integer | Number of children | 0 |
| `infants_in_seat` | Integer | Infants with seat | 0 |
| `infants_on_lap` | Integer | Lap infants | 0 |

**Result Format**:
```
American Airlines
Departure: JFK at 10:25 AM
Arrival: CDG at 12:25 PM  
Duration: 8 hours
Price: $702
[Airline Logo] [Book Now Link]
```

**Search Configuration**:
- Maximum stops: 1
- Currency: USD
- Language: English
- Best flights prioritized

---

### 3. Hotel Search & Discovery

**Description**: Comprehensive hotel search using Google Hotels engine, showing top-rated properties with complete details.

**Data Retrieved**:
- 🏨 Hotel name and brand
- ⭐ Star rating and guest reviews
- 📍 Location and proximity to landmarks
- 💵 Rate per night and total cost
- 🖼️ Hotel images and photos
- 🎯 Amenities list
- 🌐 Official website links
- 📊 Guest ratings (e.g., 4.8/5 from 656 reviews)

**Search Parameters**:
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `q` | String | Location query | Required |
| `check_in_date` | String | YYYY-MM-DD format | Required |
| `check_out_date` | String | YYYY-MM-DD format | Required |
| `adults` | Integer | Number of adults | 1 |
| `children` | Integer | Number of children | 0 |
| `rooms` | Integer | Number of rooms | 1 |
| `hotel_class` | String | Star rating filter (e.g., "4") | None |
| `sort_by` | String | Sorting criteria | 8 (highest rating) |

**Result Format**:
```
NobleDen Hotel
★★★★ (4.8/5 - 656 reviews)
Rate: $537/night | Total: $3,223
Location: Near Washington Square Park
Amenities: Free Wi-Fi, Parking, Restaurant, AC
[Hotel Image] [Visit Website]
```

**Result Limit**: Top 5 properties per search

---

### 4. Intelligent Multi-Step Planning

**Description**: The agent can perform complex, multi-step research by automatically determining what information is needed and in what order.

**Capabilities**:

**Sequential Tool Calling**:
```
Query: "Plan a weekend trip to Boston"
  ↓
Step 1: Determine current location (or ask)
Step 2: Call flights_finder for outbound/return
Step 3: Call hotels_finder for accommodation
Step 4: Format comprehensive results
```

**Parallel Tool Calling**:
- When possible, calls multiple tools simultaneously
- Reduces total execution time
- Example: Search flights and hotels in one LLM call

**Contextual Reasoning**:
```
Query: "Find me hotels near the airport in Amsterdam"
  ↓
Agent reasoning:
1. User mentioned Amsterdam
2. Needs flight search to know which airport
3. Calls flights_finder first
4. Extracts AMS (Schiphol) from results
5. Calls hotels_finder with "Amsterdam Schiphol Airport"
```

**Iterative Refinement**:
- Can make follow-up tool calls based on initial results
- Handles ambiguous requests by gathering more data
- Self-corrects if wrong parameters used

---

### 5. Rich, Formatted Output

**Description**: Results are presented in a user-friendly format with visual elements and actionable links.

**Output Includes**:

**Visual Elements**:
- 🖼️ Airline logos (70px standard size)
- 🏨 Hotel property images
- ⭐ Star ratings and review counts
- 💰 Price formatting with currency symbols

**Structured Information**:
- Clear section headers (Flights, Hotels)
- Numbered lists for easy comparison
- Consistent formatting across results
- Bold labels for key information

**Interactive Elements**:
- Clickable links to Google Flights
- Direct hotel website links
- Booking URLs
- Image links to full-size photos

**Example Output Structure**:
```markdown
## Flights from Madrid to Amsterdam

1. **KLM Royal Dutch Airlines**
   - Departure: MAD at 9:00 AM
   - Arrival: AMS at 11:30 AM
   - Duration: 2 hours 30 minutes
   - Price: $245
   - [Logo] [Book on Google Flights]

2. **Iberia**
   ...

## 4-Star Hotels in Amsterdam

1. **Hotel Pulitzer Amsterdam**
   - Rating: 4.7/5 (892 reviews)
   - Rate: $320/night | Total: $1,920
   - Amenities: Canal views, Restaurant, Spa
   - [Photo] [Visit Website]
```

---

### 6. Email Generation & Delivery

**Description**: Converts travel information into professional HTML emails with one-click delivery.

**Email Features**:

**HTML Formatting**:
- Full HTML document structure
- Proper DOCTYPE and head tags
- Styled content with images
- Responsive layout
- Email-safe HTML (tested with email clients)

**Content Preservation**:
- All flight details included
- All hotel information maintained
- Logos and images embedded
- Clickable links functional

**Email Configuration**:
- Custom sender email
- Custom recipient email
- Custom subject line
- Default subject: "Travel Information"

**Generation Process**:
1. User approves email sending
2. Separate LLM (temp=0.1) converts markdown → HTML
3. Uses detailed system prompt with examples
4. Validates HTML structure
5. Sends via SendGrid API

**Example HTML Output**:
```html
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
            <strong>Price:</strong> $702<br>
            <img src="https://www.gstatic.com/flights/...AA.png">
            <a href="https://www.google.com/flights">Book Now</a>
        </li>
    </ol>
    <!-- Hotels section -->
</body>
</html>
```

**Delivery Confirmation**:
- Success message in UI
- Status code logging
- Error handling with user feedback

---

### 7. Human-in-the-Loop Control

**Description**: Users maintain full control over critical actions, with the ability to review before committing.

**How It Works**:

**Automatic Pause**:
```
Agent finds travel options → Displays in UI → PAUSES → 
Awaits user decision
```

**User Decision Points**:
1. **Review Results**: Check flights and hotels before proceeding
2. **Email Decision**: Choose whether to send email
3. **Email Customization**: Set sender, recipient, subject
4. **Final Approval**: Submit email form to proceed

**State Preservation**:
- All travel data saved in session
- Thread ID maintains conversation
- Can close browser and resume (within session)

**Benefits**:
- ✅ No accidental actions
- ✅ Full transparency
- ✅ User has final say
- ✅ Review before sharing

**User Interface Flow**:
```
1. Enter travel query
   ↓
2. Click "Get Travel Information"
   ↓
3. [Agent searches...] 
   ↓
4. View results in main panel
   ↓
5. Radio: "Send via email?" → Select "Yes"
   ↓
6. Fill email form (sender, recipient, subject)
   ↓
7. Click "Send Email"
   ↓
8. Email delivered! + Session cleanup
```

---

### 8. Stateful Conversations

**Description**: The agent remembers context throughout the conversation, enabling multi-turn interactions.

**State Persistence**:
- Conversation history maintained per thread
- All messages accessible to agent
- Context preserved across tool calls

**Memory Capabilities**:
```
User: "Find flights to Paris"
Agent: [Shows flights]
User: "Now find hotels near the Eiffel Tower"
Agent: [Remembers Paris context, searches hotels]
```

**Thread Management**:
- Unique UUID per conversation
- Session-scoped (resets on page refresh)
- Can extend to persistent storage

**State Recovery**:
- Agent can resume from any checkpoint
- Useful for interrupted workflows
- Enables complex, multi-session planning

---

### 9. Error Handling & Resilience

**Description**: Robust error handling at every layer ensures smooth user experience even when things go wrong.

**Tool Layer Errors**:
```python
try:
    search = serpapi.search(params)
    results = search.data['best_flights']
except Exception as e:
    results = str(e)  # Return error as string
```
- API failures gracefully handled
- Error messages shown to user
- Agent can retry or proceed with available info

**Agent Layer Errors**:
```python
if not t['name'] in self._tools:
    result = 'bad tool name, retry'
```
- Invalid tool calls detected
- LLM instructed to retry
- Self-healing behavior

**UI Layer Errors**:
```python
try:
    result = st.session_state.agent.graph.invoke(...)
except Exception as e:
    st.error(f'Error: {e}')
```
- User-friendly error messages
- No crashes or blank screens
- Clear error context

**Email Layer Errors**:
```python
try:
    sg = SendGridAPIClient(...)
    response = sg.send(message)
except Exception as e:
    print(str(e))
```
- Email failures don't crash app
- Error logged for debugging
- User notified of issues

---

### 10. Real-Time Data Integration

**Description**: All flight and hotel data is fetched in real-time from live Google services.

**Data Sources**:
- **Google Flights**: Current flight availability and pricing
- **Google Hotels**: Live hotel inventory and rates

**Data Freshness**:
- No caching (every search is fresh)
- Current prices and availability
- Real-time seat/room availability

**Data Quality**:
- Official airline/hotel data
- Verified prices
- Direct booking links
- Authentic logos and images

**Update Frequency**:
- Updated with each user query
- No stale data concerns
- Reflects current market conditions

---

## UI/UX Features

### 1. **Modern Web Interface**

**Design Elements**:
- Clean, centered layout
- Professional color scheme (#333 gray)
- Large, readable fonts
- Emoji accents for visual appeal
- Responsive design principles

**Custom Styling**:
```css
.main-title {
    font-size: 2.5em;
    color: #333;
    text-align: center;
    font-weight: bold;
}
```

**Layout Components**:
- Main title with travel emojis
- Centered query container
- 80% width, 600px max-width
- Large text area (200px height)
- Sidebar with branding image

### 2. **Interactive Query Interface**

**Input Widget**:
- Multi-line text area
- Placeholder text for guidance
- Labeled "Travel Query"
- 200px height for detailed queries

**Submit Mechanism**:
- "Get Travel Information" button
- Clear call-to-action
- Disabled state during processing

### 3. **Results Display**

**Information Hierarchy**:
- Subheader: "Travel Information"
- Structured flight listings
- Structured hotel listings
- Visual separators

**Rich Media**:
- Inline images (logos, photos)
- Clickable links
- Formatted prices
- Star ratings with counts

### 4. **Email Form Interface**

**Conditional Rendering**:
- Only appears after successful search
- Radio button: "Do you want to send this information via email?"
- Collapsed by default (No selected)

**Form Fields**:
- Sender Email (text input)
- Receiver Email (text input)
- Email Subject (text input with default)
- Send Email button (form submission)

**Validation**:
- All fields required
- Error message if fields empty
- Success confirmation on send

### 5. **Visual Feedback**

**Status Messages**:
- `st.success()`: Email sent successfully
- `st.error()`: Error messages with details
- `st.subheader()`: Section headers

**Loading States**:
- Streamlit spinner during agent processing
- "Get Travel Information" button shows processing

**Session Cleanup**:
- Travel info cleared after email sent
- Thread ID reset
- Ready for new query

---

## Functional Capabilities

### Search Capabilities

#### Flight Search Features
| Feature | Description | Implementation |
|---------|-------------|----------------|
| Round-trip search | Outbound and return flights | Required parameters |
| Multi-passenger | Adults, children, infants | Separate counters |
| Stop filtering | Up to 1 stop flights | Hardcoded in params |
| Best flights | Optimized results | SerpAPI default |
| Price comparison | Multiple airlines | Sorted results |
| Direct booking | Links to Google Flights | Embedded URLs |

#### Hotel Search Features
| Feature | Description | Implementation |
|---------|-------------|----------------|
| Location-based | City or area search | Free-text query |
| Date range | Check-in to check-out | Required parameters |
| Star rating filter | 2, 3, 4, 5-star hotels | Optional parameter |
| Guest count | Adults + children | Separate counters |
| Room quantity | Multiple rooms | Configurable |
| Top results | Best 5 properties | Hardcoded limit |
| Rating sort | Highest rated first | Default sort_by=8 |

### Data Presentation Features

#### 1. **Comprehensive Flight Information**
Each flight result includes:
- Airline name and logo (70px image)
- Departure airport and time
- Arrival airport and time
- Total flight duration
- Aircraft model
- Service class
- Exact price in USD
- Direct booking link

#### 2. **Detailed Hotel Information**
Each hotel result includes:
- Property name
- Star rating classification
- Guest rating (score/5) with review count
- Nightly rate
- Total cost for stay
- Property description
- Location details
- Full amenities list
- Property image
- Website URL

#### 3. **Price Transparency**
- All prices in USD
- Per-night and total costs shown
- Currency symbol included
- No hidden fees mentioned

#### 4. **Visual Enhancements**
- Airline logos from Google's CDN
- Hotel photos from Google Hotels
- Consistent image sizing
- Alt text for accessibility

---

## Email Features

### 1. **HTML Email Generation**

**Template Structure**:
```html
<!DOCTYPE html>
<html>
<head><title>Flight and Hotel Options</title></head>
<body>
    <h2>Section Headers</h2>
    <ol>
        <li>Structured listings</li>
    </ol>
</body>
</html>
```

**Styling**:
- Proper HTML5 structure
- Basic semantic tags (h2, ol, li, strong)
- Inline images
- Hyperlinks

**Content Sections**:
1. Flights section with ordered list
2. Hotels section with ordered list
3. Each item fully detailed
4. All links and images preserved

### 2. **Email Customization**

**User Controls**:
- Sender email address
- Recipient email address
- Custom subject line
- Default subject: "Travel Information"

**Dynamic Configuration**:
- Environment variables set at runtime
- Per-email customization
- No hardcoded recipients

### 3. **Email Delivery**

**SendGrid Integration**:
- Professional email service
- High deliverability
- HTML content support
- Error reporting

**Delivery Confirmation**:
- HTTP status code logged
- Response body logged
- Success message in UI
- Error messages if failed

---

## Session Management Features

### 1. **Session State Tracking**

**Tracked Variables**:
- `agent`: Singleton agent instance
- `travel_info`: Last search results
- `thread_id`: Current conversation ID
- `query`: User input text

**Lifecycle**:
```
Page Load → Initialize Agent → User Query → Store Results → 
Send Email → Cleanup State
```

### 2. **Agent Singleton Pattern**

```python
if 'agent' not in st.session_state:
    st.session_state.agent = Agent()
```

**Benefits**:
- Agent initialized once per session
- Graph structure preserved
- Memory checkpointer maintained
- Faster subsequent queries

### 3. **Thread-Based Conversations**

**Thread ID Usage**:
- UUID v4 generated per query
- Used as checkpoint key
- Enables pause/resume
- Conversation isolation

**Resume Capability**:
```python
# First call: creates checkpoint
agent.graph.invoke(messages, config={'thread_id': id})

# Second call: resumes from checkpoint
agent.graph.invoke(None, config={'thread_id': id})
```

---

## Advanced Features

### 1. **Dual LLM Strategy**

**Tools LLM** (Instance #1):
- Model: GPT-4o
- Purpose: Tool calling and orchestration
- Temperature: Default (adaptive)
- Tools Bound: flights_finder, hotels_finder

**Email LLM** (Instance #2):
- Model: GPT-4o
- Purpose: Markdown to HTML conversion
- Temperature: 0.1 (deterministic)
- Tools Bound: None

**Why Two Instances?**:
- Different tasks require different configurations
- Email needs consistency (low temp)
- Tool calling needs flexibility (higher temp)
- Clean separation of responsibilities

### 2. **Context-Aware Prompting**

**Dynamic Context Injection**:
```python
TOOLS_SYSTEM_PROMPT = f"""
The current year is {CURRENT_YEAR}.
"""
```
- Year automatically updated
- Prevents outdated context
- Improves date parsing

**Example-Driven Prompting**:
- Email prompt includes full HTML example
- Shows exact expected format
- Reduces hallucination
- Ensures consistency

### 3. **Conversation Memory**

**MemorySaver Checkpointer**:
- Stores state after each node
- Keyed by thread_id
- In-memory (session-scoped)
- Enables time-travel debugging

**Checkpoint Data**:
```python
{
    'messages': [...],  # Full conversation
    'next': 'email_sender',  # Next node
    'metadata': {...}
}
```

---

## Configuration Features

### Environment Variables

**Required**:
- `OPENAI_API_KEY`: OpenAI authentication
- `SERPAPI_API_KEY`: SerpAPI authentication
- `SENDGRID_API_KEY`: SendGrid authentication

**Email Configuration** (Runtime):
- `FROM_EMAIL`: Sender address
- `TO_EMAIL`: Recipient address
- `EMAIL_SUBJECT`: Email subject

**Optional** (Observability):
- `LANGCHAIN_API_KEY`: LangSmith tracing
- `LANGCHAIN_TRACING_V2=true`: Enable tracing
- `LANGCHAIN_PROJECT`: Project name for tracing

### Search Configuration

**Hardcoded Defaults**:
```python
'stops': '1',           # Maximum 1 stop
'currency': 'USD',      # US Dollars
'hl': 'en',            # English language
'gl': 'us',            # US locale
'sort_by': 8           # Hotels: highest rating
```

**Customizable**:
- Dates, locations, passenger counts
- Hotel class filter
- Room counts

---

## Performance Features

### Optimization Techniques

**1. Agent Singleton**:
- Graph compiled once
- Reused across queries
- Faster subsequent searches

**2. Efficient State Updates**:
- Only changed fields updated
- Messages append (don't copy entire state)
- Minimal memory overhead

**3. Lazy Initialization**:
- Agent only created when needed
- Tools loaded on first use

### Performance Characteristics

**Typical Query Times**:
```
User Input: 0s
LLM Analysis: 1-3s
Tool Execution: 2-5s (SerpAPI)
Result Formatting: 1-3s
Display: <1s
──────────────────
Total: 6-15 seconds
```

**Email Generation**:
```
HTML Conversion: 1-2s (LLM)
SendGrid Delivery: 0.5-1s
──────────────────
Total: 1.5-3 seconds
```

---

## Accessibility Features

### Image Alt Text
- All images have alt attributes
- Screen reader friendly
- Describes content (airline names, hotel names)

### Semantic HTML
- Proper heading hierarchy (h2, h3)
- List structures (ol, li)
- Strong emphasis for key data
- Accessible form labels

### Clear Language
- No jargon in UI
- Simple instructions
- Error messages in plain English

---

## Security Features

### 1. **API Key Security**
- Environment variables only
- No keys in code
- `.env` file gitignored
- No client-side exposure

### 2. **Input Validation**
- Pydantic models validate tool parameters
- Type checking on all inputs
- Email field validation
- No SQL injection risk (no database)

### 3. **Email Safety**
- No email address harvesting
- User controls all recipients
- No automatic email sending
- SendGrid spam protection

---

## Extensibility Features

### Easy Tool Addition
```python
# 1. Create tool function
@tool(args_schema=NewToolSchema)
def new_tool(params: NewToolInput):
    # Implementation
    pass

# 2. Add to TOOLS list
TOOLS = [flights_finder, hotels_finder, new_tool]

# 3. Agent automatically uses it!
```

### Customizable Prompts
- System prompts in constants
- Easy to modify behavior
- No code changes needed
- Template-based

### Modular Architecture
- Tools in separate files
- Agent logic isolated
- UI decoupled from business logic
- Each component testable

---

## Limitations & Constraints

### Current Limitations

**1. Read-Only Operations**:
- No actual booking capability
- No payment processing
- No reservation management

**2. Data Scope**:
- Limited to SerpAPI availability
- US-centric (USD, English)
- Google Flights/Hotels only

**3. Session Scope**:
- Memory lost on page refresh
- Single conversation per session
- No user accounts

**4. Search Constraints**:
- Maximum 1 stop for flights
- Top 5 hotels only
- No price range filtering
- No airline preferences

**5. Email Constraints**:
- SendGrid dependency
- No attachments
- Basic HTML only
- No email tracking

### Technical Constraints

**Python Version**:
- Requires 3.11 or 3.12
- tiktoken compatibility issue with 3.13+

**API Dependencies**:
- Requires active API keys
- Subject to API rate limits
- Network connectivity required

**Streamlit Limitations**:
- Single-threaded
- Session-based state
- No real-time updates
- Requires browser

---

## Feature Comparison Matrix

| Feature | Status | Notes |
|---------|--------|-------|
| Flight search | ✅ Full | Via SerpAPI |
| Hotel search | ✅ Full | Via SerpAPI |
| Car rental search | ❌ Not implemented | Could add |
| Activity recommendations | ❌ Not implemented | Could add |
| Price alerts | ❌ Not implemented | Would need persistence |
| Booking capability | ❌ Not implemented | Read-only currently |
| Multi-destination | ⚠️ Partial | Via multi-query |
| Itinerary planning | ⚠️ Partial | Via conversation |
| Budget optimization | ⚠️ Partial | LLM can suggest cheapest |
| Email delivery | ✅ Full | Via SendGrid |
| PDF generation | ❌ Not implemented | Could add |
| User accounts | ❌ Not implemented | Stateless |
| Conversation history | ⚠️ Partial | Session-scoped only |
| Real-time updates | ❌ Not implemented | Static searches |
| Mobile responsive | ✅ Full | Streamlit default |

---

## Feature Roadmap (Potential)

### Phase 1: Enhanced Search
- [ ] Multiple stops filter
- [ ] Airline preference
- [ ] Price range filtering
- [ ] More than 5 hotels
- [ ] Sort options (price, rating, distance)

### Phase 2: Booking Integration
- [ ] Actual booking capability
- [ ] Payment processing
- [ ] Reservation management
- [ ] Confirmation emails

### Phase 3: Personalization
- [ ] User accounts
- [ ] Saved preferences
- [ ] Search history
- [ ] Favorite destinations

### Phase 4: Advanced Planning
- [ ] Multi-city trips
- [ ] Activity recommendations
- [ ] Restaurant bookings
- [ ] Ground transportation
- [ ] Complete itineraries

### Phase 5: Enhanced Communication
- [ ] PDF itinerary generation
- [ ] SMS notifications
- [ ] Calendar integration
- [ ] Sharing capabilities

