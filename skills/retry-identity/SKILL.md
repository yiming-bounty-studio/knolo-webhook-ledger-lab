---
name: retry-identity
description: Decide whether a repeated synthetic delivery webhook is a harmless retry or an identity conflict.
---
# Retry identity (WEBHOOK RETRY IDENTITY)
A transport delivery can occur more than once. Use a producer-scoped event identifier and a canonical digest of the immutable event payload, not arrival time, to distinguish delivery from logical state change.

If the exact same event ID arrives again and its canonical payload digest matches the original, the decision is DUPLICATE. Preserve the first intake row; do not apply the state update or advance the ledger a second time.

If the same event ID carries different canonical content, the decision is ID_CONFLICT. Preserve both input row references and quarantine the later event. Do not silently choose by arrival order. In a multi-producer system the key must include the authenticated producer namespace.

The demo assumes all events belong to one synthetic producer. Compare canonical JSON fields with sorted keys; this is an internal demo convention, not an interoperability claim.
