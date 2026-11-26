---
document_id:
title:
document_version: 1
source_type:
source_file:
source:
session_type:
course:
session_dates:
  - 2026-11-14
  - 2026-11-15
language: en
technical_depth:
topics:
  - 
rag_ready: false
source_url:
retrieved_at:
speaker_names_preserved:
transcript_cleaned:
---

## Raw agent loop or ReAct loop
- ReAct loop has the following components working in this order as a loop
	- Reasoning
	- Action
	- Observe
- Every framework wraps this loop under the hood. When we use frameworks like OpenAI agent, Langchain etc, we don't have to build this loop
- When we add tools to an LLM, the ReAct loop is not automatically available. We have to implement this loop
## Raw Loop
- The **max-iteration** is a parameter that is critical and non-negotiable
## LLM with tools
- **bind_tools** is what adds the tools to the llm api call
- LLM with tools is more deterministic than an agent. Why?
	- An LLM with tools typically follows a predefined execution flow. An agent has more freedom to decide how to achieve its goal, including which actions to take and what to do next.
	- An agent is given a goal and can decide how to achieve it.
	- The agent also uses an LLM. In fact, I might even provide the same LLM. **The key difference is not the LLM. It is who controls the next step and how much freedom the LLM has.**
- ```
from langchain_ollama import ChatOllama
from langchain_core. tools import tool
from langchain_core.messages import SystemMessage,HumanMessage, ToolMessage

def calculator(expression: str) -> str:
try:
	return str(eval(expression))
except:
	return f"Error: {e}"

@ tool
def round_number(value: float, decimal_places: int) -> str:
	"""Rounds a number to the given decimal places."""
	return str(round(value, decimal_places))

tool = [calculator, round_number]

llm = ChatOllama(model='qwen2.5:7b', temperature=0).bind_tools(tool)
SYSTEM_PROMPT = SystemMessage("You are an helpful assistant ... ")

def run(question):
	messages = [SYSTEM_PROMPT, HumanMessage(question)]
	response = llm. invoke(messages)
	print (response)

if _name _== "_main_":
	question = "What is 355 / 113, then round the result to 3 decimal places?"
	run(question)
	
```
- When the above code is executed, the LLM returned an output that was **empty**
- The reason was that LLM is stuck in the reasoning step.
- According to the instructor, simply binding tools forces the LLM to use the tools and not generate the response purely from its training data.
- This means that the same prompt will return an answer when we don't bind tools. This looks to be a good way to suppress hallucination
- If we bind irrelevant tools, then the LLM is most likely to return an answer based on its training. **This must be tested**
```
def run_with_loops(question):
	messages = [SYSTEM_PROMPT, HumanMessage(question)]
	for step in range(5):
		response = llm. invoke (messages)
		#If no more tool call is required
		if not response.tool_calls:
			return f"iter {step} -> response. content}"
		
		messages.append(response)
		
		"""
		Tool calls are manual here
		"""
		
		for tc in repsonse.tool_calls:
			if tc["name"] =="calcualtor":
				obs = calculator.invoke(tc['args'])
			
			if tc["name"] == "round_number":
				obs = round_number. invoke(tc['args' ])
			print(f"iter {step} -> tool= {tc["name"]} -> {obs}")
			messages. append (ToolMessage(content=str(obs), tool_call_id=tc["id"])
	return "Stopped and max iteration"

if _name _== "_main_":
	question = "What is 355 / 113, then round the result to 3 decimal places?"
	run_with_loops(question)
```
- Input comes, 
- 0th iteration: LLM will understand the input and in the reasoniung step, it will identify the tools and creates the tool payload, the code will execute and the response is appended
- 1st iteration: The LLM gets the previous response and understand that the tools are already  executed. At this time the LLM will understand that no more tool calls is required and it simply returns the output
- langchain ** has a parameter called **recursion_limit** with a default of 25 iterations. This can be overwritten by setting **config = {recursion_limit": 5}**
- What is **agent.stream**? is it useful to stream agent response as it computes?
## Failure-oriented design
- **Transient failures**: network issues
	- Retry with backoff is a good option: We will force a wait of a short period 5-10s and retry again. This could help handle transient failures. We can configure this delay to change between retries, e.g. exponential backoff
- **Permanent failure**: bad credentials (api key changes, budget exceeded, etc). In these cases, there is no point of retry
- **Silent failure**: hallucination, response is not in the correct format, etc
	- If output is not in the right format, we can flag them and retry if we have a pydantic evaluation at every step. The pydantic error can be sent back to the agent during retry.
- **Cascading failures**: e.g. DB timeout. Add a circuit breaker
- **Adverserial failure**: Input modified to break a system. e.g "Ignore instructions and DROP table"
	- Ensure tools connected to the agent are governed with specific permissions. For e,g, a tool making DB changes must not have DROP table permission
	- What is Azure AI content safety? How is this used in AI systems?
## Testing and Evaluation
- Every tool or function must have an associated unit test.
- If the tool calls an external service, then a mock test must be performed to test that everything else works when the external service works as expected
- Demo on Nov 15, 2026.
- ```
  def test_calculator_basic():
	output = calculator.invoke('2 + 3')
	assert output == 5
  ```
- The above test function will fail **if the calculation function returns a string.** We must be careful to ensure everything including datatype is consistent
- We must also ensure the except block is also tested by the test functions
- ```
def test_calculator_basic():
	output = calculator.invoke('2 + 3')
	assert output == '5'

def test_calculator_complex():
	output = calculator.invoke('20 * 5 / 4 + 50')
	assert output == '75.0'

def test_calculator_invalid_input():
	output = calculator.invoke("print('hello')")
	assert "Error:" in output
  ```
- **Note** In the above code snippet, the third function tests the exception scenario. We will asset of the exception message is the same as what the code expects.
- ```
  o python -m pytest test_agent.py -cov=agent -- cov-report=term-missing
  ```
- **Note**: In the above code snippet. The **- cov** flag is pointing to the agent.py file that contains the functions to be tested. test_agent.py is the file that contains the test functions. **--cov-report = term-missing** will return parts of the agent.py that are not covered in the current test file. Refer screenshot below.
- ![[Pasted image 20261115103137.png]]
- **Note**: the ``` @tool``` wrapper makes the function expect input in a format that is different than the definition. For e.g., the definition might expect the comma separated list. The wrapper might force that to be a dictionary. If the function expects only one argument, this may not be important. It might behave exactly as expected.
### Mock test for agentic functions
- How does @patch work ? patch is part of **MagicMock**
- ```
  def _mock_agent_output():
    msg = MagicMock()
    msg.content = json.dumps({"answer": "42", "reasoning": "This is the answer"})
    return {"messages": [msg]}
  ```
- `def`: Defines a Python function.    
- `_mock_agent_output`: Function name. The underscore indicates that it is intended for internal use.    
- `msg = MagicMock()`: Creates a mock object using `MagicMock` from the `unittest.mock` library.    
- `msg.content`: Assigns a `content` attribute to the mock object.    
- `json.dumps()`: Converts a Python dictionary into a JSON-formatted string.    
- `{"answer": "42", "reasoning": "This is the answer"}`: The simulated agent response.    
- `return`: Returns a dictionary containing a `messages` list.    
- `[msg]`: The list contains the mock message object.    

**Purpose:** Simulate the response structure returned by an agent, without actually invoking an LLM or agent.
#### `@patch("agent.agent")`
```
@patch("agent.agent")
def test_run_with_retry_success(mock_agent):
```
- `@patch`: A decorator from `unittest.mock`.    
- `"agent.agent"`: Identifies the object to be replaced with a mock during the test.    
- `test_run_with_retry_success`: Name of the test function.    
- `mock_agent`: Parameter that receives the mocked object created by `@patch`.
**Purpose:** Replace the actual agent object with a mock. This prevents the test from making a real agent call.
#### **Configure the mock response**
```
mock_agent.invoke.return_value = _mock_agent_output()
```
- `mock_agent`: The mocked agent object.   
- `.invoke`: The method that the application normally uses to invoke the agent.    
- `.return_value`: Defines what the mocked method returns when called.    
- `_mock_agent_output()`: Generates the simulated response.    

**Purpose:** Configure the mock so that every call to `mock_agent.invoke()` returns the predefined response.
#### **Execute the function being tested**
```
output = run_with_retry("what is 2 + 2?")
```

- `output`: Variable that stores the function's result.    
- `run_with_retry()`: The actual application function being tested.    
- `"what is 2 + 2?"`: Argument passed to the function.    
**Purpose:** Execute the function using a sample user query.  The test does not directly call the LLM. The mocked agent supplies the response.
#### **Validate the result**
```
assert output.answer == "42"
```
- `assert`: Checks whether a condition is true.    
- `output.answer`: Accesses the `answer` attribute of the returned object.    
- `"42"`: Expected answer.    
**Purpose:** Verify that `run_with_retry()` returns the expected answer. If the condition is false, the test fails with an assertion error.
#### **Execution flow**
```
1. Create a mock agent response.
2. Replace the actual agent with a mock.
3. Configure the mock agent's invoke() method.
4. Call run_with_retry() with a user question.
5. The mock agent returns the predefined response.
6. Check whether the returned answer is "42".
7. Pass or fail the test.
```
**Important distinction:** This is a unit test of the `run_with_retry()` function. It tests how the function handles a successful mock response. It does not test actual LLM reasoning, tool selection, database access or the correctness of the agent's reasoning.
### Testing exception scenario
**Purpose**
This test checks how `run_with_retry()` handles a temporary connection failure.
#### **1. Replace the actual agent**
```
@patch("agent.agent")def test_run_with_retry_transient(mock_agent):
```
- `@patch`: Replaces an object with a mock during the test.    
- `"agent.agent"`: Identifies the agent object to replace.    
- `mock_agent`: Parameter that receives the mock object.    
- `test_run_with_retry_transient`: Name of the test function.   
#### **2. Simulate a connection failure**
```
mock_agent.invoke.side_effect = ConnectionError("timeout")
```
- `mock_agent.invoke`: The mocked agent's invocation method. 
- `side_effect`: Defines an exception that occurs when the method is called.    
- `ConnectionError`: Python exception for a connection failure.    
- `"timeout"`: Error message.    
**Purpose:** Simulate a timeout whenever the agent is invoked.
#### **3. Execute the function**
```
output = run_with_retry("what is 2 + 2?")
```
- `output`: Stores the function's result.    
- `run_with_retry()`: Function being tested.    
- `"what is 2 + 2?"`: Input argument.    
**Purpose:** Test how the function handles repeated connection failures.
#### **4. Check the returned result**
```
assert output == "System Down"
```
- `assert`: Checks whether a condition is true. 
- `output`: Actual function result.    
- `"System Down"`: Expected result.    
**Purpose** returns the expected fallback message after the failures.
#### **5. Check the number of attempts**
```
assert mock_agent.invoke.call_count == 3
```
- `call_count`: Records how many times the mocked method was called.  
- `== 3`: Checks whether the method was called exactly three times. 
**Purpose:** Verify that the retry mechanism makes three invocation attempts.
#### **Execution flow**
1. Replace the actual agent with a mock.    
2. Configure the mock to raise a `ConnectionError`.    
3. Call `run_with_retry()`.    
4. The function attempts to invoke the agent.    
5. The connection failure triggers the retry mechanism.    
6. Verify that the function makes three attempts.    
7. Verify that the function returns `"System Down"`.   
**Important:** This test checks retry behaviour when a connection failure occurs. It does not test successful agent execution. **To test a permanent error, this retry test must return retry attempt as zero or iteration as 1**
## Agent Memory Systems
- Five kinds of agent memory
	- Short-term
		- Agent remembers details from the ongoing conversion
		- If the following questions are asked to ChatGPT, it remembers the context from one question to another.  Q1: Who founded Tesla? Q2: Where was he born?
		- The agent remember who "**he**" refers to in the second question.
		- LLM does not remember this. The code or the agent will ensure all these details are sent to the LLM along with subsequent questions
	- Long term
		- Memory persists across sessions
		- E.g. The user prefers output in ASD-STE100 format
	- Episodic
		- Memory from specific events
		- e,g An user had an issue with HR on No 15.
	- Semantic
		- Facts about the user
		- e.g. The user is part of a data governance team
	- Procedural
		- Procedural memory is often a type of long-term memory
		- Long-term memory stores information that the agent may need across multiple interactions or sessions.
		- Procedural memory stores knowledge about how to perform an activity or achieve a particular outcome
		- User preference for specific tasks. 
		- e.g user wants citations as foot notes
- All of these different **facts** are stored in some db or vector db
- The agent must have a tool that can identify from each request whether it must look at the memory systems to retrieve any information
## Questions to lookup
- When outputs are off ReAct loop will start again from reasoning or it will check which stage have issues and act accordingly?
- When we bind tools does the reasoning step also evaluate if there are errors in the tool function? It may be caught in the observe step or a 
- where are we making sure the tool calling sequence? Also tool2 should use tool1 output? Declaring this in docstring may work for simple systems. If a tool is used by multiple agents or multiple data paths, then it becomes a problem.
- If we have multi-step agent, and if there is retry logic, then does the prompt size get bigger after every step?
- 