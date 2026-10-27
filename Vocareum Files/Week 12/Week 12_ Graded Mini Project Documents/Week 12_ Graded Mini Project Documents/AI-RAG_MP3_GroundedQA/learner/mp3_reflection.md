# MP3 Reflection

**NOTE:**
1. The corpus is the same as the Week 9 minigraded assignment, so I have used the same collection as in the previous graded assignment. My chunking strategy is slightly different from the provided code.
2. The `retrieve` function threw an error because the search functionality was deprecated. I have used a modified function for this assignment.

## Grounding & abstention

Where did your assistant abstain correctly? Did it ever answer something it shouldn't have (or refuse something it could have answered)? What threshold did you settle on, and why?

The assistant failed the evaluation on q1_red_headed_league_assistant, q4_engineers_thumb_press, and q6_YOUR_TOPIC. When I analysed the retrieved chunks for Q1, I found that only partial information was retrieved. Additional constraints in the system prompt forced the LLM to abstain, even though all the returned chunks were above the threshold. So, one possible issue was not the score but the retrieval depth. I reran the evaluations with k=5, and all the questions passed the evaluation. The scores for the two scenarios are shown below. With k=3, the grounded and cited rate was 0.667. With k=5, it increased to 1.0. The retrieval hit rate remained 1.0 in both cases. This shows that finding at least one relevant chunk does not guarantee that the retrieved context contains enough information to answer the question.

### Retrieval with k=3

```text
id                              type     hit   abstained  grounded  ok
  --------------------------------------------------------------------------
  q1_red_headed_league_assistant  answer   ✓     ✓          ✗         ✗
  q2_speckled_band_weapon         answer   ✓     ✗          ✓         ✓
  q3_scandal_bohemia_adler        answer   ✓     ✗          ✓         ✓
  q4_engineers_thumb_press        answer   ✓     ✗          ✓         ✓
  abstain_moriarty                abstain  ✗     ✓          ✗         ✓
  abstain_out_of_domain           abstain  ✗     ✓          ✗         ✓
  q5_YOUR_TOPIC                   answer   ✓     ✗          ✓         ✓
  q6_YOUR_TOPIC                   answer   ✓     ✓          ✗         ✗
  q7_YOUR_ABSTAIN                 abstain  ✗     ✓          ✗         ✓
  --------------------------------------------------------------------------

  Retrieval hit rate    : 1.0   (6 answerable questions)
  Grounded & cited rate : 0.667   (KPI: grounded response rate)
  Abstention accuracy   : 1.0   (3 should-abstain questions)
  Hallucination rate    : 0.0   (KPI: hallucination rate)
```

### Retrieval with k=5

```text
id                              type     hit   abstained  grounded  ok
  --------------------------------------------------------------------------
  q1_red_headed_league_assistant  answer   ✓     ✗          ✓         ✓
  q2_speckled_band_weapon         answer   ✓     ✗          ✓         ✓
  q3_scandal_bohemia_adler        answer   ✓     ✗          ✓         ✓
  q4_engineers_thumb_press        answer   ✓     ✗          ✓         ✓
  abstain_moriarty                abstain  ✗     ✓          ✗         ✓
  abstain_out_of_domain           abstain  ✗     ✓          ✗         ✓
  q5_YOUR_TOPIC                   answer   ✓     ✗          ✓         ✓
  q6_YOUR_TOPIC                   answer   ✓     ✗          ✓         ✓
  q7_YOUR_ABSTAIN                 abstain  ✗     ✓          ✗         ✓
  --------------------------------------------------------------------------

  Retrieval hit rate    : 1.0   (6 answerable questions)
  Grounded & cited rate : 1.0   (KPI: grounded response rate)
  Abstention accuracy   : 1.0   (3 should-abstain questions)
  Hallucination rate    : 0.0   (KPI: hallucination rate)
```

## Citations

Did the model ever cite a chunk that didn't support the claim, or invent a marker? What did `validate_citations` catch?

The LLM does omit some chunks even when they are presented for generation. The requirements do not state that chunks with scores below the threshold must be skipped. If retrieval returns a mixture of strong and weak matches and the highest score passes the abstention threshold, the system may pass all retrieved chunks to the LLM. This may affect the response quality. I did not observe any examples where the model invented a citation marker.

## Reading your eval table

What do your four numbers say? Which is weakest, and what would you change?

Based on the four numbers, I can conclude that the RAG pipeline performs well on the current test set. The corpus and test set are too simple to test its limits.
**Retrieval hit rate: 1.0.** The retriever finds at least one expected source for every answerable question.
**Grounded and cited rate: 1.0.** All answerable responses satisfy the checks for abstention, citations, and expected-source citations.
**Abstention accuracy: 1.0.** The system correctly abstains on questions that must not be answered.
**Hallucination rate: 0.0.** The system does not answer questions that should trigger abstention. Even when some chunks were above the threshold, I noticed that the LLM abstained instead of hallucinating an incorrect response.
A larger and more complex test set would be useful to test the limits further.

## One surprise
More than one observation surprised me.
1. Even when some retrieved chunks were above the threshold, I noticed that the LLM abstained instead of generating an incorrect or partial response. This illustrates that the retrieval threshold and the LLM's decision to answer are separate controls. This behavior is not fully under our control through prompting alone. It also reflects the LLM's training and response behavior. 
2. Retrieval can miss a specific fact when the chunk containing it ranks poorly because its surrounding context is less relevant to the query. This is an edge case that may not be easy to eliminate without affecting retrieval precision or adding complexity.
3. I had to modify the system prompt to force the citations to be inline with the claims. The provided system prompt is ineffective in this regard.