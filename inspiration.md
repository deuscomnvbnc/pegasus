[Skip to main content](https://www.datacamp.com/tutorial/langgraph-agents#main)

LangGraph is a graph-based framework for building AI agents that can reason, plan, and act through interconnected steps. Its distinguishing factor is that it lets us create cyclical, branching workflows with ease, where each node can run an LLM, tool, or function — while managing the state automatically.

This makes LangGraph ideal for building complex, robust, multi-agent systems that need memory, error handling, and real-time decision-making.

In this tutorial, I’ll walk you through the fundamentals and advanced features of LangGraph, from understanding its core components to building stateful, tool-augmented AI agents. If you’re interested in [building multi-agent systems with LangGraph](https://www.datacamp.com/courses/multi-agent-systems-with-langgraph), be sure to check out our hands-on course. You can also view our video tutorial on [building LangGraph agents below](https://www.youtube.com/watch?v=UklCxmEvz2w).

YouTube

## LangGraph Fundamentals

Let’s start by discussing the fundamental building blocks of LangGraph. These elements allow us to build structured, stateful, and scalable workflows for building advanced AI agents.

### State

The state is a shared memory object that flows through the graph. It stores all the relevant information such as messages, variables, intermediate results, and decision history. LangGraph manages the state automatically, making development more efficient.

To complement the State, there are more advanced supporting features like checkpointing, thread-local memory, and cross-session persistence. Throughout the execution, the state is continuously executed, as shown in the diagram below:![Cycle diagram showing state management in LangGraph](https://media.datacamp.com/cms/ad_4nxezrm_grczu7nfih-5fa3busk-f9nknktikff3wi2pnpz5cqvkmbak0h-tukbs21ukogqnbq4sdfahlln2sstkv0gz87dsnz1dma0znea1m3slhwgkjpglbe5u3fammg0hh5cutjq-87b7ea.png)

State management cycle in LangGraph showing continuous updates across nodes

### Node

A node is a single functional unit in the workflow. It can perform a variety of actions, such as:

- Invoking a large language model (LLM)
- Calling a tool or API
- Running a custom Python function
- Routing logic or branching decisions

Each node takes in the current state and returns an updated state.

### Edges and conditional edges

Edges define the transitions between nodes. They determine the control flow of the graph and can support:

- Static connections (for linear progression)
- Cyclical paths (for iterative behaviors)
- Dynamic branching (based on state conditions - created through Conditional Edges)

![Diagram showing how edges connect nodes to define flow in LangGraph](https://media.datacamp.com/cms/ad_4nxfqbiepxsjm7jpk5rczqom89nak6aq2wuukwlihk7o5asokcslczhj3315gu0pk6aapow-_xk2lxyolay2vqne_qsa2nsu12ox0lhaujksy-zb53esdxvorfaszher_sd18oujz-ce9712.png)

Different types of Edges define the flow between nodes and control the information through the graph.

Edges are essential for orchestrating complex agent behaviors.

### Graph and stategraph

A graph in LangGraph defines the structure of the agentic workflow, and it consists of nodes connected by edges.

![Diagram of a LangGraph structure showing nodes and edges forming a workflow](https://media.datacamp.com/cms/ad_4nxccc7z04treniakpyf4gnjcy6q8jko_wntilsvdflahyfckhrbbhaachr3yhlf8vs1kofo2fs75rtliedm_g7kwcuaauawcpiniyjyyykwlhxmltwr5e_xnfefe4bizefvyhjr63w-715008.png)

Graph Structure is a combination of Nodes and Edges.

The StateGraph is a specialized graph that maintains and updates a shared state throughout execution. It enables context-aware decision-making and persistent memory across steps. We can think of this as the fusion of `State` and `Graph`.

### Tool and toolnode

A tool is any external or internal function an agent can call, such as a web search, calculator, or custom utility. There are two types of Tools:

- In-built Tools: Tools which are pre-made and ready to use by Langchain, and can be accessed in the [Documentation.](https://python.langchain.com/docs/integrations/tools/)
- Custom Tools: Tools that we can make ourselves and use in our application (done through the assignment of a decorator and DocString - this will be shown in code later).

A ToolNode is a dedicated node type for executing tools within the graph. It allows us developers to integrate tools without writing additional wrapper logic. We can think of this as the fusion of `Tool` and `Node`.

### Message types

Messages are structured data elements (such as the user input, system output, intermediate responses, etc.) that move through the graph and are stored in the state. They allow for traceability, memory, and context for agent decisions, which helps in making more informed decisions.

There are multiple MessageTypes in LangGraph:

- HumanMessage: Represents input from a user. This is the most common message type used to start or continue a conversation within the graph with the agent.
- AIMessage: Represents the responses generated by the underlying language models. These are stored to maintain conversational memory and inform future actions.
- SystemMessage: Provides context or behavior setup instructions to the LLM (e.g., “You are my personal assistant.”). This message influences how the model responds.
- ToolMessage: Encapsulates the output from a tool. These are crucial when your agent relies on external operations (like calculations or searches) to decide its next steps.
- RemoveMessage: Used to programmatically delete or undo previously added messages from the state. This is helpful for error correction or pruning irrelevant context.
- BaseMessage: The main parent for all message types in LangChain and LangGraph. Every specific message type — like `HumanMessage`, `AIMessage`, or `SystemMessage` — inherits from `BaseMessage`.

## LangGraph Agents

Now we will be coding these Agents in LangGraph, focusing on understanding the different methods and steps involved when coding as well as visualizing these agents.

### Single-agent workflow

Let’s start by creating a single agent with no tools or memory. Let's start off with the imports:

```python
from typing import TypedDict, List
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv

Powered By

Was this AI assistant helpful? Yes No
```

The first line states `TypedDict`, which is a Type-Annotation that is defined like this in Python:

```python
from typing import TypedDict
class Student(TypedDict):
name: str
grade: float
s1: Student = {"name": "Sam", "grade": 92.5}

Powered By

Was this AI assistant helpful? Yes No
```

Essentially, a `TypedDict` is a dictionary that has robust Type-Safety measures, crucial for AI Agent Development.

`HumanMessage` should be familiar to you now, as we discussed this earlier.

`ChatOpenAI`, however, is new. Let's take a slight detour to explain this.

Through Langchain, we can use the `Chat` family, which essentially allows us to use models from many different LLM providers, such as OpenAI, Anthropic, Ollama, etc. through their respective libraries such as `ChatOpenAI`, `ChatAnthropic`, `ChatOllama`, etc.

Fundamentally, their parameters and usage are similar, allowing for modularity in our code. More detailed steps can be found in the [LangChain Documentation](https://python.langchain.com/docs/integrations/chat/).

Lastly, the `StateGraph` we have covered earlier, and the `Start` and `End` are the start and end points of our graph.

Let's proceed onwards:

```python
load_dotenv() # Obtaining over secret keys
# Creation of the state using a Typed Dictionary
class AgentState(TypedDict):
messages: List[HumanMessage] # We are going to be storing Human Messages (the user input) as a list of messages
llm = ChatOpenAI(model="gpt-4o") # Our model choice
# This is an action - the underlying function of our node
def process(state: AgentState) -> AgentState:
response = llm.invoke(state["messages"])
    print(f"\nAI: {response.content}")
    return state
graph = StateGraph(AgentState) # Initialization of a Graph
graph.add_node("process_node", process) # Adding nodes
graph.add_edge(START, "process_node") # Adding edges
graph.add_edge("process_node", END)
agent = graph.compile() # Compiling the graph

Powered By

Was this AI assistant helpful? Yes No
```

Let's discuss the `.add_node()` and `.add_edge()` methods in more detail.

- `add.node()`: There are two main parameters you need to focus on; the name of the node and the underlying action. The underlying action, in our case - `process()` is the main logic behind the node, i.e., what actions are completed when we get to this stage. The name of the node can be anything, even the same as the function, although that could be quite confusing when debugging!
- `add_edge.()`: There are again two main parameters you need to focus on, and these are the start and the end nodes of the Edge. Note that the name of the node is what gets inputted, not the underlying action.

Let’s look at a practical example:

```python
user_input = input("Enter: ")
while user_input != "exit":
agent.invoke({"messages": [HumanMessage(content=user_input)]})
user_input = input("Enter: ")

Powered By

Was this AI assistant helpful? Yes No
```

The above piece of code allows us to call the Agent multiple times. Visually speaking, the AI Agent we have constructed looks like this:

![Diagram illustrating a Sequential Agent executing tasks in a fixed order](https://media.datacamp.com/cms/ad_4nxcvkyvt3r9d7sqt3jht_sxwm0frbxe-chy8xft8lq20utmlh-c8l9nox8sf1s21wjeyprumgo3nozb2uiolk5l2nyihykfp7nnksgaxv2tv0pgms2fzm9phqzsa5a7zeakr-52uiq-c94b45.png)

A Sequential Agent completes tasks step-by-step in a predefined order, without branching or reasoning.

To obtain such a visualization, we can use the following code (Note: we use the compiled graph):

```python
from IPython.display import Image, display
display(Image(agent.get_graph().draw_mermaid_png()))

Powered By

Was this AI assistant helpful? Yes No
```

### React agents

[ReAct Agents](https://campus.datacamp.com/courses/developing-llm-applications-with-langchain/chains-and-agents?ex=6), Reasoning and Acting Agents, are extremely common in industry, due to their ease of creation but robustness. Since they are so common, LangGraph has an inbuilt method we can leverage to create such Agents.

Fortunately, we only need two additional imports:

```python
from langgraph.prebuilt import create_react_agent
from langchain_google_community import GmailToolkit

Powered By

Was this AI assistant helpful? Yes No
```

The `create_react_agent` method is what will create the ReAct agents for us.

```python
tools = [GmailToolkit()] # We are using the Inbuilt Gmail tool
llm = ChatOllama(model="qwen2.5:latest") # Leveraging Ollama Models
agent = create_react_agent(
    model = llm, # Choice of the LLM
    tools = tools, # Tools we want our LLM to have
    name = "email_agent", # Name of our agent
    prompt = "You are my AI assistant that has access to certain tools. Use the tools to help me with my tasks.", # System Prompt
)

Powered By

Was this AI assistant helpful? Yes No
```

The best part about using this is that we can create multiple agents and create more complex architectures.

We can also create our own custom tools.

```python
@tool
def send_email(email_address: str, email_content: str) -> str:
    """
Sends an email to a specified recipient with the given content.
Args:
email_address (str): The recipient's email address (e.g., 'example@example.com')
email_content (str): The body of the email message to be sent
Returns:
str: A confirmation message indicating success or failure
Example:
        >>> send_email('john.doe@example.com', 'Hello John, just checking in!')
'Email successfully sent to john.doe@example.com'
"""
    # Tool Logic goes here
    return "Done!"

Powered By

Was this AI assistant helpful? Yes No
```

As stated above, there are two main things that are important when creating custom tools:

- Decorator: This tells LangGraph that this particular function is a specialized function - a tool.
- Docstring: This is needed to provide the context of what the tool does to the LLM. It is useful to provide examples and descriptions of each parameter since it makes tool-calling more robust.

ReAct Agents look like this:

![Diagram showing how a ReAct Agent works by combining reasoning and action steps](https://media.datacamp.com/cms/ad_4nxe6n-msjcjg2mwhpu-opbm7qmj5uaqnpdgtu_1zgixk1gxtz7fsjockf8k_lxn37nct_-8dy4ud_fimg2hskjsozyrbxaavzvsws5lrsv0bf1hjrl4gr1ecxwvxlhao4hyeri_t-e2e419.png)

_A ReAct Agent alternates between reasoning (thoughts) and actions to solve tasks step-by-step._

### Reducer functions for state growth

When defining the `State` for more complicated, robust agentic systems, it is a good idea to use Reducer Functions or simply `reducers`. `reducers` are data annotations that make sure that each time a node returns a message, it is appended to the existing list in the state, rather than overwriting the previous value. This allows our state to build up the context.

```python
# State with reducer function
class AgentState(TypedDict):
messages: Annotated[list[BaseMessage], operator.add]

Powered By

Was this AI assistant helpful? Yes No
```

This code integrates the reducer function `operator.add` with the state, ensuring all of the messages are preserved.

## Memory Management in LangGraph

In this section we will be focusing on a core component of every agent - Memory. Memory is extremely important to an agent since it provides the context needed to make it more robust and reliable. Let’s explore the different ways we can manage memory in our agents.

### External checkpoint stores

The State is the most important element in LangGraph, and naturally, there are multiple ways to store the state externally. Some of the popular external storage are:

- SQLite
- PostgreSQL
- Amazon S3
- Azure Blob Storage
- Google Cloud Storage
- Mem0

All of these libraries can be found in the [documentation](https://pypi.org/search/?q=langgraph-checkpoint).

For now, we will look at the SQLite:

```python
from langgraph.checkpoint.sqlite import SqliteSaver
memory = SqliteSaver.from_conn_string(":memory:") # This is for connecting to the SQLite database
graph = graph_builder.compile(checkpointer=memory) # Compiling graph with checkpointer as SQLite backend

Powered By

Was this AI assistant helpful? Yes No
```

Using [SQLite](https://www.datacamp.com/tutorial/beginners-guide-to-sqlite) is an easy way to add Persistence to our Agents. Persistence is the ability to maintain context across different interactions.

All of this is for storing and updating the state. Now let's look at how to use and manage that state effectively, especially the `messages` list, which becomes quite large as the conversation continues.

LangGraph provides native support for short-term and long-term memory. Let's explore these.

### Short-term memory

Short-term memory allows our agents to remember message history during a session, making it useful for multi-turn conversations.

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph

checkpointer = InMemorySaver()

builder = StateGraph(...)
graph = builder.compile(checkpointer=checkpointer)

# Invoking the Graph with our message
agent_graph.invoke(
    {"messages": [{"role": "user", "content": "What's the weather today?"}]},
    {"configurable": {"thread_id": "session_42"}},
)

Powered By

Was this AI assistant helpful? Yes No
```

In the above example, the `thread_id` is used for uniquely identifying a conversation or session.

### Long-term memory

Long-term memory persists across multiple sessions and is perfect for remembering things like names, goals, or settings - important things which are required across sessions.

```python
from langgraph.store.memory import InMemoryStore
from langgraph.graph import StateGraph

long_term_store = InMemoryStore()
builder = StateGraph(...)
agent = builder.compile(store=long_term_store)

Powered By

Was this AI assistant helpful? Yes No
```

However, since our conversation can get large, we need a way to limit our message history. This is where trimming comes in.

### Trimming

In the below example, we are removing tokens from the beginning of the message history (due to the line: `strategy="first"`) so that after trimming, we are left with at most 150 tokens.

```python
from langchain_core.messages.utils import trim_messages, count_tokens_approximately

trimmed = trim_messages(
        messages=state["messages"],
        strategy="first",  # remove the messages from beginning
        token_counter=count_tokens_approximately,
        max_tokens=150
    )

Powered By

Was this AI assistant helpful? Yes No
```

### Summarization-based pruning

Another way to reduce message history is by summarization. This allows for preservation of important information throughout the message history, rather than just cutting out tokens from a part of the conversation.

```python
from langmem.short_term import SummarizationNode
from langchain_core.messages.utils import count_tokens_approximately

summary_node = SummarizationNode(
    model=summary_llm,                       # Our summarization LLM
    max_tokens=300,                          # Total token limit
    max_tokens_before_summary=150,           # when to start summarizing
    max_summary_tokens=150,                  # summary size
    token_counter=count_tokens_approximately
)

Powered By

Was this AI assistant helpful? Yes No
```

It is important to note that the summarization is performed by an underlying LLM, in this case `summary_llm`, which can be any LLM.

### Selective deletion

The last main operation needed in Memory Management is Delete. To delete selected messages, we can use this code:

```python
from langchain_core.messages import RemoveMessage

def clean_state(state):
    # Remove all tool-related messages
    to_remove = [RemoveMessage(id=msg.id) for msg in state["messages"] if msg.role == "tool"]
    return {"messages": to_remove}

Powered By

Was this AI assistant helpful? Yes No
```

In the above code, we have deleted all of the tool-related messages, which could be redundant (since realistically, the Tool-Message is for the LLM to craft its answer after using the tool).

However, if we want to delete the entire message history, we can do this:

```python
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from langchain_core.messages import RemoveMessage

def reset_history(state):
    # Remove entire conversation history
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}

Powered By

Was this AI assistant helpful? Yes No
```

## Conclusion

Overall, LangGraph is a powerful library that offers a structured and scalable approach to building agentic systems. Modeling logic as a graph of nodes and edges, with shared state and persistent memory, allows us to develop robust agents that can reason, interact, and adapt over time.

As systems grow in complexity, this framework provides the tools needed to manage memory, coordinate tool use, and maintain long-term context — all while remaining modular and extensible.

With the core components now in place, you're equipped to design and deploy robust AI agents capable of handling real-world workflows.

To keep learning, be sure to check out our course, [Building Multi-Agent Systems With LangGraph](https://www.datacamp.com/courses/multi-agent-systems-with-langgraph). You can also view our [Designing Agentic Systems with LangChain course](https://www.datacamp.com/courses/designing-agentic-systems-with-langchain), and our [tutorial on Agentic RAG](https://www.datacamp.com/tutorial/agentic-rag-tutorial).

## LangGraph Agents FAQs

### What exactly is LangGraph?

**A Python framework that models an AI agent’s logic as a graph of nodes and edges, allowing for reasoning, tool calls, and memory.**

### Why should I choose LangGraph over other agent libraries?

**LangGraph uses a Graph structure to define logic, a key distinguishing factor which other popular agentic frameworks don’t use. LangGraph also offers native support for loops, branching, memory, persistence, and multi-agent workflows—making it ideal for real-world, scalable agent systems.**

### How does LangGraph manage and persist memory?

**It uses a shared state that can be stored short-term (in-memory) or long-term (SQLite, S3, etc.), allowing agents to remember past interactions.**

### Can I use local models instead?

**Of course! LangGraph offers native support for Ollama Models, HuggingFace Models, LlamaCpp, etc.**

### How do I reduce the size of long message histories?

**Use `trim_messages` to discard old tokens or `SummarizationNode` to compress past messages while preserving important context.**

* * *

![Vaibhav Mehra's photo](https://media.datacamp.com/cms/vaibhav-mehra.jpeg?w=128)

Author

Vaibhav Mehra

[LinkedIn](https://www.linkedin.com/in/vaibhav-mehra-main)

Topics

[AI Agents](https://www.datacamp.com/tutorial/category/ai-agents) [Artificial Intelligence](https://www.datacamp.com/tutorial/category/ai) [Large Language Models](https://www.datacamp.com/tutorial/category/large-language-models)

Top DataCamp Courses

Course

### [Designing Agentic Systems with LangChain](https://www.datacamp.com/courses/designing-agentic-systems-with-langchain)

3 hr

9.4K

Get to grips with the foundational components of LangChain agents and build custom chat agents.

[See DetailsRight Arrow](https://www.datacamp.com/courses/designing-agentic-systems-with-langchain) [Start Course](https://www.datacamp.com/users/sign_up?redirect=%2Fcourses%2Fdesigning-agentic-systems-with-langchain%2Fcontinue)

Course

### [Building AI Agents with Google ADK](https://www.datacamp.com/courses/building-ai-agents-with-google-adk)

1 hr

4.2K

Build a customer-support assistant step-by-step with Google’s Agent Development Kit (ADK).

[See DetailsRight Arrow](https://www.datacamp.com/courses/building-ai-agents-with-google-adk) [Start Course](https://www.datacamp.com/users/sign_up?redirect=%2Fcourses%2Fbuilding-ai-agents-with-google-adk%2Fcontinue)

Course

### [Multi-Agent Systems with LangGraph](https://www.datacamp.com/courses/multi-agent-systems-with-langgraph)

2 hr 45 min

4.2K

Build powerful multi-agent systems by applying emerging agentic design patterns in the LangGraph framework.

[See DetailsRight Arrow](https://www.datacamp.com/courses/multi-agent-systems-with-langgraph) [Start Course](https://www.datacamp.com/users/sign_up?redirect=%2Fcourses%2Fmulti-agent-systems-with-langgraph%2Fcontinue)

[See MoreRight Arrow](https://www.datacamp.com/courses-all)

Related

[Tutorial\\
\\
**LangGraph Tutorial: What Is LangGraph and How to Use It?**](https://www.datacamp.com/tutorial/langgraph-tutorial)

LangGraph is a library within the LangChain ecosystem that provides a framework for defining, coordinating, and executing multiple LLM agents (or chains) in a structured and efficient manner.

![Ryan Ong's photo](https://media.datacamp.com/legacy/v1716384390/ryan_ong_6374f19892.jpg?w=48)

Ryan Ong

[Tutorial\\
\\
**Getting Started with Gemini Fullstack LangGraph**](https://www.datacamp.com/tutorial/gemini-fullstack-langgraph)

Set up a full-stack deep AI research assistant, featuring a React frontend and a LangGraph backend.

[![Abid Ali Awan's photo](https://media.datacamp.com/legacy/v1658155691/Abid_Ali_Awan_415cc44670.jpg?w=48)](https://www.datacamp.com/portfolio/kingabzpro)

Abid Ali Awan

[Tutorial\\
\\
**LangGraph Studio Guide: Installation, Set Up, Use Cases**](https://www.datacamp.com/tutorial/langgraph-studio)

LangGraph Studio is a visual development environment for LangChain’s LangGraph framework, simplifying the development of complex agentic applications built with LangChain components.

![Dr Ana Rojo-Echeburúa's photo](https://media.datacamp.com/cms/ana_rojo.png?w=48)

Dr Ana Rojo-Echeburúa

[Tutorial\\
\\
**Mistral Medium 3 Tutorial: Building Agentic Applications**](https://www.datacamp.com/tutorial/mistral-medium-3-tutorial)

Develop a multi-tool agent application using LangGraph, Tavily, Python tool, and Mistral AI API in the DataLab environment.

[![Abid Ali Awan's photo](https://media.datacamp.com/legacy/v1658155691/Abid_Ali_Awan_415cc44670.jpg?w=48)](https://www.datacamp.com/portfolio/kingabzpro)

Abid Ali Awan

[Tutorial\\
\\
**Building LangChain Agents to Automate Tasks in Python**](https://www.datacamp.com/tutorial/building-langchain-agents-to-automate-tasks-in-python)

A comprehensive tutorial on building multi-tool LangChain agents to automate tasks in Python using LLMs and chat models using OpenAI.

[![Bex Tuychiev's photo](https://media.datacamp.com/legacy/v1686304521/Bex_Tuychiev_1fa6cc0c26.jpg?w=48)](https://www.datacamp.com/portfolio/bexgboost)

Bex Tuychiev

![](https://media.datacamp.com/legacy/v1698172699/Richie_3x2_57279e55c0.png?w=750)

[code-along\\
\\
**Introduction to Large Language Models with GPT & LangChain**](https://www.datacamp.com/code-along/introduction-to-large-language-models-gpt-langchain)

Learn the fundamentals of working with large language models and build a bot that analyzes data.

[![Richie Cotton's photo](https://media.datacamp.com/cms/richie-sq.jpeg?w=48)](https://www.datacamp.com/portfolio/richie)

Richie Cotton

[See More](https://www.datacamp.com/tutorial/category/ai-agents) [See More](https://www.datacamp.com/tutorial/category/ai-agents)