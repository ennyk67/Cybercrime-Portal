import json
import os
from web3 import Web3

def get_web3():
    w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
    return w3

def get_contract():
    try:
        w3 = get_web3()
        abi_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'artifacts', 'contracts', 'EvidenceRegistry.sol', 'EvidenceRegistry.json'
        )
        with open(abi_path) as f:
            artifact = json.load(f)
        abi = artifact['abi']
        address_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'blockchain', 'contract_address.txt'
        )
        with open(address_path) as f:
            address = f.read().strip()
        contract = w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)
        return w3, contract
    except Exception as e:
        print(f"Contract load error: {e}")
        return None, None

def store_evidence_on_chain(file_hash, filename, complaint_id):
    try:
        w3, contract = get_contract()
        if not w3 or not contract:
            return None
        if not w3.is_connected():
            return None
        account = w3.eth.accounts[0]
        tx_hash = contract.functions.storeEvidence(
            file_hash, filename, complaint_id
        ).transact({'from': account})
        w3.eth.wait_for_transaction_receipt(tx_hash)
        return tx_hash.hex()
    except Exception as e:
        print(f"Blockchain store error: {e}")
        return None

def verify_evidence(file_hash):
    try:
        w3, contract = get_contract()
        if not w3 or not contract:
            return False
        return contract.functions.evidenceExists(file_hash).call()
    except Exception as e:
        print(f"Blockchain verify error: {e}")
        return False