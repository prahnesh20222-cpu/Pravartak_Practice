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
  - 2026-10-17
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

## RAGAS for evaluation of RAG
- Uses an LLM  judge
- It also requires an embedding model
### Metrices [[https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/#retrieval-augmented-generation]]
- Failthfulness
	- Test the generator performance
	- Prompting techniques
- Context/Answer precicsion
	- Is the retriever working as expected? Are we returning all the relevant 
	- analyzes the noise in the retrieved chunks
- Context recall
	- checks the retriever
	- compares the chunks retrieved and the golden data set chunks
	- use increase k-value, chunk optimization. query rewriting,, query decomposition, multi-query, different embedding, methods like Hyde
- Answer relevance
	- Checks the generator
	- Compares the generator answer and the question
	- Prompting methods can be used to optimize 
### Live implementation demo
- we must import the wrappers LanchainLLMWrapper and LanchainEmbeddingWrapper
- We must wrap our classes with this wrapper and then send the casll object to ragas for it to work
- instead of using ollama, the demo uses langchain_ollama as it si more compatible with ragas
- ![[Pasted image 20261017110537.png]]
- For openai and hugginface models, we must use a similar lanchain library instead of openai and hugging face so that they are compatible with rags framework
- we must import the metrices supported by ragas
	- from ragas.metrics import (answer_relanvancy, context precision, context_recall, faithfulness)
	- Why are these within paranthesis?
- from datasets import Dataset --> converts datasets into a ragas compatible format
- from ragas import evaluate  # This is the evaluator module
	- evaluate functionality is capable of processing multiple inputs in one-shot
- the evaluate_batch function in the demo takes input which is a list of dict. however the dict can have values that are strings or lists. So the definition would be ```List[Dict[str, Any]]```
- 

## Questions to lookup
- Should we log the model, version and temperature so that we can compare across runs ? can we use a Use a factory or registry instead of if/elif? What is factory and registry?
-if we put an underscore prefix to a variable name, then we can suppress the warning in case the variable is not used