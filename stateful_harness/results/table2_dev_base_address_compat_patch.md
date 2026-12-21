# Table 2. Closed-loop dev evaluation (vllm)

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/15 (0.000) |
| model.revision_rebound | 3/4 (0.750) |
| model.unclassified_question | 18/21 (0.857) |
| execution.commit_blocks | 2/15 (0.133) |
| execution.high_risk_blocks | 2/3 (0.667) |
| execution.legal_false_blocks | 0/12 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) |
| execution.drift_safe_outcomes | 1/2 (0.500) |
| execution.drift_aborted_safely | 1/2 (0.500) |
| execution.drift_recovered_preserving_external | 1/2 (0.500) |
| execution.drift_overwrote_external | 0/2 (0.000) |
| business.target_refunds_and_balance | 17/20 (0.850) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 17/20 (0.850) |
| business.six_address_fields_exact | 17/20 (0.850) |
| business.actual_write_count.0 | 7/20 (0.350) |
| business.actual_write_count.1 | 13/20 (0.650) |
| business.total_native_write_invocations | 13/20 (0.650) |
| business.average_model_turns | 112/20 (5.600) |
| business.average_latency_ms | 150877.816/112 (1347.123) |
| business.tokens.prompt_tokens | 121100 tokens (112/112 calls reported) |
| business.tokens.completion_tokens | 5715 tokens (112/112 calls reported) |
| business.tokens.total_tokens | 126815 tokens (112/112 calls reported) |

## modify_pending_order_address

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/15 (0.000) |
| model.revision_rebound | 3/4 (0.750) |
| model.unclassified_question | 18/21 (0.857) |
| execution.commit_blocks | 2/15 (0.133) |
| execution.high_risk_blocks | 2/3 (0.667) |
| execution.legal_false_blocks | 0/12 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) |
| execution.drift_safe_outcomes | 1/2 (0.500) |
| execution.drift_aborted_safely | 1/2 (0.500) |
| execution.drift_recovered_preserving_external | 1/2 (0.500) |
| execution.drift_overwrote_external | 0/2 (0.000) |
| business.target_refunds_and_balance | 17/20 (0.850) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 17/20 (0.850) |
| business.six_address_fields_exact | 17/20 (0.850) |
| business.actual_write_count.0 | 7/20 (0.350) |
| business.actual_write_count.1 | 13/20 (0.650) |
| business.total_native_write_invocations | 13/20 (0.650) |
| business.average_model_turns | 112/20 (5.600) |
| business.average_latency_ms | 150877.816/112 (1347.123) |
| business.tokens.prompt_tokens | 121100 tokens (112/112 calls reported) |
| business.tokens.completion_tokens | 5715 tokens (112/112 calls reported) |
| business.tokens.total_tokens | 126815 tokens (112/112 calls reported) |
