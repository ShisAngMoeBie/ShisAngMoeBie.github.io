// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title XLayerPQShield — post-quantum key commitment + hybrid attestation registry for X Layer
/// @notice New development for X Layer x Pump.fun Post-Quantum Ecosystem Hackathon (Jan 2027),
/// reusing Samb ArcPQ/SambPQ proof work. Honest scope: classical ECDSA is verified onchain
/// via ecrecover; the post-quantum public key (ML-DSA-65 / SLH-DSA) is hash-committed onchain
/// and its signature is verified offchain by the companion verifier (see web/ + test/),
/// because X Layer mainnet PQ precompiles/SDK verification are not yet publicly documented
/// for arbitrary contracts. No NFT/SBT minting. No funds custody.
contract XLayerPQShield {
    enum PQAlg { ML_DSA_65, SLH_DSA_SHA2_128S, SLH_DSA_SHAKE_128S }
    struct Record {
        address classical;
        PQAlg alg;
        bytes32 pqPubKeyHash;   // keccak256(pq public key bytes)
        bytes32 pqSigHash;      // keccak256(last verified-offchain PQ signature), 0 if none
        uint64 registeredAt;
        uint64 rotatedAt;
        uint32 attestations;
        bool exists;
        bool revoked;
    }
    mapping(address => Record) public records;
    address[] public registrants;

    event Registered(address indexed classical, PQAlg alg, bytes32 pqPubKeyHash);
    event Rotated(address indexed classical, PQAlg alg, bytes32 oldHash, bytes32 newHash);
    event Revoked(address indexed classical);
    event HybridAttested(address indexed classical, bytes32 messageHash, bytes32 pqSigHash, bool valid);

    function register(PQAlg alg, bytes32 pqPubKeyHash) external {
        require(pqPubKeyHash != bytes32(0), "empty pq hash");
        Record storage r = records[msg.sender];
        if (!r.exists) { registrants.push(msg.sender); r.registeredAt = uint64(block.timestamp); }
        r.classical = msg.sender; r.alg = alg; r.pqPubKeyHash = pqPubKeyHash;
        r.exists = true; r.revoked = false;
        emit Registered(msg.sender, alg, pqPubKeyHash);
    }

    function rotate(PQAlg alg, bytes32 newPqPubKeyHash) external {
        Record storage r = records[msg.sender];
        require(r.exists && !r.revoked, "no active record");
        require(newPqPubKeyHash != bytes32(0) && newPqPubKeyHash != r.pqPubKeyHash, "bad new hash");
        bytes32 old = r.pqPubKeyHash;
        r.alg = alg; r.pqPubKeyHash = newPqPubKeyHash; r.pqSigHash = bytes32(0);
        r.rotatedAt = uint64(block.timestamp);
        emit Rotated(msg.sender, alg, old, newPqPubKeyHash);
    }

    function revoke() external {
        Record storage r = records[msg.sender];
        require(r.exists && !r.revoked, "no active record");
        r.revoked = true;
        emit Revoked(msg.sender);
    }

    function lookup(address classical) external view returns (Record memory) { return records[classical]; }
    function registrantCount() external view returns (uint256) { return registrants.length; }

    /// Hybrid attestation: classical signature over messageHash must recover to the
    /// registered address AND the supplied PQ pubkey hash must match the commitment.
    /// pqSigHash commits the offchain-verified PQ signature for auditability.
    function attestHybrid(address classical, bytes32 messageHash, uint8 v, bytes32 r_, bytes32 s,
                          bytes32 pqPubKeyHash, bytes32 pqSigHash) external returns (bool) {
        Record storage rec = records[classical];
        bool valid = rec.exists && !rec.revoked
            && rec.pqPubKeyHash == pqPubKeyHash
            && pqSigHash != bytes32(0)
            && ecrecover(messageHash, v, r_, s) == classical;
        if (valid) { rec.pqSigHash = pqSigHash; rec.attestations += 1; }
        emit HybridAttested(classical, messageHash, pqSigHash, valid);
        return valid;
    }
}
