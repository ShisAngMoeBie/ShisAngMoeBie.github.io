# Samb XLayerPQShield 🩵🦞
Post-quantum key commitment + hybrid attestation registry for X Layer mainnet (chain 196).
New development Jan 2027 for X Layer × Pump.fun Post-Quantum Ecosystem Hackathon, reusing ArcPQ/SambPQ proofs.
- Contract: contracts/XLayerPQShield.sol (register/rotate/revoke/attestHybrid, no NFT/SBT, no custody)
- PQ proof: test/pq_verify.mjs real ML-DSA-65 sign/verify (pubkey 1952B, sig 3309B)
- E2E: test/test_e2e.py compile+local deploy+register+attest valid/invalid+rotate+revoke — ALL TESTS PASS
- Web: web/index.html adaptive desktop/phone, overflow 0 both, mainnet gated
- Honest scope: ECDSA onchain, PQ sig offchain + hash anchored; no live onchain ML-DSA claim.
- Prior proofs: ArcPQ 0xf90e323db1bc037fec7b5c0c218f2531b3dbd77d, Hooke 0x067dd786f9e3ba440b39ca680a62607aa09e5598
  https://shisangmoebie.github.io/ArcPQ/ https://shisangmoebie.github.io/SambPQ/

## Live X Layer mainnet proof (2027-01-02)
- Contract: 0xDE6425B6695fc5B845c21F51283Fe38907a59221 https://www.oklink.com/xlayer/address/0xDE6425B6695fc5B845c21F51283Fe38907a59221
- Deploy: https://www.oklink.com/xlayer/tx/0xb1e3fd83eaa71fe5d011b33d8e434db4e7329d1ee3fce2521ad620ab26dbd3f6
- Register: https://www.oklink.com/xlayer/tx/0x53532f37087bb5a9ecd6d75bd6527ed6839407b1b1c0f37f1796a17bb0d08e2b
- Attest: https://www.oklink.com/xlayer/tx/0xc6eef9754b4b9bff7c62a1de5efc389bb44379888f9a959ffbf207e6afb6b327
- Doorway: https://shisangmoebie.github.io/XLayerPQ/
- Wallet: 0x14856e143198dcff8ea08f7e7c453c33f154771b (OKX Agentic, zero-gas sponsored)
- Tests: ML-DSA-65 verify true / tampered false, local deploy/register/attest/rotate/revoke ALL PASS.
- Honest scope: ECDSA onchain, PQ sig verified offchain + hash anchored. No NFT/SBT, no custody.
