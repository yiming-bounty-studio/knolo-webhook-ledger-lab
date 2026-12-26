---
name: missing-predecessor
description: Hold a delivery webhook when a prior sequence is missing and replay safely after arrival.
---
# Missing predecessor (WEBHOOK MISSING PREDECESSOR)
A sequence more than one above the last accepted sequence is GAP. Retain the event in a pending set without applying it. When its predecessor arrives, re-check pending entries in sequence order. Only accept the next contiguous version with the expected state. If two pending events compete for the next version, do not choose at random: mark VERSION_COLLISION, quarantine both candidates, and freeze that sequence until an explicit reconciliation outside this demo.

Show the triggering input row and the input row for the released event. A duplicate retry while an event is pending is still a duplicate; it is not an extra pending record. A pending event that never becomes contiguous remains unresolved. This reference pack deliberately omits timers, network retries and real delivery integrations.
