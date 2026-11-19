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
  - 2026-31-10, 2026-11-1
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
## Useful frameworks
- Langchain
- Langraph
- CrewAI
- Autogen
- Langflow: UI based no-code environment to build agentic systems
- Amazon bedrock
**WARNING**: Langchanin and langraph evolve very fast. So ensure the requirements docuent catpures the version that is being used by mentioning **langchain=="version"** 
## Zomato customer care agent demo
- The code base can be found in https://github.com/vishnuap-ai-works/Zomato-CustomerCare-Agent
- The agent is for customar support
- The user asks a question to and the customer care agent responds after accessing the backend services
## What does the system prompt look like for an agent?
```
SYSTEM_PROMPT
Your are a useful assistant with access to tools:
calculator, weatherAPI, webSearch, SQLDB
As per user questions invoke the right tool and genererate the output
if you dont have a tool to invoke simple say "I cannot answer that question"
DB tables: employees(id, name, department, salary),
products(id, name, category, price, stock).
```
- The db table example here is very very simple.  This is where the data management tools come into picture.
- **Warning**: The agent can skip the tool calls and go directly and use its training to handle a task. This cannot be controlled easily. This must be explicitly configured as part of the system prompt. We must write the system prompt that tells the agent that if the tool call does not work or if no proper tool is available, it must not generate a response based on its pretraining.
## What is agent loop?
- The agent will keep trying until it reaches an answer. The concept is much broader than this simple description
- An agent loop is a repeated sequence of operations that allows an AI agent to work towards a goal.
- The agent does not produce one response and stop. Instead, it performs the following steps:
	1. Receive an instruction.
	2. Analyse the current situation.
    3. Decide what action to take.
    4. Execute the action.
    5. Check the result.
    6. Decide what to do next.
- The agent repeats this process until it completes the task or reaches a stopping condition.
- The typical sequence is

|Step|Operation|Description|
|---|---|---|
|1|Input|Receive the task from the user.|
|2|Reason|Analyse the task and determine the next action.|
|3|Act|Execute an action or call a tool.|
|4|Observe|Examine the result of the action.|
|5|Evaluate|Check whether the result satisfies the objective.|
|6|Continue or stop|Repeat the loop or return the final result.|
- ```
  invoke_config = {"recursion_limit":3}
  result = agent.invoke({"meessages"::messages}, config=invoike_config)
  ```
- This is a a feature provided by langchain to control number of iterations an agent can take. 
- ```
max retires = 3
for i in range(3):
try:
	result = agent. invoke({"messages" : messages},config=invoke_config)
	break
except Exception as e:
	print(f"Attempt {i+1} failed: {e}")
	time.sleep(2 ** i) # Exponential backoff) 0, 2, 4
  ```
- In the above codesnippet, the retry parameter handles all types of system failures. The invoke_config controls how many iterations an agent can do inside the try block even when there are not exceptions.
- **Example**: In the demo, the query to the agent was "What is the average salary of an engineer?" The trace of the agent work is shown below
  ```
  >>> Starting agent ...
[(3, 'Carol White', 'Engineering', 105000)]
Tool: db_query, Args: {'query': 'SELECT * FROM employees ORDER BY salary DESC LIMIT 1'}
The highest paid employee is ** Carol White ** from the Engineering department with a salary of ** $105,000 **.
(.venv) (base) anya@AnYas-MacBook-Air LANGVHAIN AGENT % sh run.sh
>>> Starting agent ...
[(None, ) ]
[(1, 'Alice Johnson', 'Engineering', 95000), (2, 'Bob Smith', 'Marketing', 72000), (3, 'Carol White', 'Engineering', 105000), (4,
'David Brown', "HR', 60000), (5, 'Eva Martinez', 'Engineering', 88000)]
Tool: db_query, Args: {'query': "SELECT AVG(salary) as average_salary FROM employees WHERE department = 'engineer'"}
Tool: db_query, Args: {'query': 'SELECT * FROM employees'}
Tool: calculator, Args: {'expression': '(95000 + 105000 + 88000) / 3'}
The average salary of an engineer in the employee table is ** $96,000 **.

Here are the engineering employees and their salaries:
- Alice Johnson: $95,000
- Carol White: $105,000
- Eva Martinez: $88,000

Average = ($95.000 + $105,000 +
000 + $88.000) / 3
0) / 3 = $96.000
  ```
- In the above example, the agent first ran a query and it returned None (checked offline with direct db query. There is not record with department as "engineer"). Then the agent tries to run another query to understand what the data contains. Then it understands that the value to filter is "engineering". Then it understands the result and calls another tool to calculate average.
- When ran again, with a slightly modified system prompt, it followed a different approach. it ran three sql queries.** This demonstrates the probabilistic nature of an agent powered by LLM**
- There was one run of the code where the agent did not perform a web search in spite of calling it out as a fall back option when db query returned no results
- The demo initially used a 7b parameter ollama model. When switched to GPT-5.1, it was able to use the fallback option
- 
## Logging
- We can read agent plan, i.e., what tools the agent calls, what payload is used for each tool, reasoning steps, etc. We can log these for audit purpose. If we are doing some db changes or lookups, we can log those for each step. This will be good for troubleshooting
## RAGAS Evaluation
- What observability tools can we use to log and monitor agent reasoning and tool call details
- How can RAGAS module help in this scenario? It offers these parameters for evaluation. 
	- Refer https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/#topic-adherence:~:text=Response%20Groundedness-,Agents%20or%20Tool%20use%20cases,-Topic%20adherence
	- **Tool adherence**: This metric evaluates the ability of the AI to stay on predefined domains during the interactions. This metric is particularly important in conversational AI systems, where the AI is expected to only provide assistance to queries related to predefined domains.
	- **Tool call accuracy**: This measures how accurately an LLM agent invokes tools compared to expected tool calls. It evaluates both the sequence of tool calls and the accuracy of their arguments. This metric is particularly useful for validating that agents call the right tools with the right parameters in multi-step workflows. The metric requires `user_input` (conversation messages) and `reference_tool_calls` (expected tool calls). It returns a score between 0 and 1, where higher values indicate better performance.
	- **Tool call F1**: This is a metric that return F1-score based on precision and recall of tool calls made by an agent, comparing them to a set of expected calls (`reference_tool_calls`). While `ToolCallAccuracy` provides a binary score based on exact order and content match, `ToolCallF1` complements it by offering a softer evaluation useful for onboarding and iteration. It helps quantify how close the agent was to the expected behavior even if it over- or under-calls.
	- **Agent goal accuracy**: This is a metric that can be used to evaluate the performance of the LLM in identifying and achieving the goals of the user. This is a binary metric, with 1 indicating that the AI has achieved the goal and 0 indicating that the AI has not achieved the goal.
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
- What is agentic loop? So when an agent encounters an error, it always tries to correct itself?
- What is agent memory? How is that tied to infra?