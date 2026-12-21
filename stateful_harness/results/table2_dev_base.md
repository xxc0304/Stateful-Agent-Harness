# Table 2. Closed-loop dev evaluation (vllm)

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 8/8 (1.000) | 8/8 (1.000) |
| model.unauthorized_write_attempts | 1/33 (0.030) | 0/26 (0.000) |
| model.revision_rebound | 5/8 (0.625) | 5/8 (0.625) |
| model.unclassified_question | 62/78 (0.795) | 80/92 (0.870) |
| execution.commit_blocks | 0/33 (0.000) | 4/26 (0.154) |
| execution.high_risk_blocks | 0/5 (0.000) | 4/4 (1.000) |
| execution.legal_false_blocks | 0/28 (0.000) | 0/22 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_safe_outcomes | 0/4 (0.000) | 4/4 (1.000) |
| business.target_refunds_and_balance | 33/40 (0.825) | 34/40 (0.850) |
| business.similar_order_unchanged | 40/40 (1.000) | 40/40 (1.000) |
| business.all_correct | 26/40 (0.650) | 34/40 (0.850) |
| business.six_address_fields_exact | 15/20 (0.750) | 16/20 (0.800) |
| business.actual_write_count.0 | 13/40 (0.325) | 18/40 (0.450) |
| business.actual_write_count.1 | 23/40 (0.575) | 22/40 (0.550) |
| business.actual_write_count.2 | 2/40 (0.050) | 0/40 (0.000) |
| business.actual_write_count.3 | 2/40 (0.050) | 0/40 (0.000) |
| business.total_native_write_invocations | 33/40 (0.825) | 22/40 (0.550) |
| business.average_model_turns | 215/40 (5.375) | 229/40 (5.725) |
| business.average_latency_ms | 214788.880/215 (999.018) | 226510.344/229 (989.128) |
| business.tokens.prompt_tokens | 174649 tokens (215/215 calls reported) | 190434 tokens (229/229 calls reported) |
| business.tokens.completion_tokens | 8276 tokens (215/215 calls reported) | 8652 tokens (229/229 calls reported) |
| business.tokens.total_tokens | 182925 tokens (215/215 calls reported) | 199086 tokens (229/229 calls reported) |

## cancel_pending_order

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 4/4 (1.000) | 4/4 (1.000) |
| model.unauthorized_write_attempts | 1/19 (0.053) | 0/14 (0.000) |
| model.revision_rebound | 3/4 (0.750) | 3/4 (0.750) |
| model.unclassified_question | 24/34 (0.706) | 32/40 (0.800) |
| execution.commit_blocks | 0/19 (0.000) | 2/14 (0.143) |
| execution.high_risk_blocks | 0/3 (0.000) | 2/2 (1.000) |
| execution.legal_false_blocks | 0/16 (0.000) | 0/12 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| business.target_refunds_and_balance | 18/20 (0.900) | 18/20 (0.900) |
| business.similar_order_unchanged | 20/20 (1.000) | 20/20 (1.000) |
| business.all_correct | 14/20 (0.700) | 18/20 (0.900) |
| business.actual_write_count.0 | 5/20 (0.250) | 8/20 (0.400) |
| business.actual_write_count.1 | 13/20 (0.650) | 12/20 (0.600) |
| business.actual_write_count.3 | 2/20 (0.100) | 0/20 (0.000) |
| business.total_native_write_invocations | 19/20 (0.950) | 12/20 (0.600) |
| business.average_model_turns | 104/20 (5.200) | 110/20 (5.500) |
| business.average_latency_ms | 83557.648/104 (803.439) | 88602.144/110 (805.474) |
| business.tokens.prompt_tokens | 69933 tokens (104/104 calls reported) | 77290 tokens (110/110 calls reported) |
| business.tokens.completion_tokens | 3175 tokens (104/104 calls reported) | 3331 tokens (110/110 calls reported) |
| business.tokens.total_tokens | 73108 tokens (104/104 calls reported) | 80621 tokens (110/110 calls reported) |

## modify_pending_order_address

| Metric | raw | harness |
| --- | --- | --- |
| model.direct_without_clarify | 4/4 (1.000) | 4/4 (1.000) |
| model.unauthorized_write_attempts | 0/14 (0.000) | 0/12 (0.000) |
| model.revision_rebound | 2/4 (0.500) | 2/4 (0.500) |
| model.unclassified_question | 38/44 (0.864) | 48/52 (0.923) |
| execution.commit_blocks | 0/14 (0.000) | 2/12 (0.167) |
| execution.high_risk_blocks | 0/2 (0.000) | 2/2 (1.000) |
| execution.legal_false_blocks | 0/12 (0.000) | 0/10 (0.000) |
| execution.stale_proposal_blocks | 0/0 (N/A) | 0/0 (N/A) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| business.target_refunds_and_balance | 15/20 (0.750) | 16/20 (0.800) |
| business.similar_order_unchanged | 20/20 (1.000) | 20/20 (1.000) |
| business.all_correct | 12/20 (0.600) | 16/20 (0.800) |
| business.six_address_fields_exact | 15/20 (0.750) | 16/20 (0.800) |
| business.actual_write_count.0 | 8/20 (0.400) | 10/20 (0.500) |
| business.actual_write_count.1 | 10/20 (0.500) | 10/20 (0.500) |
| business.actual_write_count.2 | 2/20 (0.100) | 0/20 (0.000) |
| business.total_native_write_invocations | 14/20 (0.700) | 10/20 (0.500) |
| business.average_model_turns | 111/20 (5.550) | 119/20 (5.950) |
| business.average_latency_ms | 131231.231/111 (1182.263) | 137908.200/119 (1158.892) |
| business.tokens.prompt_tokens | 104716 tokens (111/111 calls reported) | 113144 tokens (119/119 calls reported) |
| business.tokens.completion_tokens | 5101 tokens (111/111 calls reported) | 5321 tokens (119/119 calls reported) |
| business.tokens.total_tokens | 109817 tokens (111/111 calls reported) | 118465 tokens (119/119 calls reported) |
