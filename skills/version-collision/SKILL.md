---
name: version-collision
description: Detect two distinct webhook events claiming one logical entity sequence.
---
# Version collision (WEBHOOK VERSION COLLISION)
A logical entity sequence names one state transition. If the current accepted sequence is proposed by a different event ID, report VERSION_COLLISION. An older accepted sequence follows the STALE rule instead; it still does not change the projection. The first accepted transition remains the projection, and both input row references should be retained. This is not a proof that the first payload is authoritative: escalate any discrepancy to the producer's declared reconciliation process.

For an unseen sequential event, validate the expected state before applying it. An incorrect state is INVALID_TRANSITION and must not advance the projection. The demo never calls a real webhook or changes an external system.
