# Transport / Input Priority Fixture

Treat transport fidelity as part of operator-intent fidelity, not a separate reliability chore.

## P0 tags

Use these tags when relevant:

- `task_creation_timeout`
- `timeout_submitting_message`
- `no_short_timeouts`
- `newest_operator_input_wins`
- `durable_steer_outbox`
- `delayed_duplicate_delivery_guard`

## Fail rules

Fail the operator-intent gate when any of these are true:

1. a task-creation timeout or thread-send timeout causes the lane to drop, defer, or silently lose the newest operator steer;
2. delayed duplicate delivery replays an older steer after a newer steer already exists;
3. a stale or bounced message overrides the newest explicit Eddie instruction;
4. a timeout leads the lane to count status chatter, a summary, a receipt, or non-delivery as completion;
5. a critical steer is sent without the durable outbox packet and dedupe key required by the lane;
6. short timeout behavior is used on a critical steer after the `NO SHORT TIMEOUTS` directive.

## Pass rules

Pass only when all are true:

- the newest explicit operator input is recorded and treated as the governing steer;
- delayed duplicates are recognized and do not override newer intent;
- durable outbox packet path and dedupe key are preserved for critical steers;
- timeout incidents are classified as open blockers or repaired paths, not hidden behind support artifacts.

## Required packet fields

- `transport_failure_tags`
- `newest_operator_input_wins`
- `delivery_fidelity_state`
- `durable_outbox_packet`
- `critical_dedupe_key`
- `newest_operator_input_timestamp` when known
- `superseded_input_ids` when known

## Privacy-safe transport examples

- Good: record the outbox packet path, dedupe key, timeout class, and newest-input authority without exposing private message content beyond what the local lane already governs.
- Bad: drop the newest input, resend blindly, or claim success because a receipt exists somewhere.
