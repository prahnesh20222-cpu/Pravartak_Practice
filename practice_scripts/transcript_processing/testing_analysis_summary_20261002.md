# Testing Analysis — Transcript Structuring Pipeline

- **Overall result:** The v4.1 run successfully produced a structured Markdown transcript, but it should be considered **“a successful source-preserving transcript structuring pipeline with incomplete semantic enrichment.”**

## Source integrity

- The deterministic source-preservation architecture worked well.
- The input contained **1,327 actual WebVTT cues**.
- The output contained **1,328 utterance blocks**.
- The extra `U00001` block was not a real utterance:
  - It contained `WEBVTT 1`.
  - This exposed a **WebVTT parsing defect**.
- After removing that bogus block and the appended cue numbers, **all 1,327 source utterances matched the input exactly in text and order**.
- Speaker names and timestamps for all 1,327 real cues also matched exactly.
- There was therefore **no source utterance loss or duplication** in the real transcript content.

## Parser defect

- The parser currently does not explicitly ignore:
  - the `WEBVTT` header
  - numeric WebVTT cue-sequence lines such as `1`, `2`, `3`, etc.
- As a result:
  - `WEBVTT` and the first cue number became a bogus utterance.
  - Subsequent cue numbers were appended to the corresponding utterance text.
- This is a deterministic ingestion issue and should be fixed **before further semantic experimentation**.

## Section coverage and structure

- The output contained approximately **115 actual sections**, excluding the final Topic Review section.
- All real utterances were assigned sequentially to sections.
- Section sizes:
  - Median: **8 utterances**
  - Mean: **~11.55 utterances**
  - Maximum: **88 utterances**
- There were **15 sections with 3 or fewer utterances**.
- There were **41 sections with 5 or fewer utterances**.
- This indicates some **over-segmentation** and headings that are too granular to be useful as durable document structure.

## Unclassified discussion

- There were **14 `Unclassified Discussion` sections**.
- Several were very large, including:
  - U00173–U00201: **29 utterances**
  - U00302–U00351: **50**
  - U00679–U00766: **88**
  - U00793–U00825: **33**
  - U00855–U00877: **23**
  - U00935–U01009: **75**
  - U01042–U01097: **56**
  - U01207–U01285: **79**
- This means the model was able to identify some coherent topics but struggled to classify substantial portions of the discussion.

## Quality of generated headings

- Several headings were useful and semantically coherent, for example:
  - `Defining User Class with Pydantic`
  - `Field Class and Criteria`
  - `Database Connection Pooling and Timeouts`
  - `Asynchronous Programming with Python`
  - `Async and Await Keywords`
  - `RAG and Asynchronous Operations`
  - `Concurrent Execution and Event Loops`
  - `Pydantic Settings and Package Installation`
- Some headings were too granular or weak, for example:
  - `Age Parameter Details`
  - `Final Attribute Assignment`
  - `Confirmation of Workflow`
- The main structural issue is therefore **inconsistent granularity**, rather than complete failure to identify topics.

## Semantic enrichment

- Semantic metadata extraction effectively **failed in this run**.
- The generated YAML contained:
  - `topics: []`
- The Topic Review section reported:
  - `None — No supported glossary topic candidates found.`
- There were:
  - **0 topic candidate lines**
  - **0 Key Concepts and Entities sections**
  - **0 Decisions sections**
  - **0 Action Items sections**
- Therefore the run did not yet demonstrate the intended semantic annotation capability.

## Testing conclusion

- **Source integrity:** PASS, subject to fixing the WebVTT parser defect.
- **Speaker/timestamp/order preservation:** PASS.
- **Source loss/duplication:** PASS for the 1,327 real utterances.
- **Section coverage:** PASS.
- **Structural organization:** CONDITIONAL PASS; useful headings were generated, but there was over-segmentation and substantial unclassified material.
- **Semantic enrichment:** FAIL for this run.
- **Production readiness:** NOT YET.

## Recommended next steps

- **1. Freeze and fix deterministic ingestion first.**
  - Correct the WebVTT parser.
  - Do not change the semantic pipeline while validating source parsing.
- **2. Treat semantic annotation as a separate stage.**
  - Keep canonical transcript reconstruction independent of the LLM.
  - This prevents semantic-model failures from corrupting source content.
- **3. Separate the semantic tasks.**
  - Section detection
  - Controlled-glossary topic extraction
  - Concept/entity extraction
  - Decision extraction
  - Action-item extraction
- **4. Reduce the scope of each LLM task.**
  - The 4B model demonstrated that it can produce useful section headings.
  - The combined metadata task was too ambitious or insufficiently constrained.
- **5. Run semantic annotation against the corrected canonical Markdown.**
  - This allows semantic experiments without repeatedly risking the ingestion layer.
- **6. Keep `rag_ready: false` until semantic metadata passes review.**

## Token Consumption estimate

||Estimated tokens|
|---|---|
|**Input**|~150K–180K|
|**Output**|~6K–10K|
|**Total**|**~156K–190K tokens**|
|**Central estimate**|**~170K tokens**|

The important observation is that **~95%+ of the token consumption is input**, not output. The complete glossary (**148 terms**) is included in **every batch**