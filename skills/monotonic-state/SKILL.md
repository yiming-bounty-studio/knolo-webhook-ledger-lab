---
name: monotonic-state
description: Handle late delivery of an older parcel-state webhook without rolling back a newer accepted state.
---
# Monotonic state (WEBHOOK MONOTONIC STATE)
For each entity, retain a verified current sequence and state. A late event whose sequence is smaller than the current sequence is STALE, even if it arrived later and has a new event identifier. Record its intake evidence, but never roll the projected state back.

Do not use arrival time to compare sequence numbers; they represent distinct axes. The synthetic producer has a reliable contiguous entity sequence beginning at 1. Its allowed transitions are created, packed, dispatched, delivered, in that order. If a producer does not guarantee a sequence or requires correction events, establish that contract first rather than applying this demo rule.
