# Product Requirements Document (PRD)
## AI Travel Agent

---

## 1. Product Overview

### Vision
Create an intelligent travel planning assistant that helps users find flights and hotels through natural conversation, with the ability to email professionally formatted travel options.

### Mission
Simplify travel research by allowing users to describe their travel needs in plain English and receive comprehensive, actionable travel options without navigating multiple booking websites.

### Target Users
- **Busy professionals** who want quick travel research
- **Trip planners** comparing multiple options
- **Travel enthusiasts** seeking comprehensive information
- **Anyone** who finds traditional booking sites overwhelming

---

## 2. Product Goals

### Primary Goals
1. **Simplify Travel Search**: Replace complex booking site forms with natural conversation
2. **Save Time**: Aggregate flight and hotel data in one place
3. **Enable Sharing**: Allow users to email travel options to themselves or others
4. **Provide Transparency**: Show all relevant information (prices, times, amenities)

### Success Metrics
- User completes search in under 15 seconds
- Results include all critical information (price, times, ratings)
- Email delivery success rate > 95%
- User doesn't need to visit external sites for basic research

---

## 3. User Stories

### Story 1: Quick Trip Planning
**As a** busy professional  
**I want to** describe my travel needs in one sentence  
**So that** I can quickly see flight and hotel options without filling forms

**Acceptance Criteria**:
- User can type natural language query
- System extracts all necessary parameters
- Results appear within 15 seconds
- All critical info visible (prices, times, ratings)

**Example**:
```
User types: "I need to go to NYC from SF next Monday to Wednesday"
System shows: Flights and hotels with prices, times, and ratings
```

### Story 2: Email Itinerary
**As a** trip planner  
**I want to** email travel options to my family  
**So that** we can review and discuss before booking

**Acceptance Criteria**:
- User can choose to send email
- Email contains all flight and hotel details
- Formatted professionally with images
- Arrives within 30 seconds of sending

**Example**:
```
User reviews results → Clicks "Yes" to email → Fills email form →
Family receives HTML email with all options
```

### Story 3: Comparing Options
**As a** budget-conscious traveler  
**I want to** see multiple flight and hotel options side-by-side  
**So that** I can choose the best value

**Acceptance Criteria**:
- Multiple flights shown (different airlines, times)
- Multiple hotels shown (different star ratings, prices)
- Prices clearly displayed
- Easy to compare options

### Story 4: Detailed Information
**As a** detail-oriented traveler  
**I want to** see comprehensive information about each option  
**So that** I can make informed decisions

**Acceptance Criteria**:
- Flight details: airline, times, duration, aircraft, price
- Hotel details: rating, reviews, amenities, location, price
- Visual elements: logos, photos
- Booking links for each option

### Story 5: Safe Email Sending
**As a** cautious user  
**I want to** review results before they're emailed  
**So that** I don't send incorrect or incomplete information

**Acceptance Criteria**:
- Results displayed before email option appears
- User explicitly chooses to send email
- User confirms recipient and subject
- No automatic sending without approval

---

## 4. Functional Requirements

### FR-1: Natural Language Input
**Description**: Accept travel queries in natural, conversational language

**Requirements**:
- Support free-form text input
- Handle various date formats (relative and absolute)
- Understand common travel terminology
- Extract locations (cities and airport codes)
- Parse passenger counts and types

**Examples**:
- ✅ "Find flights to Paris next week"
- ✅ "I want to go to Tokyo from October 15-22"
- ✅ "Show me hotels in London for 2 adults and 1 child"

### FR-2: Flight Search
**Description**: Search and display flight options

**Requirements**:
- Search round-trip flights
- Support multiple passengers (adults, children, infants)
- Show best available flights
- Include all essential details
- Display airline logos
- Provide booking links

**Mandatory Data Points**:
- Airline name
- Departure/arrival airports and times
- Flight duration
- Price in USD
- Booking URL

**Optional Data Points**:
- Aircraft type
- Service class
- Number of stops

### FR-3: Hotel Search
**Description**: Search and display hotel options

**Requirements**:
- Search by location and dates
- Filter by star rating (optional)
- Support multiple rooms and guests
- Show top 5 rated properties
- Include hotel photos
- Display amenities list
- Provide direct website links

**Mandatory Data Points**:
- Hotel name
- Guest rating and review count
- Price per night and total
- Location information
- Website URL

**Optional Data Points**:
- Hotel description
- Amenities list
- Property images
- Distance to landmarks

### FR-4: Results Display
**Description**: Present search results in user-friendly format

**Requirements**:
- Clear section headers (Flights, Hotels)
- Numbered lists for easy reference
- Consistent formatting
- Inline images (logos, photos)
- Clickable links
- Price prominence

**Layout Requirements**:
- Centered content
- Readable fonts
- Sufficient spacing
- Mobile-friendly

### FR-5: Email Generation
**Description**: Convert results to HTML email

**Requirements**:
- Generate valid HTML
- Preserve all data from results
- Include images and links
- Format professionally
- Support custom sender/recipient

**Email Must Include**:
- All flight options with details
- All hotel options with details
- Working images
- Working links
- Proper HTML structure

### FR-6: Email Delivery
**Description**: Send emails via SendGrid

**Requirements**:
- Accept sender email address
- Accept recipient email address
- Accept custom subject line
- Send via SendGrid API
- Confirm successful delivery
- Report errors clearly

**Validation**:
- All email fields required
- Valid email format
- Non-empty subject

### FR-7: Human Approval Gate
**Description**: Require user approval before sending email

**Requirements**:
- Display results first
- Show email option only after results
- Require explicit user action
- No automatic email sending
- Preserve results during approval process

**User Actions Required**:
1. Review search results
2. Choose "Yes" to send email
3. Fill email form
4. Click "Send Email" button

### FR-8: Session Management
**Description**: Maintain conversation context within session

**Requirements**:
- Initialize agent once per session
- Preserve search results
- Track conversation thread
- Clean up after email sent

**Session Data**:
- Agent instance
- Travel information
- Thread ID
- User input

---

## 5. Non-Functional Requirements

### NFR-1: Performance
- **Response Time**: Search results within 15 seconds
- **Email Delivery**: Email sent within 30 seconds of approval
- **UI Responsiveness**: Immediate feedback on user actions

### NFR-2: Reliability
- **Uptime**: Dependent on external services (OpenAI, SerpAPI, SendGrid)
- **Error Handling**: Graceful degradation on API failures
- **Data Accuracy**: Real-time data from authoritative sources

### NFR-3: Usability
- **Learning Curve**: Zero training required
- **Accessibility**: Screen reader compatible
- **Mobile Support**: Works on all devices
- **Error Messages**: Clear, actionable feedback

### NFR-4: Security
- **API Keys**: Environment variables only
- **Data Privacy**: No persistent storage of searches
- **Email Safety**: User controls all recipients
- **No PII Storage**: Conversation data ephemeral

### NFR-5: Scalability
- **Current**: Single user per session
- **Concurrent Users**: Multiple Streamlit sessions supported
- **Data Volume**: Minimal (in-memory state only)

---

## 6. User Interface Requirements

### UI-1: Main Interface
**Components**:
- Large title with emojis
- Clear instructions
- Multi-line text input
- Submit button
- Sidebar with branding

**Behavior**:
- Clean, uncluttered layout
- Centered design
- Professional appearance

### UI-2: Results Display
**Components**:
- "Travel Information" subheader
- Formatted search results
- Embedded images
- Clickable links

**Behavior**:
- Auto-scroll to results
- All data visible without scrolling horizontally
- Links open in new tabs

### UI-3: Email Form
**Components**:
- Radio button: "Send via email?"
- Email form (conditional)
  - Sender email field
  - Recipient email field
  - Subject field (with default)
  - Submit button

**Behavior**:
- Only visible after successful search
- Collapsed by default
- Expands when "Yes" selected
- Validates before sending

### UI-4: Feedback Messages
**Types**:
- Success: Green confirmation
- Error: Red error message
- Loading: Spinner during processing

**Placement**:
- Above relevant sections
- Clear, not intrusive
- Auto-dismiss on success

---

## 7. Integration Requirements

### INT-1: OpenAI Integration
- **API**: OpenAI Chat Completions
- **Model**: GPT-4o
- **Features**: Function calling, two separate instances
- **Error Handling**: Catch and display API errors

### INT-2: SerpAPI Integration
- **Engines**: Google Flights, Google Hotels
- **Data Format**: JSON responses
- **Error Handling**: Try-catch, return error strings
- **Rate Limits**: Respect SerpAPI limits

### INT-3: SendGrid Integration
- **API**: SendGrid Mail Send
- **Content Type**: HTML emails
- **Error Handling**: Catch exceptions, show user errors
- **Configuration**: Dynamic sender/recipient

---

## 8. Data Requirements

### Search Input Data
**Flight Search**:
- Departure airport (IATA code or city)
- Arrival airport (IATA code or city)
- Outbound date
- Return date
- Passenger counts (adults, children, infants)

**Hotel Search**:
- Location (city, area, landmark)
- Check-in date
- Check-out date
- Number of rooms
- Number of guests (adults, children)
- Star rating preference (optional)

### Output Data
**Flight Results**:
- Airline name and logo URL
- Departure/arrival airports and times
- Duration
- Aircraft type
- Service class
- Price (USD)
- Booking URL

**Hotel Results**:
- Hotel name
- Star rating
- Guest rating and review count
- Price per night and total
- Location description
- Amenities list
- Photo URL
- Website URL

### Email Data
- HTML content (generated)
- Sender email address
- Recipient email address
- Subject line
- SendGrid response status

---

## 9. Business Rules

### BR-1: Search Behavior
- Always search for round-trip flights (not one-way)
- Maximum 1 stop for flights
- Show top 5 hotels by rating
- Default to 1 adult if not specified
- Use current date for "today", "tomorrow" references

### BR-2: Pricing
- All prices displayed in USD
- Include both per-night and total costs for hotels
- Show flight prices per person
- No markup or commission (display actual prices)

### BR-3: Email Sending
- Require user approval before sending
- Allow custom sender/recipient
- Default subject: "Travel Information"
- Send only HTML version (no plain text)
- Clear session data after successful send

### BR-4: Data Freshness
- Never cache search results
- Always fetch real-time data
- Don't persist old prices

### BR-5: Error Handling
- Show user-friendly error messages
- Don't expose technical details
- Allow retry on errors
- Continue gracefully when possible

---

## 10. Use Cases

### Use Case 1: Quick Weekend Trip
**Actor**: Working professional  
**Precondition**: User knows destination and dates  
**Flow**:
1. User types: "Weekend trip to Boston from NYC, next Friday to Sunday"
2. System searches flights and hotels
3. User reviews 3 flight options and 5 hotel options
4. User emails results to partner
5. Both review and book separately

**Postcondition**: User has comprehensive travel options in email

### Use Case 2: Family Vacation Planning
**Actor**: Parent planning family trip  
**Precondition**: Multiple travelers, specific requirements  
**Flow**:
1. User types: "Find flights to Disney World from Chicago, August 10-17, 2 adults and 2 kids under 10"
2. System identifies Orlando (MCO) as destination
3. System searches with child parameters
4. Shows family-friendly hotels
5. User emails to spouse for approval

**Postcondition**: Family can review options together

### Use Case 3: Business Travel
**Actor**: Business traveler  
**Precondition**: Specific dates, flexible on hotels  
**Flow**:
1. User types: "I have a meeting in San Francisco on October 20th, need to fly from Seattle on the 19th and return on the 21st"
2. System searches business-appropriate times
3. Shows hotels near business district
4. User reviews quickly and books immediately via links

**Postcondition**: User has options without lengthy search

### Use Case 4: Comparing Options
**Actor**: Budget-conscious traveler  
**Precondition**: Flexible dates, price-sensitive  
**Flow**:
1. User types: "Show me cheap flights to Europe in November from LAX"
2. System finds best value flights
3. User sees price comparison
4. User books cheapest option via provided link

**Postcondition**: User found best deal quickly

---

## 11. Out of Scope (Current Version)

### Not Included
- ❌ Actual booking or payment processing
- ❌ User authentication or accounts
- ❌ Saved searches or favorites
- ❌ Price alerts or monitoring
- ❌ Multi-destination complex trips
- ❌ Car rental search
- ❌ Activity or restaurant recommendations
- ❌ Travel insurance
- ❌ Visa or passport information
- ❌ Weather information
- ❌ Currency conversion
- ❌ Mobile app (web only)
- ❌ Offline functionality
- ❌ Social sharing
- ❌ Collaborative planning features

### Explicitly Out of Scope
- No payment card storage
- No booking modifications
- No customer support integration
- No loyalty program integration
- No travel agency commission

---

## 12. Assumptions & Dependencies

### Assumptions
1. Users have internet connectivity
2. Users can access web browser
3. Users have basic email understanding
4. Travel dates are future dates
5. Users speak English

### Dependencies

**External Services**:
- OpenAI API availability and pricing
- SerpAPI service availability
- Google Flights data availability
- Google Hotels data availability
- SendGrid email service
- Streamlit cloud/hosting (if deployed)

**Technical Dependencies**:
- Python 3.11 or 3.12
- Required Python packages (see pyproject.toml)
- Environment variables configured
- Network access

**Data Dependencies**:
- SerpAPI has flight data for routes
- Hotels available in destination
- Pricing data current
- Images and logos accessible

---

## 13. Constraints

### Technical Constraints
- Must use Python 3.11 or 3.12 (not 3.14+ currently)
- Requires active API keys (costs money)
- Single-threaded execution
- In-memory state only (not persistent)

### Business Constraints
- No revenue model (informational only)
- No booking commissions
- Dependent on third-party data
- Subject to API rate limits and costs

### Design Constraints
- Web-based only (no native mobile app)
- English language only
- USD currency only
- US locale for searches

### Regulatory Constraints
- No payment processing (no PCI compliance needed)
- No booking (no travel agency license needed)
- No data retention (no GDPR concerns)
- Email only with user consent

---

## 14. Acceptance Criteria

### System-Wide Acceptance
✅ User can search flights using natural language  
✅ User can search hotels using natural language  
✅ Results display within 15 seconds  
✅ All prices shown in USD  
✅ Images and logos display correctly  
✅ Links are clickable and functional  
✅ Email requires user approval  
✅ Email contains all search results  
✅ Errors show user-friendly messages  
✅ Session state managed correctly  

### Flight Search Acceptance
✅ Extracts departure/arrival locations  
✅ Extracts dates (various formats)  
✅ Extracts passenger counts  
✅ Shows multiple flight options  
✅ Displays prices and times  
✅ Shows airline logos  
✅ Includes booking links  

### Hotel Search Acceptance
✅ Extracts location from query  
✅ Uses flight dates for hotel dates  
✅ Shows top 5 hotels  
✅ Displays ratings and reviews  
✅ Shows prices (per night + total)  
✅ Shows hotel images  
✅ Includes website links  

### Email Acceptance
✅ Valid HTML structure  
✅ All images embedded  
✅ All links functional  
✅ Professional appearance  
✅ Delivered successfully  
✅ User receives confirmation  

---

## 15. Edge Cases & Error Handling

### Edge Case 1: Invalid Dates
**Scenario**: User requests travel in the past  
**Expected**: System asks for clarification or assumes future date  
**Actual**: Depends on LLM interpretation

### Edge Case 2: No Results
**Scenario**: SerpAPI returns no flights/hotels  
**Expected**: Inform user, suggest alternatives  
**Actual**: Show empty results with explanation

### Edge Case 3: API Failure
**Scenario**: SerpAPI or OpenAI is down  
**Expected**: Show error message, allow retry  
**Actual**: Exception caught, error displayed

### Edge Case 4: Ambiguous Location
**Scenario**: User says "Portland" (OR or ME?)  
**Expected**: System asks for clarification  
**Actual**: LLM makes best guess or requests clarification

### Edge Case 5: Email Failure
**Scenario**: SendGrid API fails  
**Expected**: Show error, results still visible  
**Actual**: Exception caught, error displayed, results preserved

---

## 16. User Experience Flow

### Happy Path
```
1. User opens app in browser
2. Sees clean interface with input box
3. Types travel query: "Find me flights from LA to Miami next month, 
   and 5-star hotels near South Beach"
4. Clicks "Get Travel Information"
5. Sees loading indicator
6. Results appear (3 flights, 5 hotels)
7. Reviews options
8. Sees email option appear
9. Clicks "Yes" to send email
10. Fills out email form
11. Clicks "Send Email"
12. Sees success message
13. Checks email inbox
14. Receives formatted HTML email
15. Clicks booking links from email
```

**Total Time**: ~2-3 minutes

### Alternative Path: No Email
```
1-6. Same as happy path
7. Reviews options
8. Clicks booking links directly from UI
9. Books on external site
```

### Error Path: API Failure
```
1-4. Same as happy path
5. Error message: "Unable to fetch flight data. Please try again."
6. User clicks button again
7. Retry successful → Results appear
```

---

## 17. Feature Prioritization

### Must Have (P0)
- ✅ Natural language flight search
- ✅ Natural language hotel search
- ✅ Display results with prices
- ✅ Show images and logos
- ✅ Provide booking links

### Should Have (P1)
- ✅ Email generation
- ✅ Email delivery
- ✅ Human approval gate
- ✅ Error handling

### Nice to Have (P2)
- ⚠️ Multiple search refinement
- ⚠️ Save search results
- ⚠️ Price comparison highlighting
- ⚠️ Calendar integration

### Won't Have (P3)
- ❌ Actual booking
- ❌ Payment processing
- ❌ User accounts
- ❌ Saved preferences

---

## 18. Success Criteria

### Product Success
- Users find relevant travel options in <15 seconds
- Email delivery success rate >95%
- Users report satisfaction with result quality
- Reduces time spent on travel research

### Technical Success
- <5% error rate on searches
- API costs under budget
- Response times within SLA
- Zero security incidents

### User Satisfaction
- Users understand how to use without instructions
- Users trust the information provided
- Users successfully book travel using provided links
- Users return for future travel planning

---

## 19. Risks & Mitigations

### Risk 1: API Costs
**Risk**: High usage leads to expensive API bills  
**Mitigation**: Monitor usage, set budget alerts, rate limiting  
**Probability**: Medium | Impact: High

### Risk 2: Data Quality
**Risk**: SerpAPI returns incomplete/incorrect data  
**Mitigation**: Display what's available, show error for missing data  
**Probability**: Low | Impact: Medium

### Risk 3: LLM Hallucination
**Risk**: LLM invents flights/hotels that don't exist  
**Mitigation**: Only use tool results, never LLM-generated travel data  
**Probability**: Very Low | Impact: Critical

### Risk 4: Email Deliverability
**Risk**: Emails go to spam  
**Mitigation**: Use SendGrid best practices, verify sender domain  
**Probability**: Low | Impact: Medium

### Risk 5: Service Downtime
**Risk**: External APIs unavailable  
**Mitigation**: Show clear error messages, retry mechanism  
**Probability**: Low | Impact: High

---

## 20. Future Considerations

### Phase 2 Features
- Car rental search
- Activity recommendations
- Restaurant bookings
- Complete itinerary planning

### Phase 3 Features
- User accounts
- Saved searches
- Price alerts
- Comparison tools

### Phase 4 Features
- Actual booking capability
- Payment processing
- Reservation management
- Trip modifications

### Infrastructure Enhancements
- Persistent database for state
- Multi-language support
- Multiple currencies
- Global deployment

---

## 21. Measurement & Analytics

### Key Metrics to Track

**Usage Metrics**:
- Queries per day
- Searches completed successfully
- Emails sent
- Average query length

**Performance Metrics**:
- Average response time
- API latency breakdown
- Error rates by type
- Success rate

**Quality Metrics**:
- Results with complete data
- Image load success rate
- Link validity rate
- Email delivery rate

**User Behavior**:
- Queries per session
- Email send rate
- External link click rate
- Session duration

---

## 22. Compliance & Legal

### Data Privacy
- No user data stored permanently
- No PII collection beyond email addresses (temporary)
- Email addresses not retained
- No tracking or analytics beyond session

### Terms of Service
- Informational use only
- No booking guarantees
- Prices subject to change
- Links to external booking sites

### Third-Party Compliance
- OpenAI: Comply with usage policies
- SerpAPI: Comply with terms of service
- Google: Display data per guidelines
- SendGrid: Follow email best practices

---

## 23. Glossary

**Agent**: AI system that uses LLM and tools to accomplish tasks  
**LangGraph**: Framework for building stateful LLM applications  
**Tool**: External function the agent can call (flights_finder, hotels_finder)  
**State**: Current conversation context and history  
**Checkpoint**: Saved state snapshot for pause/resume  
**Thread ID**: Unique identifier for a conversation  
**Human-in-the-Loop**: Pattern requiring human approval for actions  
**SerpAPI**: Service providing access to Google search results  
**SendGrid**: Email delivery service  

---

## 24. Open Questions

### Product Questions
- Should we add one-way flight search?
- Should hotels be sortable by price vs. rating?
- Should we support international currencies?
- Should we add multi-city trip planning?

### Technical Questions
- Should state persist across sessions?
- Should we cache common searches?
- Should we add user authentication?
- Should we support mobile apps?

### Business Questions
- What is the revenue model?
- Should we take booking commissions?
- Should we partner with booking platforms?
- What is the target market size?

---

## 25. Appendix

### Example User Scenarios

**Scenario A: Last-Minute Business Trip**
```
Query: "Emergency trip to Chicago tomorrow, return Friday, 
        need hotel near O'Hare airport"
        
Expected: 
- Next-day flights from user's location
- Hotels near ORD
- Quick comparison of options
- Immediate booking links
```

**Scenario B: Vacation Planning**
```
Query: "Family vacation to Hawaii in December, 2 adults, 2 kids (ages 8 and 10),
        prefer 4-star beachfront hotels"
        
Expected:
- Family-friendly flight options
- 4-star hotels with beach access
- Total costs for family of 4
- Amenities relevant to families
```

**Scenario C: Multi-Purpose Trip**
```
Query: "Business conference in Austin Oct 15-18, but I want to extend 
        through the weekend to explore"
        
Expected:
- Midweek arrival flights
- Weekend return flights
- Hotels near conference center
- Total cost breakdown
```

### Reference Links
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [OpenAI Function Calling](https://platform.openai.com/docs/guides/function-calling)
- [SerpAPI Google Flights](https://serpapi.com/google-flights-api)
- [SendGrid Email API](https://docs.sendgrid.com/api-reference/mail-send)
- [Streamlit Documentation](https://docs.streamlit.io/)

