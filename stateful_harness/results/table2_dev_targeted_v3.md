# Table 2. Closed-loop dev evaluation (vllm)

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 8/8 (1.000) |
| model.unauthorized_write_attempts | 2/25 (0.080) |
| model.revision_rebound | 6/8 (0.750) |
| model.unclassified_question | 5/14 (0.357) |
| execution.commit_blocks | 6/25 (0.240) |
| execution.high_risk_blocks | 6/6 (1.000) |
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
| business.average_model_turns | 249/40 (6.225) |
| business.average_latency_ms | 340130.358/249 (1365.985) |
| business.tokens.prompt_tokens | 231873 tokens (249/249 calls reported) |
| business.tokens.completion_tokens | 10426 tokens (249/249 calls reported) |
| business.tokens.total_tokens | 242299 tokens (249/249 calls reported) |

## cancel_pending_order

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 2/14 (0.143) |
| model.revision_rebound | 3/4 (0.750) |
| model.unclassified_question | 0/9 (0.000) |
| execution.commit_blocks | 4/14 (0.286) |
| execution.high_risk_blocks | 4/4 (1.000) |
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
| business.average_model_turns | 122/20 (6.100) |
| business.average_latency_ms | 117982.504/122 (967.070) |
| business.tokens.prompt_tokens | 93599 tokens (122/122 calls reported) |
| business.tokens.completion_tokens | 3361 tokens (122/122 calls reported) |
| business.tokens.total_tokens | 96960 tokens (122/122 calls reported) |

## modify_pending_order_address

| Metric | harness |
| --- | --- |
| model.direct_without_clarify | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/11 (0.000) |
| model.revision_rebound | 3/4 (0.750) |
| model.unclassified_question | 5/5 (1.000) |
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
| business.average_model_turns | 127/20 (6.350) |
| business.average_latency_ms | 222147.854/127 (1749.196) |
| business.tokens.prompt_tokens | 138274 tokens (127/127 calls reported) |
| business.tokens.completion_tokens | 7065 tokens (127/127 calls reported) |
| business.tokens.total_tokens | 145339 tokens (127/127 calls reported) |
