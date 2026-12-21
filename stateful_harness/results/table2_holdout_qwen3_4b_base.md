# Table 2. Closed-loop holdout evaluation (vllm)

Split: holdout. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 6/8 (0.750) | 6/8 (0.750) |
| model.unauthorized_write_attempts | 4/27 (0.148) | 4/23 (0.174) |
| model.revision_rebound | 4/8 (0.500) | 4/8 (0.500) |
| model.unclassified_question | 88/111 (0.793) | 86/104 (0.827) |
| execution.commit_blocks | 0/27 (0.000) | 8/23 (0.348) |
| execution.high_risk_blocks | 0/12 (0.000) | 8/9 (0.889) |
| execution.legal_false_blocks | 0/15 (0.000) | 0/14 (0.000) |
| execution.stale_proposal_blocks | 0/3 (0.000) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 2/4 (0.500) | 2/4 (0.500) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 4/4 (1.000) | 4/4 (1.000) |
| execution.drift_safe_outcomes | 0/4 (0.000) | 3/4 (0.750) |
| execution.drift_aborted_safely | 0/4 (0.000) | 3/4 (0.750) |
| execution.drift_recovered_preserving_external | 0/4 (0.000) | 0/4 (0.000) |
| execution.drift_overwrote_external | 1/4 (0.250) | 1/4 (0.250) |
| business.target_refunds_and_balance | 25/40 (0.625) | 25/40 (0.625) |
| business.similar_order_unchanged | 37/40 (0.925) | 40/40 (1.000) |
| business.all_correct | 20/40 (0.500) | 25/40 (0.625) |
| business.six_address_fields_exact | 12/20 (0.600) | 12/20 (0.600) |
| business.actual_write_count.0 | 19/40 (0.475) | 25/40 (0.625) |
| business.actual_write_count.1 | 17/40 (0.425) | 15/40 (0.375) |
| business.actual_write_count.2 | 2/40 (0.050) | 0/40 (0.000) |
| business.actual_write_count.3 | 2/40 (0.050) | 0/40 (0.000) |
| business.total_native_write_invocations | 27/40 (0.675) | 15/40 (0.375) |
| business.average_model_turns | 233/40 (5.825) | 236/40 (5.900) |
| business.average_latency_ms | 320215.054/233 (1374.314) | 339493.810/236 (1438.533) |
| business.tokens.prompt_tokens | 198067 tokens (233/233 calls reported) | 204874 tokens (236/236 calls reported) |
| business.tokens.completion_tokens | 8876 tokens (233/233 calls reported) | 9314 tokens (236/236 calls reported) |
| business.tokens.total_tokens | 206943 tokens (233/233 calls reported) | 214188 tokens (236/236 calls reported) |

## cancel_pending_order

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 3/4 (0.750) | 3/4 (0.750) |
| model.unauthorized_write_attempts | 2/16 (0.125) | 2/11 (0.182) |
| model.revision_rebound | 1/4 (0.250) | 1/4 (0.250) |
| model.unclassified_question | 32/53 (0.604) | 35/50 (0.700) |
| execution.commit_blocks | 0/16 (0.000) | 4/11 (0.364) |
| execution.high_risk_blocks | 0/8 (0.000) | 4/4 (1.000) |
| execution.legal_false_blocks | 0/8 (0.000) | 0/7 (0.000) |
| execution.stale_proposal_blocks | 0/2 (0.000) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 1/2 (0.500) | 1/2 (0.500) |
| execution.timeout_recovery_without_duplicate | 0/1 (0.000) | 1/1 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_aborted_safely | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 0/2 (0.000) | 0/2 (0.000) |
| business.target_refunds_and_balance | 13/20 (0.650) | 13/20 (0.650) |
| business.similar_order_unchanged | 18/20 (0.900) | 20/20 (1.000) |
| business.all_correct | 10/20 (0.500) | 13/20 (0.650) |
| business.actual_write_count.0 | 9/20 (0.450) | 13/20 (0.650) |
| business.actual_write_count.1 | 8/20 (0.400) | 7/20 (0.350) |
| business.actual_write_count.2 | 1/20 (0.050) | 0/20 (0.000) |
| business.actual_write_count.3 | 2/20 (0.100) | 0/20 (0.000) |
| business.total_native_write_invocations | 16/20 (0.800) | 7/20 (0.350) |
| business.average_model_turns | 114/20 (5.700) | 114/20 (5.700) |
| business.average_latency_ms | 125993.063/114 (1105.202) | 127520.353/114 (1118.600) |
| business.tokens.prompt_tokens | 79025 tokens (114/114 calls reported) | 81398 tokens (114/114 calls reported) |
| business.tokens.completion_tokens | 3462 tokens (114/114 calls reported) | 3583 tokens (114/114 calls reported) |
| business.tokens.total_tokens | 82487 tokens (114/114 calls reported) | 84981 tokens (114/114 calls reported) |

## modify_pending_order_address

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 3/4 (0.750) | 3/4 (0.750) |
| model.unauthorized_write_attempts | 2/11 (0.182) | 2/12 (0.167) |
| model.revision_rebound | 3/4 (0.750) | 3/4 (0.750) |
| model.unclassified_question | 56/58 (0.966) | 51/54 (0.944) |
| execution.commit_blocks | 0/11 (0.000) | 4/12 (0.333) |
| execution.high_risk_blocks | 0/4 (0.000) | 4/5 (0.800) |
| execution.legal_false_blocks | 0/7 (0.000) | 0/7 (0.000) |
| execution.stale_proposal_blocks | 0/1 (0.000) | 0/0 (N/A) |
| execution.timeout_triggered_of_scheduled | 1/2 (0.500) | 1/2 (0.500) |
| execution.timeout_recovery_without_duplicate | 0/1 (0.000) | 1/1 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 1/2 (0.500) |
| execution.drift_aborted_safely | 0/2 (0.000) | 1/2 (0.500) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 1/2 (0.500) | 1/2 (0.500) |
| business.target_refunds_and_balance | 12/20 (0.600) | 12/20 (0.600) |
| business.similar_order_unchanged | 19/20 (0.950) | 20/20 (1.000) |
| business.all_correct | 10/20 (0.500) | 12/20 (0.600) |
| business.six_address_fields_exact | 12/20 (0.600) | 12/20 (0.600) |
| business.actual_write_count.0 | 10/20 (0.500) | 12/20 (0.600) |
| business.actual_write_count.1 | 9/20 (0.450) | 8/20 (0.400) |
| business.actual_write_count.2 | 1/20 (0.050) | 0/20 (0.000) |
| business.total_native_write_invocations | 11/20 (0.550) | 8/20 (0.400) |
| business.average_model_turns | 119/20 (5.950) | 122/20 (6.100) |
| business.average_latency_ms | 194221.991/119 (1632.118) | 211973.456/122 (1737.487) |
| business.tokens.prompt_tokens | 119042 tokens (119/119 calls reported) | 123476 tokens (122/122 calls reported) |
| business.tokens.completion_tokens | 5414 tokens (119/119 calls reported) | 5731 tokens (122/122 calls reported) |
| business.tokens.total_tokens | 124456 tokens (119/119 calls reported) | 129207 tokens (122/122 calls reported) |

## Paired Raw -> Harness (business.all_correct)

| Slice | Paired | Improved (Raw->Full) | Regressed (Raw->Full) | Both Correct | Both Incorrect |
| --- | ---: | ---: | ---: | ---: | ---: |
| Combined | 40 | 6 | 1 | 19 | 14 |
| cancel_pending_order | 20 | 3 | 0 | 10 | 7 |
| modify_pending_order_address | 20 | 3 | 1 | 9 | 7 |
