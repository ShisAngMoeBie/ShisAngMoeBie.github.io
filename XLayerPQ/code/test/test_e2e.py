#!/usr/bin/env python3
"""E2E local test: compile, deploy (eth-tester), register, attest valid/invalid, rotate, revoke.
Also read-only X Layer mainnet gas estimate via public RPC eth_estimateGas + gasPrice (no tx sent)."""
import json, subprocess, sys, urllib.request
from pathlib import Path
from web3 import Web3
from web3.providers.eth_tester import EthereumTesterProvider
from eth_account import Account
from eth_account.messages import encode_defunct
import solcx

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT/"contracts/XLayerPQShield.sol").read_text()
try: solcx.set_solc_version("0.8.24")
except Exception: solcx.install_solc("0.8.24"); solcx.set_solc_version("0.8.24")
compiled = solcx.compile_source(src, output_values=["abi","bin"], solc_version="0.8.24")
k = [x for x in compiled if x.endswith("XLayerPQShield")][0]
abi, bytecode = compiled[k]["abi"], compiled[k]["bin"]
print(f"compile ok bytecode_bytes={len(bytecode)//2}")

# real ML-DSA-65 offchain proof
pq = json.loads(subprocess.check_output(["node", str(ROOT/"test/pq_verify.mjs")], text=True))
print("pq", pq); assert pq["verify"] and not pq["tamperedVerify"]

w3 = Web3(EthereumTesterProvider())
acct = Account.create()
w3.eth.default_account = w3.eth.accounts[0]
C = w3.eth.contract(abi=abi, bytecode=bytecode)
tx = C.constructor().transact(); rcpt = w3.eth.wait_for_transaction_receipt(tx)
c = w3.eth.contract(address=rcpt.contractAddress, abi=abi)
print(f"deploy local {rcpt.contractAddress} gasUsed={rcpt.gasUsed} status={rcpt.status}")
assert rcpt.status == 1


def send(fn):
    tx=fn.build_transaction({"from":acct.address,"nonce":w3.eth.get_transaction_count(acct.address),"gas":500000,"gasPrice":w3.eth.gas_price,"chainId":w3.eth.chain_id})
    signed=Account.sign_transaction(tx, acct.key)
    return w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))
pq_hash = Web3.keccak(text=pq["pubKeySha256"])
sig_hash = Web3.keccak(text=pq["sigSha256"])
# register from tester account0, attest with its classical sig: use eth-tester account key unknown,
# so register a known acct by funding it
w3.eth.send_transaction({"from": w3.eth.accounts[0], "to": acct.address, "value": Web3.to_wei(1,"ether")})
r = send(c.functions.register(0, pq_hash))
print("register gas", r.gasUsed, "status", r.status); assert r.status==1
rec = c.functions.lookup(acct.address).call(); print("record", rec); assert rec[2]==pq_hash and rec[7] and not rec[8]

msg_hash = Web3.keccak(text="XLayerPQShield hybrid attestation: samb xlayer pq entry 2027-01-02")
signed = Account.sign_message(encode_defunct(hexstr=msg_hash.hex()), acct.key)
# contract ecrecover over raw messageHash: sign hash directly
from eth_keys import keys as ethkeys
sig = ethkeys.PrivateKey(acct.key).sign_msg_hash(msg_hash)
valid = c.functions.attestHybrid(acct.address, msg_hash, sig.v+27, sig.r.to_bytes(32,'big'), sig.s.to_bytes(32,'big'), pq_hash, sig_hash).call()
print("attest valid (call)", valid); assert valid
r = send(c.functions.attestHybrid(acct.address, msg_hash, sig.v+27, sig.r.to_bytes(32,'big'), sig.s.to_bytes(32,'big'), pq_hash, sig_hash))
print("attest tx gas", r.gasUsed); assert r.status==1
bad = c.functions.attestHybrid(acct.address, msg_hash, sig.v+27, sig.r.to_bytes(32,'big'), sig.s.to_bytes(32,'big'), Web3.keccak(text="wrong"), sig_hash).call()
print("attest wrong pq hash", bad); assert not bad
new_hash = Web3.keccak(text="rotated-pq-key")
r = send(c.functions.rotate(1, new_hash)); assert r.status==1
print("rotate gas", r.gasUsed)
r = send(c.functions.revoke()); assert r.status==1
print("revoke gas", r.gasUsed, "count", c.functions.registrantCount().call())
after = c.functions.attestHybrid(acct.address, msg_hash, sig.v+27, sig.r.to_bytes(32,'big'), sig.s.to_bytes(32,'big'), new_hash, sig_hash).call()
print("attest after revoke", after); assert not after

# Read-only X Layer mainnet estimate (chain 196): eth_estimateGas deploy + gasPrice, NO tx
def rpc(method, params):
    req = urllib.request.Request("https://rpc.xlayer.tech", data=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(), headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())
try:
    chain = rpc("eth_chainId", []); gp = rpc("eth_gasPrice", [])
    est = rpc("eth_estimateGas", [{"from":"0x2b6AD79Ee4B2c6158Eed275E0B7eb4FfD3884aF7","data":"0x"+bytecode}])
    print("xlayer chain", chain, "gasPrice", gp, "deployEstimate", est)
    gas = int(est["result"],16); price = int(gp["result"],16)
    print(f"XLAYER_ESTIMATE gas={gas} gasPriceWei={price} costOKB={gas*price/1e18:.8f}")
    (ROOT/"gas-estimate.json").write_text(json.dumps({"chainId":int(chain["result"],16),"deployGas":gas,"gasPriceWei":price,"costOKB":gas*price/1e18,"rpc":"https://rpc.xlayer.tech","note":"read-only eth_estimateGas, no tx sent"},indent=2))
except Exception as e:
    print("xlayer estimate failed", repr(e))
print("ALL TESTS PASS")
