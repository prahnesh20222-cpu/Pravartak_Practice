---
document_id: RAG_optimization_caching_KBlifecycle
title: RAG Optimization, Caching and KB lifecycle
document_version: 1
source_type:
source_file:
source:
session_type:
course:
session_dates:
  - 2026-10-03
  - 2026-10-04
  - 2026-10-10
  - 2026-10-11
language: en
technical_depth: medium
topics:
  - LLMLingua
  - prompt compression
  - Reduce k
  - semantic cache
  - embedding cache
  - RAGAS
  - TTL
rag_ready: false
source_url:
retrieved_at:
speaker_names_preserved:
transcript_cleaned:
---

## Document Retrieval Pipeline
![[Pasted image 20261011123614.png]]
# RAG Optimization, Caching and KB lifecycle
- Topic 1-Context + prompt compression (20 min)
- Topic 2-Three caching layers (20 min)
- BLOCK1-Wire semantic + prompt cache (25 min)
- Topic 3- KB lifecycle + tombstones (20 min)
-  BLOCK 2- Document update flow (25 min)
-  Topic 4-Re-indexing /versioning / drift / cold start (20min)
-  Topic 5-Cost + KPI (10 min)

- **NOTE**: Metadata search happens first before similarity search.  This reduces computational cost
## Document Retrieval pipeline

## Context + prompt compression
- Contributor of prompt cost
	- System prompt
	- Retrieved chunks: Most significant contributor 
	- Fewshot examples
	- User question
## Pruning techniques
- Reduce k
	- Each chunk sent to LLM adds token consumption. So this can be reduced. This is only worth if our retrieval is performing very well
- Prompt compression
	- Let's say there are 5 chunks retrieved by the vector db. Prompt compression will reduce the size of these chunks by using an external model. The chunk will be summarized aby another model and then the summarized chunks are sent to LLM
	- SLMs are a good use case for this. Models used for this purpose must be cheaper and faster than the main LLM used for answer generation. One word of caution is that we must evaluate if these summarization models retain the full info without losing anything.
	- LLM lingua is an opensource model provided by Microsoft. It is a good one to try and learn this approach. This is not an SLM. This is an encoder model
	- The golden dataset will be used to evaluate this process. Check the groundedness after every iteration of compression to decide what is an appropriate compression.
	- 
### LLMLingua demo
- From 70 mins from the start of the session, there is a demo of LLMLingua
- what is the device parameter in the PromptCompressor method? In the demo it is set to CPU. Is this required when running in my local?
## Three types of caching layers
- **Semantic cache**
	- Caching avoids repeated computational latency and roundtrips
	- We will store the query embedding and the LLM response in the vector db's cache as a separate collection. The records in this cache collection will have a TTL
	- The new query and the cached query must have semantic similarity and we can configure a threshold.
	- The TTL parameter is critical for two reasons. If we don't the cache periodically, we will eventually end up persisting too many queries and their response. Additionally, the cache will have no visibility to changes in the corpus. So, without purge, cache can return incorrect response.
	- One potential pitfall of caching is that even with high cosine similarity between new query and cached query,  we can still return incorrect results. This has to be monitored
- **Prompt Cache**
	- Prompt cache is provided by LLM provider
	- Two criteria these providers enforce by the providers are
		- Token size of prompt >1024 static tokens 
		- The calculation of the token count is done from the left end. This means the system prompt which stays the same is cached.
		- So the cost of token consumptions is affected only by the user query and the retrieved chunks.
		- This changes when system prompt changes.
		- **Never keep dynamic content on the top of the prompt.**. This means the prompt must be **system prompt**--> **chunks** --> **user query**
- **Embedding cache**
	- Maps (text, model) + embedding vector
	- Local SQLite, keyed by sha256(text + model_name)
	- Embedding cache is usually a cache of the **query embeddings**, **not the document embeddings**
	- Saves the embedding API call on identical text
	
	```
	User query
   ↓
Check embedding cache
   │
   ├── HIT → retrieve cached query embedding
   │
   └── MISS → generate embedding → store in cache
                    ↓
             Query embedding
                    ↓
              Vector database
                    ↓
             Find similar chunks
                    ↓
             Return corpus chunks  
So if the same question comes in again:
	"What is CDE?"
       ↓
	Embedding cache
       ↓
	[0.12, 0.83, ...]
       ↓
	Vector DB search
       ↓
	Relevant chunks
	```
- The corpus chunk embeddings are not cached in this. So the only benefit is cost savings from embedding the query. There may be a marginal improvement in latency. Otherwise this method does not offer dramatic improvements
- **Embedding cache optimizes the embedding step. Semantic cache can optimize the entire RAG response path.**
- Helps: ingestion (re-embedding same chunks during a re-ingest)
- Helps: golden-set runs against the same fixed questions
- Doesn't help: net-new user queries (each has unique text)
- Negligible win in user-facing query path; bigger win in ingest path
- ![[Pasted image 20261004104250.png|678]]

## KB Life cycle
- Document is chunked and ingested into vector DB along with its embeddings and metadata
- If a file in the corpus is updated, we must not reingest the document as it will create duplicate records in the vector db.
	- We can first look up the file and then delete the chunks for that and re-ingest
- The other option is to add a flag called **tombstone**. This is similar to cassandra
- When we  modify a document, we are marking a tombstone flag on that record and ingest a new record.
- Chunks with a tombstone flag will be filtered out at the retrieval step.
- According to instructor, since we will filter based on tombstone metadata field, similarity search is not performed on tombstones. So the latency or performance issues will not be significant.

## Live demo
- The following will be implemented in this session demo
	- Prompt Metrics and latency I> Report
	- Control golden data set question
	- Sematic Caching
	- Embedding Caching
	- Prompt Compression
	- Tombstone
- We must monitor these parameters to understand the effect of the above mentioned features
	- Total Questions
	- TopK Value
	- Total Input Tokens
	- System Prompt Tokens
	- Retrieved Chunks Tokens
	- Question Tokens
	- Total Output Tokens
	- Cost
	- Average Latency
-  It probably is helpful to include these metrices by default
- ![[Pasted image 20261011114749.png]]
### Parameters to configure for semantic caching
##### Semantic Caching #
ENABLE_SEMATIC_CACHE=true
SEMANTIC_CACHE_TTL_HOURS=24
SEMANTIC_CACHE_THRESHOLD= 0.95 # this must be usually high
SEMANTIC_CACHE_JSON_PATH=path # this needed only for json vector store . for vector db cache, this is not needed. We can use a collection name

- We will set default values in the class definition for these parameters. When we instantiate the class, we can use values from the .env file to overwrite them.
- **semantic_cache.py** demo
	- The semanticCache class needs two basic methods
		- **get()** and **set()**
- how do we setup TTL for cached records?
	- our set functionality must also insert current time and TTL validity can be evaluated at run time
	- is it safe to assume that metadata filter on a vector database is faster than verifying every returned cached response to see if it is past TTL? it depends on the size of the cache?
		- |Factor|Metadata filter during search|Check TTL after retrieval|
|---|---|---|
|Number of records checked by Python|Minimal|Depends on results returned|
|Retrieval efficiency|Often better, especially when many records are expired|May retrieve results that must be discarded|
|Database performance|Depends on filter implementation and indexing|May be simpler for the database search itself|
|Expired records|Can be excluded from eligible results|Must be rejected by application code|
	- Three factors matter:
		- Cache size: A large cache can make unnecessary retrieval and post-processing more expensive. 
		- Expiry distribution: If most records are expired, post-retrieval checking may discard many otherwise relevant matches.
	    - Database implementation: Metadata indexing, filter execution, and the interaction between filtering and vector search can make a substantial difference. A filter is not automatically faster just because it runs inside the database.

## embedding cache
- The code caches the hash and the embedding of the query. If a new query is identical to a cached query, then it will use the cached embedding instead of embedding again
- This method only saves cost and latency at the embedding step
- Parameters to set up
	- ENABLE_EMBEDDING_CACHE=true
	- EMBEDDING_CACHE_TTL_HOURS=24.0
	- EMBEDDING_CACHE_JSON_PATH=data/vector_store_ecache. 
- We don't need threshold as we are using hash match and not semantic similarity
-  The demo is being built in the file embedding_cache.py
- **Note** the semantic cache is hit irrespective of whether the query embedding is newly generated or retrieved from embedding cache

## RAGAS
- It is an evaluation method to evaluate AI solution
	- It is an opensource library that is useful for LLM-based AI solution evaluation
	- It has metrices to evaluate RAG
	- RAGAS also uses LLM as judge under the hood
	- Retrieval Augmented Generation metrices handled by RAGAS
		- Context Precision
		- Context Recall
		- Context Entities Recall
		- Noise Sensitivity
		- Response Relevancy
		- Faithfulness
		- Multimodal Faithfulness
		- Multimodal Relevance
		- **Nvidia Metrics**
			- Answer Accuracy
			- Context Relevance
			- Response Groundedness
## Questions to lookup
- Are vector DB equipped to handle tombstones effectively at scale? What are the limits?
- How do we run the RAG evaluation piepeline? Refer to recording at time 1:11:00 .  There is a run_eval.sh in Vishnu's repository
- How does prompt token affect latency? Is the only benefit token count or cost?
- If we want to implemente RBAC on docs and chunks in a RAG what is the best practice? multiple-corpus? how do we enforce this at chunk level? What happens if response is based on multiple chunks ? They must all be classified the same way and restricted the same way. How will that be implemented?
- When we eval the RAG, we have a golden set that we use to check how well it performs. Now , for semantic cache, is there a similar evaluation procedure? do we create a golden set for that? doesn't that have infinite possibilities?