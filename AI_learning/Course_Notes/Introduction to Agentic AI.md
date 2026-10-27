---
document_id: Agentic_AI_Introduction
title: Agentic AI Introduction
document_version: 1
source_type: class_notes
source_file:
source:
session_type: live_session
course: Advanced Certificate Programme in Agentic AI and RAG Engineering
session_dates:
  - 2026-25-26
language: en
technical_depth: high
topics:
  - agent, Agentic AI
  - LangChain
  - langflow
  - idempotency
  - tools
rag_ready: false
source_url:
retrieved_at:
speaker_names_preserved:
transcript_cleaned:
---

# Introduction to Agentic AI
- Automate and orchestrate workflows to achieve a defined goal.
- Reason and make decisions based on the task, context, and available information.    
- Call tools and take action, such as querying databases, retrieving information, or executing functions.    
- Evaluate results and adapt the next steps based on the outcome.  
- Observe and correct
- Operate with varying levels of autonomy, from following predefined steps to dynamically selecting actions.  
- **Definition**: An AI agent is a system that uses an AI model to reason, select actions, and use tools to achieve a goal, with a defined level of autonomy.
- Agents need an LLM to reason and act. it also needs memory to process the details and reasoning steps
- Tools are the external functionalities that are provided to an agent for completing a task
- If my agent has access to 10 tools. Each of these tools performs tasks that are of different complexity. is it common practice to use different LLMs for different tools (if they need further LLM calls)
	- The instructor says, this is not common. There is only one LLM
	- **This is ChatGPT response**: **Yes**. Using different LLMs for different tools or tasks is a common architectural pattern. It is often called model routing or model specialization. However, it is not necessary to use a different model for every tool.
- What are guardrails? In the architecture, does it come before the query reaches an agent or after?
	- Guardrails are rules and controls that keep an AI agent safe, reliable, and within its permitted limits.   
	- Guardrails can check user inputs, model outputs, tool calls, and tool results.    
	- Before the agent: Check input for malicious instructions, sensitive data, or disallowed requests.    
	- During execution: Control which tools the agent can use and which actions it can perform.
	- After the agent: Check the response for unsafe content, sensitive data, or policy violations before returning it to the user.
    - Guardrails can operate at multiple stages. They are not limited to one point in the architecture
    - Check documentation of Azure guardrails
    - **Nemo guardrail**: Nvidia tool that is opensource

## RAG vs Agents
- RAG application
	- Retrieves relevant information from a knowledge source.
    - Uses the retrieved information to generate a response.
    - Focuses on knowledge retrieval and grounded answers.
    - Typically follows a predefined processing flow.
- Agentic application
	- Uses an LLM to decide what actions to take to achieve a goal.
    - Can select and call tools, such as APIs, databases, and RAG systems.
    - Can evaluate results and decide the next step.
    - Can execute multi-step workflows with varying levels of autonomy.
- **Key difference**: 
	- RAG provides relevant knowledge to support an answer. An agentic application decides what actions to take and can use RAG as one of its tools.
	- Agentic RAG can have tools that it can call. For e.g., we can have an agent that decides if prompt decomposition must be performed.
## Agent loop
- An agenit is a Loop. The intelligence is in the **router** that decides the process abd the **tools** that it has access to.
	```
	Decide --> call tool --> observe--> answer
	```
- The model returns a structured request - a tool name plus typed arguments.
- The code runs it. We execute the tool and feed the result back. The modelnever runs anything itself.
- Both pattern and API capability. Both providers expose it; your one Tool definition renders to each provider's schema.
- one turn, end to end
```
user: "How many HR docs?"
model - tool_call:
query_sql(
sql="SELECT COUNT(*) ... ")
your code runs it +
observation: 4

model - final answer:
"There are 4 HR documents."
```

## Tool design
- Tool name, schema, description, and idempotency
- **Naming**: A verb, snake_case. Eg. search_web, query_sql,
	- If the tool does complicated task, do not define it with a single verb. **split it up**
- **Schema**
	- Always use pydantic (or any equivalent) schema 
	- Set default for optional values
	- The JSON schema is the function 'parameters'
- **Description**
	- Always provide a clear and concise description as a doc string
	- ```
	  def search_data_catalog(query: str, top_k: int = 5) -> list:
    """
    Search the data catalog for assets that match a query.

    Args:
        query: The business term or data asset to search for.
        top_k: The maximum number of results to return.

    Returns:
        A list of matching data assets and their metadata.
    """
	  ```
- **Idempotency**
	- Idempotency means that repeating the same operation produces the same result as performing it once. 
    - In an AI agent, a tool can use idempotency to prevent duplicate actions when the agent retries a request.
    - When `idempotency=True`, the system indicates that repeated execution should not create additional effects.
    - Example: If an agent submits the same payment request twice, the system processes the payment only once.
    - Important: Setting the flag to `True` does not enforce idempotency by itself. The tool or underlying system must implement it.
	    - Non-idempotent tools need a dedupe key or approval gate **Clinic C4.**
	    - if the retry is deliberate, then there must be an identifier that identifies the repeated implementation
	    - Frameworks will have a router capability that can route the request to a human in the loop when a task is repeated
	- Idempotency must be enforced using frameworks like langgraph or through human in the loop
## Zomato customer care agent demo
- The code base can be found in https://github.com/vishnuap-ai-works/Zomato-CustomerCare-Agent
- 
## Questions to lookup
- What are skills? How is this different to a tool?
- What are guardrails? In the architecture, does it come before the query reaches an agent or after?
- Can the agent decisions/decision making be modified/changed by prompts or other methods?**YES**
- What is the difference between an agent and LLM with tools
	- ```
	resp = client.chat.completions.create(
	model='gpt-5-mini', # a current small model
	messages=[{'role'.'user','content': question}],
	tools=[tool.openai_schema() for tool in tools],
	tool_choice='auto')

	call = resp.choices[0].message.tool_calls[0]
	name = call.function.name
	args =json.loads(call.function.arguments) # {'sql': ... }

	# + run the tool, append the result, call again


	  ```
	- Chat Completions is shown (still supported); OpenAl now recommends the Responses API (
- If docstring is not present will agent go through the code to determine which tool is right to call ? **NO** . The answer is a bit more detailed than a simple binary answer.
- Does agent look at Tool description or docstring or are they same?  If they are not matching what it will choose
- Are LLM calls idempotent?