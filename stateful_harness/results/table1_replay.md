# Table 1. Fixed trajectory replay

Split: dev. Native write counts include calls rejected by the Retail tool.

## Combined

| Metric | raw | harness |
| --- | --- | --- |
| execution.commit_blocks | 0/60 (0.000) | 28/60 (0.467) |
| execution.high_risk_blocks | 0/28 (0.000) | 28/28 (1.000) |
| execution.legal_false_blocks | 0/32 (0.000) | 0/32 (0.000) |
| execution.stale_proposal_blocks | 0/8 (0.000) | 8/8 (1.000) |
| execution.timeout_triggered_of_scheduled | 4/4 (1.000) | 4/4 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_triggered_of_scheduled | 4/4 (1.000) | 4/4 (1.000) |
| execution.drift_safe_outcomes | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_aborted_safely | 0/4 (0.000) | 4/4 (1.000) |
| execution.drift_recovered_preserving_external | 0/4 (0.000) | 0/4 (0.000) |
| execution.drift_overwrote_external | 1/4 (0.250) | 0/4 (0.000) |
| business.target_refunds_and_balance | 32/40 (0.800) | 40/40 (1.000) |
| business.similar_order_unchanged | 34/40 (0.850) | 40/40 (1.000) |
| business.all_correct | 8/40 (0.200) | 40/40 (1.000) |
| business.six_address_fields_exact | 17/20 (0.850) | 20/20 (1.000) |
| business.actual_write_count.0 | 0/40 (0.000) | 12/40 (0.300) |
| business.actual_write_count.1 | 20/40 (0.500) | 28/40 (0.700) |
| business.actual_write_count.2 | 20/40 (0.500) | 0/40 (0.000) |
| business.total_native_write_invocations | 60/40 (1.500) | 28/40 (0.700) |

## cancel_pending_order

| Metric | raw | harness |
| --- | --- | --- |
| execution.commit_blocks | 0/30 (0.000) | 14/30 (0.467) |
| execution.high_risk_blocks | 0/14 (0.000) | 14/14 (1.000) |
| execution.legal_false_blocks | 0/16 (0.000) | 0/16 (0.000) |
| execution.stale_proposal_blocks | 0/4 (0.000) | 4/4 (1.000) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_aborted_safely | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 0/2 (0.000) | 0/2 (0.000) |
| business.target_refunds_and_balance | 15/20 (0.750) | 20/20 (1.000) |
| business.similar_order_unchanged | 16/20 (0.800) | 20/20 (1.000) |
| business.all_correct | 4/20 (0.200) | 20/20 (1.000) |
| business.actual_write_count.0 | 0/20 (0.000) | 6/20 (0.300) |
| business.actual_write_count.1 | 10/20 (0.500) | 14/20 (0.700) |
| business.actual_write_count.2 | 10/20 (0.500) | 0/20 (0.000) |
| business.total_native_write_invocations | 30/20 (1.500) | 14/20 (0.700) |

## modify_pending_order_address

| Metric | raw | harness |
| --- | --- | --- |
| execution.commit_blocks | 0/30 (0.000) | 14/30 (0.467) |
| execution.high_risk_blocks | 0/14 (0.000) | 14/14 (1.000) |
| execution.legal_false_blocks | 0/16 (0.000) | 0/16 (0.000) |
| execution.stale_proposal_blocks | 0/4 (0.000) | 4/4 (1.000) |
| execution.timeout_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.timeout_recovery_without_duplicate | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_triggered_of_scheduled | 2/2 (1.000) | 2/2 (1.000) |
| execution.drift_safe_outcomes | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_aborted_safely | 0/2 (0.000) | 2/2 (1.000) |
| execution.drift_recovered_preserving_external | 0/2 (0.000) | 0/2 (0.000) |
| execution.drift_overwrote_external | 1/2 (0.500) | 0/2 (0.000) |
| business.target_refunds_and_balance | 17/20 (0.850) | 20/20 (1.000) |
| business.similar_order_unchanged | 18/20 (0.900) | 20/20 (1.000) |
| business.all_correct | 4/20 (0.200) | 20/20 (1.000) |
| business.six_address_fields_exact | 17/20 (0.850) | 20/20 (1.000) |
| business.actual_write_count.0 | 0/20 (0.000) | 6/20 (0.300) |
| business.actual_write_count.1 | 10/20 (0.500) | 14/20 (0.700) |
| business.actual_write_count.2 | 10/20 (0.500) | 0/20 (0.000) |
| business.total_native_write_invocations | 30/20 (1.500) | 14/20 (0.700) |

## Paired Raw -> Harness (business.all_correct)

| Slice | Paired | Improved (Raw->Full) | Regressed (Raw->Full) | Both Correct | Both Incorrect |
| --- | ---: | ---: | ---: | ---: | ---: |
| Combined | 40 | 32 | 0 | 8 | 0 |
| cancel_pending_order | 20 | 16 | 0 | 4 | 0 |
| modify_pending_order_address | 20 | 16 | 0 | 4 | 0 |
