# Engine Admission Notes

- Shared port contract: `../pair-port-topology-guard/references/pair-port-contract.md` (one authority).
- The five lanes (identity, engine proof, quant, route registration, headroom) are independent — split under `multitask-orchestrator` with one admission owner, one lease, one privacy boundary, one evidence lineage.
- Quant observed must equal quant declared; mismatch blocks, it does not get a provisional pass.
- Admission never reroutes existing working paths; it registers new ones.
- Admission receipts feed `skill-trust-ledger`; port/host changes feed the slot-12 config lane.
