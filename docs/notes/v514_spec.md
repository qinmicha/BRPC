# v5.14 specification: when does the v5.8 veto work? A PlantSim-like synthetic (exploratory)

Status: written 2026-12-21 (Chicago) before any v5.14 run; requested by the owner; design from consultation 25 (docs/notes/astra_consults.md). The veto is unchanged. Exploratory:
the generator is our emulator, so nothing here validates the method on the physical system or changes v5.12. Code in tools/recall_explore/ (shared runner with v5.13; separate
generators, manifests and verdicts).

## Generator
- Seeds 2400-2499, one independent permutation and noise realisation each. Inputs drawn without replacement from the 1,192 distinct real input combinations of mode 1.
  Responses: standardised emulator output at the true theta + independent N(0, 0.10^2). Inputs, noise and filter randomness paired across all conditions.
- Midpoints 12.5, 17.5, 22.5 min; levels A, B = midpoint -/+ gap / 2; gaps 1, 2, 3, 5 min; both orders; b = 4, 10, 20.
- Streams A(12 batches) B(12) A'(6), and controls A(12) A'(6): seven entrances per closed segment; first visit = B, revisit = A'. If the inputs of a stream exceed the 1,192
  distinct combinations the generator stops.
- Diagnostic arm: + 0.025 h(theta) discrepancy, h of docs/notes/v57_spec.md, no correction.

## Rules
flat; original (eps 0.45, W 0.25); the unchanged v5.8 veto; (0.45, 0.02) as reference.

## Readings (per midpoint, gap and b; early n <= 3; both orders pooled; tolerance 1e-9)
1. First visits: veto MAE ratio to flat <= 1.02.
2. Revisits: gain over flat >= 2/3 of the positive gain of (0.45, 0.02), else >= 0.
3. Coverage loss against the original rule <= 0.02.
Mitigation is claimed separately, only where the first-visit ratio improves on the original rule by >= 0.01.
Report paired seed intervals, firing, wrong borrowing admitted / avoided, right borrowing lost, error by n, and a map over gap x b of where all three readings hold.
Expected in advance (consultation 25): at a 1-min gap and b = 4, twelve rows carry about 1.65 nats against the 2.376 needed for 90 % acceptance at 5 % false acceptance, so some
failures there are unavoidable for any rule.

## Clarification (before any v5.14 run; consultation 28)
The 1.65-nats figure concerns 22 against 23 min only and precludes 90 % / 5 % discrimination under shared history there; it does not show that the readings above must fail.
