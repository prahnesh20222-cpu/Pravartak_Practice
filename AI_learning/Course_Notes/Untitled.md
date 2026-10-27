---
document_id: chunking_strategies_masterclass
title: "Chunking Strategies for Smarter Search: From Documents to Embeddings"
document_version: 1
source_type: recording
source_file:
source:
session_type:
course:
session_dates:
  - 2026-10-15
language: en
technical_depth: medium
topics:
  - chunking, embedding, self attention, fixed-size, sentence-based, semantic-based, Metadata
rag_ready: false
source_url:
retrieved_at: 2026-10-18
speaker_names_preserved:
transcript_cleaned:
---

- Embedding models can be trained on domain specific corpus. Based on brief ChatGPT discussions, it might be possible to experiment and learn the details to some extent on a CPU. However, this should not be a primary skill. Knowing the evaluation and understanding of RAG output and figuring out if finetuning or training is required is more valuable
- Imagine asking a question about a 300-page policy manual. A good librarian does not hand you the whole manual; they open it at the relevant page and paragraph. Search systems face the same challenge. When a large document is treated as a single unit, three problems can arise:
	- Input limits: embedding models have maximum input lengths; text beyond them may be truncated or rejected, depending on the model and preprocessing.
	- Diluted meaning: one embedding for a long, multi-topic document can blur the distinctions between topics, making the right passage hard to find.
	- Higher processing cost: sending a whole large document to an LLM increases token usage, latency and irrelevant context.
	- **The Idea**: What if we searched small, meaningful pieces of the document instead of the whole thing?
		- Searching the whole document treats it as one retrieval unit, so the relevant paragraph must still be located. Searching small pieces compares the question with individual passages and retrieves more specific evidence.
- What is the definition of context window oi context length of an LLM?
	- The context window (or “context length”) of a large language model (LLM) is the amount of text, in tokens, that the model can consider or “remember” at any one time. 
		- The context length of a language model is measured not in words, but in _tokens._
		- This includes both input and output summed up.
- Not only is a RAG suitable for corpus that keeps changing, it also helps in bringing the token cost down because **the search retrieves only relevant passages and does not send the entire document to be processed by an LLM for a response**
	- **Note**: The model must represent the meaning of the whole section in one vector, even though only a small part answers the question. The vector may still work well, but unrelated content can weaken the distinction between this section and other sections. If you split the document into smaller passages, the passage about CDE approval can have its own vector. This can make retrieval more precise. The main issue is not simply that the model has too many tokens to process. It is that one vector must represent more information than the query needs.
- Assumes about 500 words per page and 1 token ≈ ¾ word: 300 × 500 = 150,000 words ≈ 200,000 tokens to understand the table below.
- | Step | Whole document | Small pieces |
|---|---|---|
| What is indexed | One document-level vector | ~500 vectors of ~400 tokens |
| Retrieval | May miss specific details | Finds the most relevant pieces, if well matched |
| Sent to the LLM | Up to ~200,000 tokens, if supported | Top-3 pieces ≈ 1,200 tokens |
| Source | Supporting passage still to be located | Page and section can be identified |
## Introduction to Chunking
- Searching small pieces instead of whole documents is the idea behind chunking: dividing a large document into smaller text segments, called chunks, that are easier to process, index and retrieve. 
- Each chunk can be processed independently. However, context may be lost when a chunk is separated from its surrounding text.
### Formal Definition
- Represent a document as an ordered sequence of n tokens:
	``` D = (w1,W2, ... ,Wn)```
- Non-overlapping, lossless chunking divides D into k consecutive, non-empty chunks C1, C2, ... , Ck such that:
	``` D = C1 || C2 || ... || Ck   where || denotes concatenation: each token appears exactly once, in its original order.```
- Concatenating the chunks in order reconstructs the document. Overlapping chunks, covered later, repeat some tokens and are not lossless in this sense. 
- Common chunking approaches include
	- Size-based: split by a character or token limit.
	- Structure-based: split at sentence, paragraph, section or heading boundaries.
	- Meaning-based: split where semantic similarity indicates a topic change.
- **Purpose 1 of chunking is easier processing**
	- One 10,000-token input becomes 100 chunks of 100 tokens that can be processed in parallel or in batches. The total number of tokens processed stays about the same. 
	- **Chunking is not the same as batching**: chunking divides the document into pieces; batching groups several pieces into one processing operation.
	- | Aspect | Without chunking | With chunking |
|---|---|---|
| Input size | 10,000 tokens in one input | 100 tokens per chunk |
| Processing | One large operation, if supported | 100 chunk-level operations |
| Input limits | May exceed the model's limit | Fits if model and prompt limits allow |
| Execution | One operation | Can run in parallel or in batches |
| Overhead | Fewer requests | More requests if each chunk is a separate call |
-  **Purpose 2 of chunking is better analysis and retrieval**
	- Chunk-based retrieval searches smaller passages instead of treating each document as one unit. This can improve retrieval granularity and help find relevant information in large collections.
	- Vector Space Representation Each chunk is mapped to a vector, and so is each query:
	- ```
	  Ti= f(Ci)
	  q= f(Q)
		  where Ti is the i-th chunk, q the query and f the embedding function. Some retrieval models use separate but compatible query and passage encoders.
	  ```
	- Vectors are compared with cosine similarity, dot product or Euclidean distance, as appropriate for the model and index. Typical choices for f are sentence-embedding models and embedding APIs.
	- Chunks are embedded when indexed and re-embedded when they change. Each query is embedded, and the index returns candidate chunks ranked by similarity. The retrieved passages are candidates that may contain the answer; their quality depends on the embedding model, chunking and retrieval settings.
- **Purpose 1 of chunking is easier processing**: Information Extraction and Summarization
	- Chunking divides a document into focused sections, so models process information within a more specific context. This can support more accurate extraction and summarization when chunk boundaries preserve the relevant meaning.
		- Local context: processing related sentences together helps interpret facts and entities.
		- Reduced cross-topic interference: separate sections are less likely to be confused with each other.
		- Context-aware extraction: facts and relationships stay linked to their source passage.
		- **Limits**: A relationship can span several chunks and be missed, and the final combination step can omit or repeat details, so results should be checked for consistency **Focused chunks help keep extracted facts linked to their source, but results still need validation.**
## Computational cost benefits of chunking
- Standard full self-attention computes a score for every pair of token positions, so attention-score entries grow quadratically with input length:
- ```
  Full document: n^2 attention-score entries
  With k independent, non-overlapping chunks of about m = n / k tokens each:
  Total ~ km^2 = (n/m)m^2 = nm  
  ```
- Example: n = 10,000 and m = 100 give 100 million (i.e. **n^2**) entries versus  1 million: 100× fewer attention-score entries. This is not a 100x cut in total runtime, since other layers also cost compute.
- Full self-attention computes interactions between all token positions, including the first and last tokens, even when their relationship contributes little to the answer. 
- The key inefficiency is that the attention computation is not inherently selective about which token pairs are useful to the final response. The model calculates their interactions before their importance is reflected in the resulting attention weights.
- Chunking reduces this work by restricting each token's attention to a smaller group of tokens. The trade-off is that relationships between tokens in different chunks are no longer captured directly within the same attention operation. 
- **For full self-attention, chunking cuts attention-score entries friom n^2 to n*m***
- **Trade-off**
	- Tokens in different chunks cannot attend to each other, so cross-section relationships may be lost. Efficient attention implementations and long-context models are alternatives.
- | Challenge | How chunking helps |
|---|---|
| High attention cost | Shorter sequence per attention operation |
| Input length limits | Each chunk fits, if prompts also fit |
| Large-document retrieval | Enables passage-level indexing |
| Long-document summarization | Section summaries are combined and reviewed |
## Types of Chunking
- Chunking methods differ in how they select boundaries. Among many types, they can be predominantly one of the following methods. The preprocessing cost increases as we go down the list
	- Fixed-size (cut by fixed length)
	- Sentence-based (chunk at sentence change)
	- Semantic based (chunk at topic change)
	- Structure-based chunking (based on paragraphs and sections)
- Fixed-size chunking
	- Sets a fixed character or token limit for each chunk.
	- Has low processing cost.
	- Can split sentences.
	- Uses fixed or near-fixed chunk sizes.
	- Suits simple, high-throughput pipelines.
	- **Deasy labs** uses page-wise chunking for their unstructured data classification
- Sentence-based chunking
	- Sets chunk boundaries at sentence ends. This can be one sentence of a few consecutive sentences in one chunk
	- Has low to moderate processing cost.
	- Keeps sentences whole.
	- Uses variable chunk sizes.
	- Suits sentence-level processing and general text.
	- Tokenizers such as NLTK and spaCy are used for this process
	- Related information may span several chunks while sentences are never broken.
- Semantic chunking
	- Sets chunk boundaries at changes in meaning, not fixed length.   
	- The system divides text into sentences or smaller units.
    - The system measures similarity between neighbouring units.
    - A new chunk starts when similarity falls below a selected threshold.
    - The threshold depends on the model and the data. It may need tuning.
    - Semantic chunking can group related content better than fixed-size chunking.
    - Uses variable chunk sizes.
	- Suits documents where topic boundaries matter.
	- Semantic chunking can require extra embedding and similarity calculations to find boundaries.
	- The methods **groups related content better than other methods at the cost of extra processing. It does not guarantee one topic per chunk.**
### Additional chunking methods to retain context in chunks
#### Sliding window
- Sliding window chunking creates overlapping chunks.
- Each chunk shares some tokens with the next chunk.    
- The overlap retains context across chunk boundaries.    
- The stride is the chunk size minus the overlap.    
- Example: A chunk size of 100 tokens and an overlap of 20 tokens give a stride of 80 tokens.    
- For a 10,000-token document, this example produces 125 chunks instead of 100.    
- Overlap increases the number of chunks by 25%.    
- Use sliding window chunking when important facts may span neighbouring passages.    
- Overlap requires extra storage and repeats some text.    
- **Overlap does not guarantee that a long sentence stays whole.** 
#### Paragraph-level chunking
- Uses paragraph boundaries to create chunks.    
- Identifies boundaries by blank lines or HTML/Markdown structure.    
- Can split long paragraphs into smaller chunks.    
- Can merge very short paragraphs with nearby paragraphs.    
- Suits structured documents, such as reports, articles, and manuals.    
- A paragraph does not always contain one topic.  
### Hierarchical chunking
- Organizes a document into levels:
    - Sections   
    - Paragraphs        
    - Sentences       
- Preserves parent-child relationships between chunks.    
- Searches small chunks to find precise matches.    
- Retrieves the parent paragraph or section to provide more context.    
- **Stores the parent reference as metadata** or an equivalent reference.
- **Key point**: Structure-aware chunking follows the document's structure and preserves links between parent and child chunks.
## Choosing a Chunking Approach
- There is no universal chunk size or strategy. Choose an approach based on document structure and measured performance.
- Use paragraph-level or hierarchical chunking when the document has clear headings and paragraphs.   
- Use semantic chunking when topic changes are important.    
- Use sentence-based chunking when sentences must stay whole.    
- Use fixed-size chunking when the other conditions do not apply.    
- Add overlap when context across chunk boundaries matters.  
### Practical guidelines
- Useful starting point (**not a rule**) is if the LLM model has less than 30 billion parameters, use chunk size of 1500 words. 
- Chunk size: Small chunks give more specific matches but provide less context. Large chunks retain more context but may include unrelated information.    
- Overlap: Start with 10–20% of the chunk size. Adjust it based on retrieval results.    
- Model limits: Keep chunks within the embedding model's input limit. Include special tokens and required prefixes in the count.    
- Metadata: Store the source document, section title, chunk position, and parent reference where applicable.    
- Evaluation: Compare chunking approaches using **Recall@K** on representative queries with known relevant passages. Use **MRR** or **nDCG** when ranking matters. Check answer correctness for question answering.
## Embedding the chunks
- The chunker splits a document into smaller text units called chunks.
- Every chunk becomes a vector stored with its text and metadata, ready to be searched.
- The tokenizer converts each chunk into tokens for the embedding model. The tokenizer is part of the embedding model functionality. We don't implement this separately.   
- The embedding model converts each chunk into a fixed-size vector.    
- The vector represents the chunk in numerical form.    
- The system can embed independent chunks in batches to improve processing speed.    
- The retrieval system stores or references each vector, its text, and its metadata.    
- **Metadata** supports filtering, traceability, and citations.    
- Metadata can include the source document, section, and chunk position.    
- At query time, the system uses a compatible query encoder and preprocessing method.    
- In a single-encoder setup, the same model embeds both chunks and queries.
### Chunks, tokens and limits
### Token Limits for Embedding Models
- Embedding models process text as tokens produced by their own tokenizer.    
- Tokenizers often split words into smaller units called subwords.    
- As a rough estimate, 100 English words equal about 130 tokens. The ratio varies by text and model.    
- Each model has a supported input length.    
- If an input exceeds this limit, the system may truncate it or reject it.    
- Truncated text does not contribute to the embedding. Important facts near the end may be lost.
#### Rules for Chunking
- Measure chunk size in tokens with the embedding model's tokenizer.    
- Count all input tokens, including special tokens, prefixes, and instructions.    
- Check token counts again when the model changes.    
- Check how the system handles inputs that exceed the limit.    
- If the system truncates a 700-token chunk at 512 tokens, tokens 513–700 are removed before embedding.
### Chunk size vs embedding quality
- The embedding model converts each chunk into one fixed-size vector.    
- Chunk size affects how much information the vector must represent.    
- Chunks that are too large can contain several topics. This can reduce retrieval quality for a question about one topic.    
- Chunks that are too small can lack context. Pronouns, references and supporting details can become unclear.    
- The best chunk size depends on the model, document type and query type.    
- Test several chunk sizes to find the best result.
#### Example
- A 2,000-token chunk may cover imaging, privacy and bias.
- A 300-token chunk may cover only privacy.   
- For a privacy question, the smaller chunk may give a better retrieval result. **This is possible, not guaranteed.**   
#### How to Measure Retrieval Quality
- Keep the model, queries, overlap and index settings fixed.    
- Compare chunk sizes such as 128, 256, 384 and 512 tokens.    
- Measure Recall@K, MRR or nDCG.    
- Use the results to select the chunk size that gives the best retrieval quality.
### Matching Chunks to the Embedding Model
- Select a chunk size within the model's token limit.    
- Measure retrieval quality to select the best chunk size.    
- Estimate storage from the number of chunks and vector dimensions.    
- Balance retrieval quality, storage, and processing cost.
- Each embedding model has a maximum input length, measured in tokens.    
	- Choose a chunk size within this limit.    
	- Leave space for special tokens, prefixes and instructions.    
	- Verify the limits for the exact model version.
    - A longer input limit does not guarantee better retrieval quality.
    - Test different chunk sizes with real queries.
#### Model examples
- all-MiniLM-L6-v2: Maximum 256 tokens; 384 dimensions. Start with 128–200 tokens.    
- BGE-base-en-v1.5: Maximum 512 tokens; 768 dimensions. Start with 256–400 tokens.    
- E5-base-v2: Maximum 512 tokens; 768 dimensions. Start with 256–400 tokens, including the required prefixes.    
- BGE-M3: Maximum 8,192 tokens; 1,024 dimensions. Start with 512–2,048 tokens.    
- Qwen3-Embedding 0.6B, 4B and 8B: Maximum 32K tokens. The listed output dimensions are 1,024, 2,560 and 4,096, respectively. Start with 512–4,096 tokens.   
- **These are starting points, not fixed rules. The best chunk size depends on the model, document type and query.**
#### Vector Storage
- Storage grows with the number of chunks and the number of dimensions.
- Each float32 vector value uses 4 bytes.    
- One million vectors require approximately:    
    - 1.5 GB at 384 dimensions.        
    - 3.1 GB at 768 dimensions.        
    - 4.1 GB at 1,024 dimensions.        
    - 16.4 GB at 4,096 dimensions.    
- **These estimates exclude text, metadata, indexes and replicas.**    
- Smaller chunks and more overlap increase the number of vectors.    
- Models with more dimensions require more storage.
#### Reducing Storage
- float16 uses 2 bytes per value.    
- int8 uses about 1 byte per value.    
- **Matryoshka-compatible models** can support shorter embedding vectors.    
- These methods can affect retrieval quality. Test them before use.
## Questions to lookup
- Chunks that are too small can lack context. Pronouns, references and supporting details can become unclear.  How do asymmetric embedding models handle this? Can that be used to chunk and embed chat transcripts?
- 