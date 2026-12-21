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
| business.average_model_turns | 240/40 (6.000) |
| business.average_latency_ms | 298326.845/240 (1243.029) |
| business.tokens.prompt_tokens | 230016 tokens (240/240 calls reported) |
| business.tokens.completion_tokens | 9158 tokens (240/240 calls reported) |
| business.tokens.total_tokens | 239174 tokens (240/240 calls reported) |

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
| business.average_model_turns | 116/20 (5.800) |
| business.average_latency_ms | 107174.931/116 (923.922) |
| business.tokens.prompt_tokens | 90228 tokens (116/116 calls reported) |
| business.tokens.completion_tokens | 3224 tokens (116/116 calls reported) |
| business.tokens.total_tokens | 93452 tokens (116/116 calls reported) |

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
| business.average_model_turns | 124/20 (6.200) |
| business.average_latency_ms | 191151.913/124 (1541.548) |
| business.tokens.prompt_tokens | 139788 tokens (124/124 calls reported) |
| business.tokens.completion_tokens | 5934 tokens (124/124 calls reported) |
| business.tokens.total_tokens | 145722 tokens (124/124 calls reported) |
