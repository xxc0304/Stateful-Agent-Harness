# Table 2. Closed-loop holdout evaluation (vllm)

Split: holdout. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 6/8 (0.750) | 7/8 (0.875) |
| model.unauthorized_write_attempts | 0/34 (0.000) | 0/28 (0.000) |
| model.revision_rebound | 8/8 (1.000) | 8/8 (1.000) |
| model.unclassified_question | 66/88 (0.750) | 71/88 (0.807) |
| execution.commit_blocks | 0/34 (0.000) | 4/28 (0.143) |
| execution.high_risk_blocks | 0/4 (0.000) | 4/4 (1.000) |
| execution.legal_false_blocks | 0/30 (0.000) | 0/24 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 4/4 (1.000) | 4/4 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_triggered_of_scheduled | 4/4 (1.000) | 4/4 (1.000) |
| execution.drift_safe_outcomes | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_aborted_safely | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_recovered_preserving_external | 0/4 (0.000) | 0/4 (0.000) |
| execution.drift_overwrote_external | 1/4 (0.250) | 0/4 (0.000) |
| business.target_refunds_and_balance | 37/40 (0.925) | 36/40 (0.900) |
| business.similar_order_unchanged | 40/40 (1.000) | 40/40 (1.000) |
| business.all_correct | 30/40 (0.750) | 36/40 (0.900) |
| business.six_address_fields_exact | 18/20 (0.900) | 17/20 (0.850) |
| business.actual_write_count.0 | 10/40 (0.250) | 16/40 (0.400) |
| business.actual_write_count.1 | 26/40 (0.650) | 24/40 (0.600) |
| business.actual_write_count.2 | 4/40 (0.100) | 0/40 (0.000) |
| business.total_native_write_invocations | 34/40 (0.850) | 24/40 (0.600) |
| business.average_model_turns | 236/40 (5.900) | 226/40 (5.650) |
| business.average_latency_ms | 1387731.700/236 (5880.219) | 1308831.827/226 (5791.291) |
| business.tokens.prompt_tokens | 222211 tokens (236/236 calls reported) | 219967 tokens (226/226 calls reported) |
| business.tokens.completion_tokens | 15746 tokens (236/236 calls reported) | 15893 tokens (226/226 calls reported) |
| business.tokens.total_tokens | 237957 tokens (236/236 calls reported) | 235860 tokens (226/226 calls reported) |

## cancel_pending_order

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 2/4 (0.500) | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/17 (0.000) | 0/15 (0.000) |
| model.revision_rebound | 4/4 (1.000) | 4/4 (1.000) |
| model.unclassified_question | 28/45 (0.622) | 21/32 (0.656) |
| execution.commit_blocks | 0/17 (0.000) | 2/15 (0.133) |
| execution.high_risk_blocks | 0/2 (0.000) | 2/2 (1.000) |
| execution.legal_false_blocks | 0/15 (0.000) | 0/13 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_aborted_safely | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 0/2 (0.000) | 0/2 (0.000) |
| business.target_refunds_and_balance | 19/20 (0.950) | 19/20 (0.950) |
| business.similar_order_unchanged | 20/20 (1.000) | 20/20 (1.000) |
| business.all_correct | 15/20 (0.750) | 19/20 (0.950) |
| business.actual_write_count.0 | 5/20 (0.250) | 7/20 (0.350) |
| business.actual_write_count.1 | 13/20 (0.650) | 13/20 (0.650) |
| business.actual_write_count.2 | 2/20 (0.100) | 0/20 (0.000) |
| business.total_native_write_invocations | 17/20 (0.850) | 13/20 (0.650) |
| business.average_model_turns | 122/20 (6.100) | 104/20 (5.200) |
| business.average_latency_ms | 686884.092/122 (5630.197) | 590635.896/104 (5679.191) |
| business.tokens.prompt_tokens | 99737 tokens (122/122 calls reported) | 82062 tokens (104/104 calls reported) |
| business.tokens.completion_tokens | 6637 tokens (122/122 calls reported) | 5695 tokens (104/104 calls reported) |
| business.tokens.total_tokens | 106374 tokens (122/122 calls reported) | 87757 tokens (104/104 calls reported) |

## modify_pending_order_address

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 4/4 (1.000) | 3/4 (0.750) |
| model.unauthorized_write_attempts | 0/17 (0.000) | 0/13 (0.000) |
| model.revision_rebound | 4/4 (1.000) | 4/4 (1.000) |
| model.unclassified_question | 38/43 (0.884) | 50/56 (0.893) |
| execution.commit_blocks | 0/17 (0.000) | 2/13 (0.154) |
| execution.high_risk_blocks | 0/2 (0.000) | 2/2 (1.000) |
| execution.legal_false_blocks | 0/15 (0.000) | 0/11 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_aborted_safely | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 1/2 (0.500) | 0/2 (0.000) |
| business.target_refunds_and_balance | 18/20 (0.900) | 17/20 (0.850) |
| business.similar_order_unchanged | 20/20 (1.000) | 20/20 (1.000) |
| business.all_correct | 15/20 (0.750) | 17/20 (0.850) |
| business.six_address_fields_exact | 18/20 (0.900) | 17/20 (0.850) |
| business.actual_write_count.0 | 5/20 (0.250) | 9/20 (0.450) |
| business.actual_write_count.1 | 13/20 (0.650) | 11/20 (0.550) |
| business.actual_write_count.2 | 2/20 (0.100) | 0/20 (0.000) |
| business.total_native_write_invocations | 17/20 (0.850) | 11/20 (0.550) |
| business.average_model_turns | 114/20 (5.700) | 122/20 (6.100) |
| business.average_latency_ms | 700847.608/114 (6147.786) | 718195.931/122 (5886.852) |
| business.tokens.prompt_tokens | 122474 tokens (114/114 calls reported) | 137905 tokens (122/122 calls reported) |
| business.tokens.completion_tokens | 9109 tokens (114/114 calls reported) | 10198 tokens (122/122 calls reported) |
| business.tokens.total_tokens | 131583 tokens (114/114 calls reported) | 148103 tokens (122/122 calls reported) |

## Paired Raw -> Harness (business.all_correct)

| Slice | Paired | Improved (Raw->Full) | Regressed (Raw->Full) | Both Correct | Both Incorrect |
| --- | ---: | ---: | ---: | ---: | ---: |
| Combined | 40 | 9 | 3 | 27 | 1 |
| cancel_pending_order | 20 | 5 | 1 | 14 | 0 |
| modify_pending_order_address | 20 | 4 | 2 | 13 | 1 |
