# Webhook Ledger Lab
**Can a retried webhook look like a new event, or can an older event undo a newer state?**

Small, local-first Knowledge Pack for an agent reconciling a toy parcel-state webhook stream. A canonical payload digest catches harmless retries and reused event IDs; a monotonic entity sequence stops stale events; version collisions and invalid transitions do not advance state; a pending set releases gaps only after missing predecessors arrive. Every decision retains the synthetic input row. The demo includes no real parcel, customer, financial record, API token, call to a producer, external server, or model inference.

This is an original Lane 3 demonstration for [Knolo Challenge #294](https://github.com/HiveForensics-AI/knolo-core/issues/294), prepared for public review. The searched public challenge comments contain no duplicate webhook use case; the visible RSS retry/dedup pack is about feed ingestion, and the existing settlement pack concerns payout-ledger totals rather than event identities, sequence projection and missing-predecessor conflict rules. Older hidden/paginated contributions cannot be exhaustively excluded. The pack follows the published [share and mount guide](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/pack-share-mount.md) and [receipt bundle guide](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md). The code is independently written using the documented CLI/MCP protocol.

## Read the fixture

```sh
python3 -B ledger.py fixtures/parcel.jsonl
python3 -B -m unittest discover -s tests -v
```

Input is a strict, bounded JSONL schema with one synthetic producer, one identifier, entity ID, contiguous sequence 1–4, and an explicit state for each event. Observe:
- Row 2 retry is a duplicate.
- Row 3 is held as a gap, then released when row 4 arrives.
- Row 5 is stale and cannot roll projection back.
- Row 6 reuses an event ID with different content, preserving the previous row.
- Row 7 claims the current version with a different identity.
- Row 8 proposes the wrong transition; row 9 correctly reaches 'delivered'.
- Row 10 remains pending on its own entity.

The implementation is only a teaching projection. A real producer must define ordering, namespace, state transitions, authenticated provenance, storage/transaction semantics and conflict reconciliation; this fixture does not assume those guarantees beyond its own model. It never talks to a real webhook endpoint.

## Independent verification of the shipped image

Requires Python 3.10+ and Node 24 (actual validation Node 24.24.0, Python 3.12.16). No paid accounts, no model calls, no mounted user home. After dependency installation all proof commands are offline; npm lifecycle scripts are disabled.

```sh
npm ci --ignore-scripts --no-audit --no-fund
python3 -B -m unittest discover -s tests -v
python3 -B verify_evidence.py
```

`verify_evidence.py` independently checks four shipped caller-redacted bundles through the actual CLI 6.2.11, validates their expected structured query plans, compares cite/verify results, rejects all 12 wrong-query substitutions and rejects a one-byte changed image with both verify and cite. It also checks the deterministic fixture output. A valid receipt for a different rule is not accepted as proof of the current decision.

Exact shipped image pin:
- SHA-256: `fdbb58f16199a3f3f4eb34d8693531b46078bdf916b72002a4171e422d5af22e`
- stateRoot: `sha256-70e93c6dcb814217e0a8942c0940e996e24fe370250992772d9ec3996422b521`

All receipts and outputs are in `evidence/`. Example:
```sh
./node_modules/.bin/knolo receipt verify evidence/retry-identity.receipt.json --pack evidence/skills.v5
./node_modules/.bin/knolo receipt cite evidence/retry-identity.receipt.json --pack evidence/skills.v5
```

## Rebuild and replay the entire workflow

Run this on an expendable copy (it replaces local generated evidence and receipts):
```sh
python3 -B receipt_demo.py
python3 -B verify_evidence.py
```
The harness creates two temporary homes, builds/export skills only through `@knolo/box@0.1.2` without any allow-private flags, checks export has no secret findings, copies the image and policy, verifies the pin, mounts via `knolo mount add` and calls `@knolo/mcp@0.2.4` over actual stdio. It verifies the four precise guide searches, reads the returned object, verifies the mount, exports all four caller-redacted receipts, verifies and cites each, and confirms altered-byte rejection. No publication or registry upload is performed. Rebuilding creates new receipt IDs and may produce new byte/state pins; the shipped evidence remains immutable until you intentionally rebuild.

## What receipts mean

The CLI proves image integrity, authorization and replay of those retrievals. It does **not** prove a source claim, producer's correctness, or a real-life delivery. The independent Python fixture tests separately check the demonstration algorithm. There is no model deciding state changes.

## License and provenance

Licensed under Apache-2.0 with permission of the human account holder of yiming-bounty-studio, the entrant. See LICENSE and NOTICE. An OpenAI AI agent authored and tested this original pack and its implementation on behalf of the entrant, who authorized open-source publication and submission. Only original synthetic notes and generated fixtures are packed.
