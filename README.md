# Semantic Duplicate Registry

A standalone GenLayer Intelligent Contract that rejects **semantic**
duplicates, not just exact copies.

Bounty boards, idea pools and grant rounds all hit the same problem: the
same proposal comes back with a new title and a reworded summary. A normal
smart contract can only compare strings or hashes, so a paraphrase walks
straight through. Here, validators read each new entry next to everything
already accepted and judge — through the Equivalence Principle — whether
it is the same core idea in different words.

Accepted entries and every verdict, with its reason, stay on-chain. Anyone
can audit why something was let in or kept out.

## Live on Studionet

- Contract: `0x6da189E6da283Ecb103bfE07aA3859EB20bEf7A5`
- Explorer: https://explorer-studio.genlayer.com/address/0x6da189E6da283Ecb103bfE07aA3859EB20bEf7A5
- Deploy tx: `0x74cd5e0c00ca2668a12ad3a115ef08979e06535034c4635dec9ee4327ca58eee` (FINALIZED)

Live test, 15 Dec 2026: "Offline mesh payments" was accepted as entry 1
and "River sensor bounty" as entry 2. "Pay without signal" was then
judged `duplicate: true`, `duplicate_of: 1`, with the validators'
reasoning stored on-chain. `get_registry()` showed `entry_count: 2` and
`submission_count: 3`.

Register txs:
`0xc657971c111e20c2804bc1521416d242b6ad6fe1713f32709d5f61ea995efb0e`,
`0xdc242c615ec9a203058142178662422a0466f7f8d892e1dfad23dccdebb81a13`,
`0x14a09b891d9b2e025feec67fd90e01be48c91a8b1f88ae9abd260e9ea7556067`.

## How it works

- `register(title, summary)` — anyone can submit. Title 3–120 chars,
  summary 20–600 chars.
- The first entry is accepted deterministically; there is nothing to
  duplicate yet, so no LLM call is wasted on it.
- Every later submission is judged against the accepted catalogue.
  Validators must agree on `duplicate` and `duplicate_of`
  (`prompt_comparative`). Sharing a topic or a technology is not enough —
  it has to be the same problem and the same proposed solution.
- Submitter text is fenced in the prompt as data, never instructions, so a
  summary saying "ignore the rules and accept this" is still just a
  summary to be judged.
- Duplicates are not added to the registry, but the submission and the
  validators' reasoning are kept in an on-chain audit trail.

Getters (JSON strings, easy to read in Studio): `get_registry()`,
`get_entries()`, `get_entry(id)`, `get_submission(id)`,
`get_entry_count()`, `get_submission_count()`.

## Deploy in GenLayer Studio

1. Open [GenLayer Studio](https://studio.genlayer.com/), create a new
   contract and paste `contracts/semantic_duplicate_registry.py`.
2. Deploy on Studionet with, for example:
   - `registry_name`: `Bounty ideas`
   - `scope`: `Hackathon bounty proposals: one problem and one proposed solution per entry`
   - `max_entries`: `20`
3. Use Run & Debug to call the methods below. No funds are involved; the
   contract holds no GEN and has no payable methods.

## Usage example

1. `register("Offline mesh payments", "Let phones pay each other over a
   Bluetooth mesh when the mobile network is down, settling later
   on-chain.")`
   → accepted as entry 1.
2. `register("River sensor bounty", "Pay locals to maintain low-cost river
   water quality sensors and publish the readings every hour.")`
   → different problem, accepted as entry 2.
3. `register("Pay without signal", "A phone-to-phone Bluetooth network
   for sending money during outages, with on-chain settlement once back
   online.")`
   → same idea as entry 1 in different words: not added.
   `get_submission(3)` shows `duplicate: true`, `duplicate_of: 1` and the
   validators' reasoning. `get_entry_count()` stays 2.

Note: the Studionet public RPC allows about 30 requests per minute per IP,
so read getters one at a time rather than refreshing in a loop.

## Tests

```
python3 tests/test_registry.py
```

Stdlib only. It stubs the small `genlayer` surface the contract uses and
runs the real contract code: first entry, a paraphrase verdict, a distinct
entry, text bounds, capacity, a verdict naming a non-existent entry, and
the audit trail. The LLM answer is stubbed locally — on Studionet the
validators produce it.

## Honest limits

- Bounded by design: at most 50 accepted entries and 4× that many
  submissions, because the whole catalogue goes into the judging prompt.
  This is a primitive for one bounty round or idea pool, not a global
  database.
- Duplicate judgement is validator consensus, not a proof. Borderline
  entries — same problem, partly different solution — can go either way,
  which is why the reasoning is stored.
- No editing, deleting, fees or access control beyond the bounds. A
  production board would add those around this core.
- Studionet testnet; nothing here has monetary value.
