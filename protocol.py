import xrpl
import os
import json
from datetime import datetime
from os import urandom
from cryptoconditions import PreimageSha256
import math
from random import choice

nft_to_escrow = {}  # This dictionary will map NFT IDs to their escrow details
burn_address = "rrrrrrrrrrrrrrrrrrrrrhoLvTp"


def get_account_nfts(client, account_address: str) -> list:
    """ Get the NFTs owned by an account """
    request = xrpl.models.requests.AccountNFTs(account=account_address)
    response = client.request(request)
    return response.result.get("account_nfts", [])


def create_nft(client, minter_seed: str, uri: str, flags: int = 8, transfer_fee: str = "1000", taxon: str = "0") -> dict:
    """ Create an NFT with the given parameters and return the NFT ID """
    minter_wallet = xrpl.wallet.Wallet.from_seed(minter_seed)
    # Define the mint transaction
    mint_transaction = xrpl.models.transactions.NFTokenMint(
        account=minter_wallet.address,
        uri=xrpl.utils.str_to_hex(uri),
        flags=int(flags),
        transfer_fee=int(transfer_fee),
        nftoken_taxon=int(taxon)
    )
    # Submit the transaction and get results
    try:
        xrpl.transaction.submit_and_wait(mint_transaction, client, minter_wallet)
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        raise e
    # Get the NFT ID and return it
    nfts = get_account_nfts(client, minter_wallet.address)
    assert len(nfts) > 0 and isinstance(nfts, list)
    nft = nfts.pop()
    return nft


def send_nft(client, owner_seed: str, nft_id: str, buyer_address: str = "", expiration_seconds: int = None, amount: str = "0") -> str:
    """ Send an NFT to the buyer and return the offer ID """
    import datetime
    owner_wallet = xrpl.wallet.Wallet.from_seed(owner_seed)
    expiration_date = datetime.datetime.now() + datetime.timedelta(seconds=expiration_seconds) if expiration_seconds is not None else None
    # Define the sell offer
    sell_offer = xrpl.models.transactions.NFTokenCreateOffer(
        account=owner_wallet.address,
        nftoken_id=nft_id,
        amount=amount,
        destination=buyer_address if buyer_address != '' else None,
        expiration=None if expiration_date is None else xrpl.utils.datetime_to_ripple_time(expiration_date),
        flags=1
    )
    # Submit the transaction and report the results
    try:
        response = xrpl.transaction.submit_and_wait(sell_offer, client, owner_wallet)
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        raise e
    # Get the offer ID and return it
    offer_id = response.result['meta']['offer_id']
    return offer_id

def get_nft(client, buyer_seed: str, nft_id: str, offer_id: str) -> bool:
    """ User/Buyer accepts the NFT offer and checks if the NFT is in their account """
    buyer_wallet = xrpl.wallet.Wallet.from_seed(buyer_seed)
    # Define the accept offer transaction
    accept_offer = xrpl.models.transactions.NFTokenAcceptOffer(
       account=buyer_wallet.classic_address,
       nftoken_sell_offer=offer_id
    )
    # Submit the transaction and report the results
    try:
        xrpl.transaction.submit_and_wait(accept_offer, client, buyer_wallet)
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        raise e
    # Check if the NFT is in the buyer's account
    nfts = get_account_nfts(client, buyer_wallet.address)
    assert len(nfts) > 0 and isinstance(nfts, list)
    for nft in nfts:
        if nft["NFTokenID"] == nft_id:
            return True
    return False

def get_xrp_balance(client, address: str) -> float:
    """ Get the XRP balance of an account """
    req = xrpl.models.requests.AccountInfo(
        account=address,
        ledger_index="validated"
    )

    response = client.request(req)

    # Balance comes in drops (string), convert to XRP float
    drops = int(response.result["account_data"]["Balance"])
    xrp = drops / 1_000_000

    return xrp

def generate_condition():
    randy = urandom(32)
    fulfillment = PreimageSha256(preimage=randy)
    return (fulfillment.condition_binary.hex().upper(),
            fulfillment.serialize_binary().hex().upper())

def add_seconds(numOfSeconds: int) -> int:
    new_date = datetime.now()
    if new_date != '':
        new_date = xrpl.utils.datetime_to_ripple_time(new_date)
        new_date = new_date + int(numOfSeconds)
    return new_date


def create_conditional_escrow(client, seed: str, amount: str, destination: str, cancel: int, condition: str) -> dict:
    wallet=xrpl.wallet.Wallet.from_seed(seed)
    cancel_date = add_seconds(cancel)

    escrow_tx=xrpl.models.transactions.EscrowCreate(
        account=wallet.address,
        amount=amount,
        destination=destination,
        cancel_after=cancel_date,
        condition=condition
    ) 
    # Submit the transaction and report the results
    reply=""
    try:
        response=xrpl.transaction.submit_and_wait(escrow_tx,client,wallet)
        reply=response.result
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        reply=f"Submit failed: {e}"
    return reply

def finish_conditional_escrow(client, seed: str, owner: str, sequence: int, condition: str, fulfillment: str) -> dict:
    wallet=xrpl.wallet.Wallet.from_seed(seed)
    finish_tx=xrpl.models.transactions.EscrowFinish(
        account=wallet.address,
        owner=owner,
        offer_sequence=int(sequence),
        condition=condition,
        fulfillment=fulfillment
    )
    # Submit the transaction and report the results
    reply=""
    try:
        response=xrpl.transaction.submit_and_wait(finish_tx,client,wallet)
        reply=response.result
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        reply=f"Submit failed: {e}"
    return reply

def parameters_for_character_nft(amount):
    return int((0.2361)*math.log10(int(amount)-2999999) + 1)

# This function mints a character NFT and sends it to the user
def mint_character(client, dev_seed: str, user_seed: str, amount: str) -> dict:
    """ Mint a character NFT with the given parameters and return the NFT ID """
    multiplier = parameters_for_character_nft(amount)
    uri = {
            "type": "Warrior",
            "name": choice(["Antonio", "Giovanni", "Pasquale"]),
            "stats": {
               "Strength": int.from_bytes(urandom(1), 'little')*multiplier,
               "Intelligence": (int.from_bytes(urandom(1), 'little')%10)*multiplier,
               "Agility": (int.from_bytes(urandom(1), 'little')%50)*multiplier,
               "Vitality": int.from_bytes(urandom(1), 'little')*multiplier
            },
            "image": "obj/eroe.png" # This should be an URL to an actual image
           }
    uri = json.dumps(uri)
    nft = create_nft(client, dev_seed, uri)

    offer_id = send_nft(client, dev_seed, nft["NFTokenID"], xrpl.wallet.Wallet.from_seed(user_seed).address)

    if not get_nft(client, user_seed, nft["NFTokenID"], offer_id):
        raise ValueError("NFT not received by the guest")
    # Send the NFT to the minter
    return nft

def give_character_to_user(client, dev_seed: str, user_seed: str, amount_to_escrow: str) -> dict:
    """ Mint a character NFT by escrowing an amount of XRP and return the NFT ID """
    condition, fulfillment = generate_condition()

    if (int(amount_to_escrow) < 3000000 or int(amount_to_escrow) > 300000000):
        raise ValueError(f"The value {amount_to_escrow} is out of range")

    escrow_result = create_conditional_escrow(
        client,
        user_seed,
        amount_to_escrow, # escrow at least 3 XRP approximately 10 USD to play the game
        xrpl.wallet.Wallet.from_seed(user_seed).address,
        3000000000, # big number to avoid cancelling the escrow
        condition
    )

    nft = mint_character(client, dev_seed, user_seed, amount_to_escrow)
    nft_to_escrow[nft["NFTokenID"]] = { 
        "sequence": escrow_result["tx_json"]["Sequence"],
        "amount": escrow_result["tx_json"]["Amount"],
        "condition": condition,
        "fulfillment": fulfillment
    }
    # Return the escrow sequence and amount
    return nft

def burn_character(client, seed: str, nftoken_id: str) -> dict:
    """ burn character NFT with the given NFT ID """
    # Get the client
    owner_wallet = xrpl.wallet.Wallet.from_seed(seed)
    burn_tx = xrpl.models.transactions.NFTokenBurn(
        account=owner_wallet.address,
        nftoken_id=nftoken_id    
    )
    # Submit the transaction and get results
    reply = ""
    try:
        response = xrpl.transaction.submit_and_wait(burn_tx, client, owner_wallet)
        reply = response.result
    except xrpl.transaction.XRPLReliableSubmissionException as e:
        reply = f"Submit failed: {e}"
    return reply

def send_xrp(client, seed: str, amount: str, destination: str) -> dict:
    """ send xrp to destination address"""
    sending_wallet = xrpl.wallet.Wallet.from_seed(seed)
    payment = xrpl.models.transactions.Payment(
        account=sending_wallet.address,
        amount=xrpl.utils.xrp_to_drops(int(amount)),
        destination=destination,
    )
    try:	
        response = xrpl.transaction.submit_and_wait(payment, client, sending_wallet)	
    except xrpl.transaction.XRPLReliableSubmissionException as e:	
        response = f"Submit failed: {e}"

    return response

def send_xrp_to_burn(client, seed: str, amount: str) -> dict:
    """ send xrp to burn address"""
    return send_xrp(client, seed, amount, burn_address)

def release_escrow_if_character_is_burned(client, dev_seed: str, owner_seed: str, nft_target_id: str) -> bool:
    """ Release the escrow if the character NFT has been burned """
    owner_wallet = xrpl.wallet.Wallet.from_seed(owner_seed)
    nfts = get_account_nfts(client, owner_wallet.address)
    burned = True
    for nft in nfts:
        if nft["NFTokenID"] == nft_target_id:
            burned = False
            break
    if burned:
        # Send 0.3 XRP to the burn address
        send_xrp_to_burn(client, owner_seed, nft_to_escrow[nft_target_id]["amount"])[:-1]
        finish_conditional_escrow(client, dev_seed, owner_wallet.address, nft_to_escrow[nft_target_id]["sequence"], nft_to_escrow[nft_target_id]["condition"], nft_to_escrow[nft_target_id]["fulfillment"])
        return True
    else:
        return False
    


if __name__ == "__main__":
    from utils import create_testnet_wallet
    # Initialize wallets

    testnet_url = "https://s.devnet.rippletest.net:51234/"
    client = xrpl.clients.JsonRpcClient(testnet_url)

    user_wallet = create_testnet_wallet(client)
    dev_wallet = create_testnet_wallet(client)
    

    print("--- Before minting ---")
    print("User Wallet NFTs:", get_account_nfts(client, user_wallet.address))
    print("Dev Wallet NFTs:", get_account_nfts(client, dev_wallet.address))
    print("XRP Balance:", get_xrp_balance(client, user_wallet.address))
    print("Dev XRP Balance:", get_xrp_balance(client, dev_wallet.address))

    # Mint character and escrow
    minted = give_character_to_user(client, dev_wallet.seed, user_wallet.seed)

    print("Minted NFT is:\n\n", minted)

    minted_id = minted["NFTokenID"]

    print("\n\n--- After minting ---")
    print("User Wallet NFTs:", get_account_nfts(client, user_wallet.address))
    print("Dev Wallet NFTs:", get_account_nfts(client, dev_wallet.address))
    print("XRP Balance:", get_xrp_balance(client, user_wallet.address))
    print("Dev XRP Balance:", get_xrp_balance(client, dev_wallet.address))

    burn_character(client, user_wallet.seed, minted_id)
    release_escrow_if_character_is_burned(client, dev_wallet.seed, user_wallet.seed, minted_id)


    print("\n\n--- After burn ---")
    print("User Wallet NFTs:", get_account_nfts(client, user_wallet.address))
    print("Dev Wallet NFTs:", get_account_nfts(client, dev_wallet.address))
    print("User Wallet Balance:", get_xrp_balance(client, user_wallet.address))
    print("Dev Wallet Balance:", get_xrp_balance(client, dev_wallet.address))
