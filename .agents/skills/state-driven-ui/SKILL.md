---
name: state-driven-ui
description: Design, implement, or review UI feedback for asynchronous operations. Use for busy indicators, measured progress, motion tied to real events, interrupted transitions, and completion or recovery states.
---

# State-driven UI

Start with the moment after the user confirms an action. What changes on the next frame? What evidence permits the final frame?

## Connect feedback to the operation

Trace the actual control through dispatch, worker events, verification and rendering. Derive the label, available actions, accessible status and motion from the same operation and target. Ignore stale replies and animation callbacks from previous attempts.

| Evidence | What the user sees and can do |
| --- | --- |
| Ready or awaiting input | Show the action or missing input. Keep the scene still. |
| Action accepted locally | Acknowledge immediately, before the first network reply. Prevent a second submission. Surface dispatch failure immediately. |
| Working or actively checking | Name the current activity. Keep feedback continuous through gaps between events, including verification. Offer cancellation where supported. |
| Outcome unknown | Explain what remains unconfirmed. Stop movement when checking stops. Read back the result before offering to repeat a write. |
| Confirmed failure or cancellation | Stop activity, retain useful context and offer a safe next step. A cancelled wait can still leave a remote change unresolved. |
| Verified outcome | Reconcile displayed data, finish the success gesture once and enable the next valid action. |

Show counts or percentages only with trustworthy units and a known total. Label their scope. An upload can reach 100% while the server is still processing it. Use “Processing” until the result is available. A clock can pace a highlight but cannot advance a counter or certify success.

## Keep navigation stable

If a segmented strip shows location, derive its lit segments from navigation alone. During work, move **one highlight** across the full span of the lit segments. Compute its position once from elapsed time, then clip to their rectangles. Preserve gaps and dim segments. Keep the same phase across worker events and label changes. Stop on exit or resolution and restore the underlying strip. A three-chapter screen stays on chapter three throughout saving.

Reuse existing visual primitives, spacing and controls. With reduced motion, keep the static state and readable status. Announce meaningful changes to assistive technology without announcing animation frames.

## Give motion a meaning

Use the product’s own visual language. Choose which movement means work and which gesture commits to success. Preserve object position, scale and orientation at handoffs. Reverse an interrupted transition from its current pose. Reversing the view never undoes a write.

- In Cascade, the key slides in as work begins. Its teeth lift the pins. The cylinder turns with the key only after connection is verified.
- The firmware layer approaches the chip during backup. Hold it short of contact on a slow reply. On a fast reply, settle promptly and present contact, the final label and controls together. Skip the flourish when motion is reduced.
- The globe returns at completion. A change in signal color conveys a different connection. Keep measured speed separate from illustrative traffic.

## Test the handoff

Enter through the actual control. Hold the first reply, delay verification after the last unit, then try immediate success. Check the first busy frame, the last unverified frame and the first completed frame against the corresponding events. Test a lost reply, refusal, double click, Back midway, stale reply after re-entry, a second action and reduced motion. Verify that focus and actions recover, that no write repeats and that idle views stop scheduling animation frames. Distinguish preview timing, simulated responses and verified live behavior.
