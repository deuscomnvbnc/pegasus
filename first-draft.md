# Building a Stateful AI Travel Agent with LangGraph

Planning a trip usually involves a dozen open tabs: flights on one screen, hotels on another, and a messy email draft to yourself. What if you could just tell an AI, "Plan a weekend in Paris for me," and have it handle the searching, aggregating, and formatting?

In this post, I’ll walk through how I built an **AI Travel Agent** that does exactly that. By leveraging **LangGraph**, **GPT-4o**, and **Streamlit**, I created an assistant that doesn't just "chat"—it researches, reasons, and works with you to build a perfect itinerary.

## Why LangGraph?

Most simple LLM applications are linear chains: input goes in, result comes out. But real-world tasks like travel planning are **cyclical**. You search for flights, see the arrival time, and *then* search for hotels. Maybe the flight is too expensive, so you go back and change dates.

[LangGraph](https://langchain-ai.github.io/langgraph/) is a framework designed exactly for this. It models the AI's logic as a **graph of nodes and edges**, allowing for:
*   **Cycles**: The agent can loop between searching and reasoning until it has the best answer.
*   **State Management**: It remembers context (dates, preferences) throughout the conversation.
*   **Human-in-the-Loop (HITL)**: Crucially, it lets us **pause** execution to get user approval before taking sensitive actions—like sending an email.

## The Architecture

The system is built around a `StateGraph` that manages the flow of data. Here are the core components:

### 1. The Brain (GPT-4o)
We use two distinct instances of OpenAI's **GPT-4o**:
*   **The Planner**: Dedicated to reasoning and tool calling. It decides *what* to search for next.
*   **The Scribe**: A specialized, low-temperature instance that converts the final raw data into a beautifully formatted HTML email.

### 2. The Tools
The agent isn't just hallucinating flight prices. It connects to real-time data via **SerpAPI**:
*   `flights_finder`: Fetches live schedules and pricing from Google Flights.
*   `hotels_finder`: Retrieves top-rated properties from Google Hotels.

### 3. The Flow
1.  **Start**: You enter a query like "Flights to Tokyo for 2 adults."
2.  **Reasoning Node**: The agent analyzes the request and calls the flight tool.
3.  **Tool Execution**: Real-time data is fetched.
4.  **Loop**: The agent sees the flight times and might automatically decide to search for hotels near the airport.
5.  **Decision**: Once it has enough info, it presents a summary in the UI.

## Human-in-the-Loop: The "Pause" Button

One of the most powerful features of this project is the **email integration**. Once the agent finds the best options, it doesn't just fire off an email into the void.

Using LangGraph's interrupt capabilities, the graph **pauses** dynamically at the `email_sender` node.
*   The UI shows you the drafted itinerary.
*   You can review price, dates, and details.
*   Only when you click "Send Email" does the graph **resume**, generate the HTML, and deliver it via **SendGrid**.

## Tech Stack Overview
*   **Orchestration**: LangGraph
*   **LLM**: GPT-4o
*   **Frontend**: Streamlit
*   **Data**: SerpAPI
*   **Email**: SendGrid

## Wrapping Up

Building this agent highlighted the power of shifting from simple chains to stateful graphs. By treating the agent as a system with memory and decision-making loops, we move from "chatbots" to true "agents" that can perform work.

Check out the code to see how the graph is constructed and try building your own agentic workflow!
