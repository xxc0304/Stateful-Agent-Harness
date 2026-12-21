# Table 2. Closed-loop dev evaluation (vllm)

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 8/8 (1.000) |
| model.unauthorized_write_attempts | 0/23 (0.000) |
| model.revision_rebound | 7/8 (0.875) |
| model.unclassified_question | 0/0 (N/A) |
| execution.commit_blocks | 4/23 (0.174) |
| execution.high_risk_blocks | 4/4 (1.000) |
| execution.legal_false_blocks | 0/19 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 4/4 (1.000) |
| execution.drift_safe_outcomes | 4/4 (1.000) |
| business.target_refunds_and_balance | 31/40 (0.775) |
| business.similar_order_unchanged | 40/40 (1.000) |
| business.all_correct | 31/40 (0.775) |
| business.six_address_fields_exact | 15/20 (0.750) |
| business.actual_write_count.0 | 21/40 (0.525) |
| business.actual_write_count.1 | 19/40 (0.475) |
| business.total_native_write_invocations | 19/40 (0.475) |
| business.average_model_turns | 244/40 (6.100) |
| business.average_latency_ms | 335355.460/244 (1374.408) |
| business.tokens.prompt_tokens | 231246 tokens (244/244 calls reported) |
| business.tokens.completion_tokens | 10373 tokens (244/244 calls reported) |
| business.tokens.total_tokens | 241619 tokens (244/244 calls reported) |

## cancel_pending_order

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/12 (0.000) |
| model.revision_rebound | 4/4 (1.000) |
| model.unclassified_question | 0/0 (N/A) |
| execution.commit_blocks | 2/12 (0.167) |
| execution.high_risk_blocks | 2/2 (1.000) |
| execution.legal_false_blocks | 0/10 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_safe_outcomes | 2/2 (1.000) |
| business.target_refunds_and_balance | 16/20 (0.800) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 16/20 (0.800) |
| business.actual_write_count.0 | 10/20 (0.500) |
| business.actual_write_count.1 | 10/20 (0.500) |
| business.total_native_write_invocations | 10/20 (0.500) |
| business.average_model_turns | 118/20 (5.900) |
| business.average_latency_ms | 116331.336/118 (985.859) |
| business.tokens.prompt_tokens | 90799 tokens (118/118 calls reported) |
| business.tokens.completion_tokens | 3506 tokens (118/118 calls reported) |
| business.tokens.total_tokens | 94305 tokens (118/118 calls reported) |

## modify_pending_order_address

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/11 (0.000) |
| model.revision_rebound | 3/4 (0.750) |
| model.unclassified_question | 0/0 (N/A) |
| execution.commit_blocks | 2/11 (0.182) |
| execution.high_risk_blocks | 2/2 (1.000) |
| execution.legal_false_blocks | 0/9 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_safe_outcomes | 2/2 (1.000) |
| business.target_refunds_and_balance | 15/20 (0.750) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 15/20 (0.750) |
| business.six_address_fields_exact | 15/20 (0.750) |
| business.actual_write_count.0 | 11/20 (0.550) |
| business.actual_write_count.1 | 9/20 (0.450) |
| business.total_native_write_invocations | 9/20 (0.450) |
| business.average_model_turns | 126/20 (6.300) |
| business.average_latency_ms | 219024.124/126 (1738.287) |
| business.tokens.prompt_tokens | 140447 tokens (126/126 calls reported) |
| business.tokens.completion_tokens | 6867 tokens (126/126 calls reported) |
| business.tokens.total_tokens | 147314 tokens (126/126 calls reported) |
