# Table 2. Closed-loop dev evaluation (vllm)

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 8/8 (1.000) |
| model.unauthorized_write_attempts | 1/25 (0.040) |
| model.revision_rebound | 6/8 (0.750) |
| model.unclassified_question | 6/20 (0.300) |
| execution.commit_blocks | 5/25 (0.200) |
| execution.high_risk_blocks | 5/5 (1.000) |
| execution.legal_false_blocks | 0/20 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 4/4 (1.000) |
| execution.drift_safe_outcomes | 4/4 (1.000) |
| business.target_refunds_and_balance | 32/40 (0.800) |
| business.similar_order_unchanged | 40/40 (1.000) |
| business.all_correct | 32/40 (0.800) |
| business.six_address_fields_exact | 14/20 (0.700) |
| business.actual_write_count.0 | 20/40 (0.500) |
| business.actual_write_count.1 | 20/40 (0.500) |
| business.total_native_write_invocations | 20/40 (0.500) |
| business.average_model_turns | 242/40 (6.050) |
| business.average_latency_ms | 281633.663/242 (1163.775) |
| business.tokens.prompt_tokens | 227236 tokens (242/242 calls reported) |
| business.tokens.completion_tokens | 8655 tokens (242/242 calls reported) |
| business.tokens.total_tokens | 235891 tokens (242/242 calls reported) |

## cancel_pending_order

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 1/15 (0.067) |
| model.revision_rebound | 4/4 (1.000) |
| model.unclassified_question | 1/15 (0.067) |
| execution.commit_blocks | 3/15 (0.200) |
| execution.high_risk_blocks | 3/3 (1.000) |
| execution.legal_false_blocks | 0/12 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_safe_outcomes | 2/2 (1.000) |
| business.target_refunds_and_balance | 18/20 (0.900) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 18/20 (0.900) |
| business.actual_write_count.0 | 8/20 (0.400) |
| business.actual_write_count.1 | 12/20 (0.600) |
| business.total_native_write_invocations | 12/20 (0.600) |
| business.average_model_turns | 120/20 (6.000) |
| business.average_latency_ms | 102575.972/120 (854.800) |
| business.tokens.prompt_tokens | 91076 tokens (120/120 calls reported) |
| business.tokens.completion_tokens | 3088 tokens (120/120 calls reported) |
| business.tokens.total_tokens | 94164 tokens (120/120 calls reported) |

## modify_pending_order_address

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/10 (0.000) |
| model.revision_rebound | 2/4 (0.500) |
| model.unclassified_question | 5/5 (1.000) |
| execution.commit_blocks | 2/10 (0.200) |
| execution.high_risk_blocks | 2/2 (1.000) |
| execution.legal_false_blocks | 0/8 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 2/2 (1.000) |
| execution.drift_safe_outcomes | 2/2 (1.000) |
| business.target_refunds_and_balance | 14/20 (0.700) |
| business.similar_order_unchanged | 20/20 (1.000) |
| business.all_correct | 14/20 (0.700) |
| business.six_address_fields_exact | 14/20 (0.700) |
| business.actual_write_count.0 | 12/20 (0.600) |
| business.actual_write_count.1 | 8/20 (0.400) |
| business.total_native_write_invocations | 8/20 (0.400) |
| business.average_model_turns | 122/20 (6.100) |
| business.average_latency_ms | 179057.691/122 (1467.686) |
| business.tokens.prompt_tokens | 136160 tokens (122/122 calls reported) |
| business.tokens.completion_tokens | 5567 tokens (122/122 calls reported) |
| business.tokens.total_tokens | 141727 tokens (122/122 calls reported) |
