# Evaluation methodology

The dashboard reports separate, interpretable signals rather than collapsing them into a universal model score.

- **Latency:** wall-clock time around an individual provider request. Network conditions, provider load, region, and generation settings affect it.
- **Token usage:** provider-reported prompt and completion tokens where available. If omitted, a rough character-based estimate is used and should not be treated as an exact tokenizer count.
- **Estimated cost:** token counts multiplied by the input/output prices entered by the user, expressed per million tokens. It is an estimate, not an invoice.
- **Keyword recall:** proportion of configured expected terms found in the response, using case-insensitive substring matching. It does not measure semantic correctness, factuality, or completeness.
- **Request status:** whether the provider request succeeded or returned an error. A successful HTTP response does not establish answer quality.

For fair comparisons, use the same prompt cases, endpoint conditions, generation settings, and pricing assumptions. Run multiple trials to understand variability. Add human-reviewed labels and task-specific rubrics before making quality claims.
