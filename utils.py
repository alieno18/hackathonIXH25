from xrpl.clients import JsonRpcClient
from xrpl.wallet import Wallet, generate_faucet_wallet
from xrpl.models.requests import (
    AccountInfo, ServerInfo
)
from xrpl.core.keypairs import sign
import json


def create_testnet_wallet(client: JsonRpcClient) -> Wallet:
    """Create a testnet wallet with faucet funding"""
    return generate_faucet_wallet(client)

def get_account_info(client: JsonRpcClient, address: str):
    """Get account information"""
    request = AccountInfo(account=address, ledger_index="validated")
    response = client.request(request)
    return response.result


def get_ledger_time(client: JsonRpcClient) -> str:
    """ Get the last ledger time """
    response = client.request(ServerInfo())
    ledger_time = response.result["info"]["time"]
    return ledger_time


def authenticate(user_wallet: Wallet, client: JsonRpcClient, service_id: str) -> dict:
    """ Sign the current last block timestamp to prove the knowledge of the private key """
    timestamp = get_ledger_time(client)
    message = {
        "timestamp": timestamp,
        "service_id": service_id
    }
    message = json.dumps(message).encode().hex()
    signature = sign(message, user_wallet.private_key)
    return {
        "message": message, 
        "signature": signature, 
        "public_key": user_wallet.public_key
    }