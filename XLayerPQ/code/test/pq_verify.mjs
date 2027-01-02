// Real ML-DSA-65 (FIPS 204) sign/verify via @noble/post-quantum (existing workspace dep, read-only import)
import { ml_dsa65 } from '/home/hatch/workspace/samb-genlayer/node_modules/@noble/post-quantum/esm/ml-dsa.js';
import { createHash } from 'node:crypto';
const msg = new TextEncoder().encode('XLayerPQShield hybrid attestation: samb xlayer pq entry 2027-01-02');
import { randomBytes } from 'node:crypto';
const keys = ml_dsa65.keygen(randomBytes(32));
const sig = ml_dsa65.sign(keys.secretKey, msg);
const ok = ml_dsa65.verify(keys.publicKey, msg, sig);
const tampered = ml_dsa65.verify(keys.publicKey, new TextEncoder().encode('tampered'), sig);
const sha = b => '0x' + createHash('sha256').update(b).digest('hex');
console.log(JSON.stringify({alg:'ML-DSA-65',pubKeyLen:keys.publicKey.length,sigLen:sig.length,verify:ok,tamperedVerify:tampered,pubKeySha256:sha(keys.publicKey),sigSha256:sha(sig)}));
if (!ok || tampered) process.exit(1);
