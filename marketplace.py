# marketplace.py
from xrpl.clients import JsonRpcClient
from xrpl.wallet import Wallet, generate_faucet_wallet
from xrpl.models.requests import (
    AccountNFTs, AccountOffers, NFTBuyOffers, 
    NFTSellOffers, AccountInfo
)
from xrpl.models.transactions import (
    NFTokenCreateOffer, NFTokenAcceptOffer, 
    NFTokenCancelOffer, NFTokenMint
)
from xrpl.transaction import submit_and_wait, autofill_and_sign
from xrpl.utils import xrp_to_drops, drops_to_xrp
import requests

from utils import create_testnet_wallet, get_account_info


class XRPLNFTMarketplace:
    def __init__(self, network_url):
        self.client = JsonRpcClient(network_url)
        self.network_url = network_url
    
    # Account functions
    def get_account_nfts(self, address: str):
        """Get all NFTs owned by an account"""
        request = AccountNFTs(account=address, ledger_index="validated")
        try:
            response = self.client.request(request)
            return response.result.get('account_nfts', [])
        except Exception as e:
            print(f"Error fetching NFTs: {e}")
            return []
    
    # NFT Marketplace functions

    def mint_nft(self, wallet: Wallet, metadata_uri: str, flags: int = 8):
        """Mint a new NFT"""
        nft_mint_tx = NFTokenMint(
            account=wallet.classic_address,
            uri=metadata_uri.encode().hex(),
            flags=flags,  # 8 = tfTransferable
            transfer_fee=500,  # 5% transfer fee for creator
            nftoken_taxon=0  # Taxon for grouping NFTs
        )
        
        response = submit_and_wait(nft_mint_tx, self.client, wallet)
        
        return response
    
    def get_nft_metadata_from_uri(self, metadata_uri: str):
        """Fetch NFT metadata from URI"""
        try:
            if metadata_uri.startswith('http'):
                response = requests.get(metadata_uri)
                return response.json()
            else:
                # Handle IPFS or other URI schemes
                return {'uri': metadata_uri}
        except:
            return {'uri': metadata_uri}
    
    def create_sell_offer(self, wallet: Wallet, token_id: str, price_xrp: float):
        """Create a sell offer for an NFT"""
        price_drops = xrp_to_drops(price_xrp)
        
        sell_offer = NFTokenCreateOffer(
            account=wallet.classic_address,
            nftoken_id=token_id,
            amount=price_drops,
            flags=1  # Sell offer
        )
        
        response = submit_and_wait(sell_offer, self.client, wallet)
        return response
    
    def create_buy_offer(self, wallet: Wallet, token_id: str, owner_address: str, price_xrp: float):
        """Create a buy offer for an NFT.

        Important: for buy offers the transaction must include the `owner` field
        (the current owner of the NFT). `nftoken_id` is used for sell offers.
        """
        price_drops = xrp_to_drops(price_xrp)

        buy_offer = NFTokenCreateOffer(
            account=wallet.classic_address,
            nftoken_id=token_id,
            owner=owner_address,
            amount=price_drops,
            flags=0  # Buy offer
        )

        response = submit_and_wait(buy_offer, self.client, wallet)
        return response
    

    def accept_sell_offer(self, wallet: Wallet, sell_offer_index: str):
        """Accept a sell offer"""
        accept_offer = NFTokenAcceptOffer(
            account=wallet.classic_address,
            nftoken_sell_offer=sell_offer_index
        )

        # TODO : Eliminate duplication with accept_buy_offer
                
        response = submit_and_wait(accept_offer, self.client, wallet)
        return response
    
    def accept_buy_offer(self, wallet: Wallet, buy_offer_index: str):
        """Accept a buy offer"""
        accept_offer = NFTokenAcceptOffer(
            account=wallet.classic_address,
            nftoken_buy_offer=buy_offer_index
        )
        
        response = submit_and_wait(accept_offer, self.client, wallet)
        return response
    
    
    def cancel_offer(self, wallet: Wallet, offer_index: str):
        """Cancel an existing offer"""
        cancel_tx = NFTokenCancelOffer(
            account=wallet.classic_address,
            nftoken_offers=[offer_index]
        )
        
        response = submit_and_wait(cancel_tx, self.client, wallet)
        return response
    
    # Get offers
    
    def get_buy_offers(self, token_id: str):
        """Get all buy offers for an NFT"""
        request = NFTBuyOffers(nft_id=token_id)
        try:
            response = self.client.request(request)
            return response.result.get('offers', [])
        except Exception as e:
            print(f"Error fetching buy offers: {e}")
            return []
    
    def get_sell_offers(self, token_id: str):
        """Get all sell offers for an NFT"""
        request = NFTSellOffers(nft_id=token_id)
        try:
            response = self.client.request(request)
            return response.result.get('offers', [])
        except Exception as e:
            print(f"Error fetching sell offers: {e}")
            return []
    
    def get_all_nft_offers(self, token_id: str):
        """Get both sell and buy offers for a specific NFT"""
        sell_offers = self.get_sell_offers(token_id)
        buy_offers = self.get_buy_offers(token_id)
        
        return {
            'token_id': token_id,
            'sell_offers': sell_offers,
            'buy_offers': buy_offers,
            'total_offers': len(sell_offers) + len(buy_offers)
        }
    
    def get_offers_by_account(self, address: str):
        """Get all offers created by a specific account"""
        request = AccountOffers(account=address, ledger_index="validated")
        try:
            response = self.client.request(request)
            offers = response.result.get('offers', [])
            
            # Filter for NFT offers (they have nftoken_id field)
            nft_offers = []
            for offer in offers:
                if 'nftoken_id' in offer:
                    nft_offers.append(offer)
            
            return nft_offers
        except Exception as e:
            print(f"Error fetching account offers: {e}")
            return []

    


if __name__ == "__main__":
    testnet_url = "https://s.devnet.rippletest.net:51234/"
    marketplace = XRPLNFTMarketplace(testnet_url)

    k = 3
    wallets = [0 for i in range(k)]
    nfts = [0 for i in range(k)]
    for i in range(k):
        wallets[i] = create_testnet_wallet(marketplace.client)
        print(f"Wallet {i} Address: {wallets[i].classic_address}, Seed: {wallets[i].seed}")
        
        marketplace.mint_nft(wallets[i], f"https://example.com/nft{i}.json")
        nfts[i] = marketplace.get_account_nfts(wallets[i].classic_address)[0]


    print(
        marketplace.get_account_nfts(wallets[0].classic_address),
        marketplace.get_account_nfts(wallets[1].classic_address)
    )
    offer_0 = marketplace.create_sell_offer(wallets[0], nfts[0]["NFTokenID"], 10.0)    
    print(
        f"offer: {marketplace.get_sell_offers(nfts[0]['NFTokenID'])}"
    )
    accept_0 = marketplace.accept_sell_offer(wallets[1], offer_0.result['meta']['offer_id'])

    print(
        f"Wallet 0 has {len(marketplace.get_account_nfts(wallets[0].classic_address))} NFTS\n" 
        f"Wallet 1 has {len(marketplace.get_account_nfts(wallets[1].classic_address))} NFTS\n",
    )

    offer_1 = marketplace.create_sell_offer(wallets[1], nfts[0]["NFTokenID"], 15.0)
    
    # create a buy offer: pass buyer wallet, token id, current owner address, and price
    buy_1 = marketplace.create_buy_offer(wallets[0], nfts[0]["NFTokenID"], wallets[1].classic_address, 9.0)
    print(
        f"buy: {marketplace.get_buy_offers(nfts[0]['NFTokenID'])}"
    )     
    accept_1 = marketplace.accept_buy_offer(wallets[1], buy_1.result['meta']['offer_id'])
    print(
        f"Wallet 0 has {len(marketplace.get_account_nfts(wallets[0].classic_address))} NFTS\n" 
        f"Wallet 1 has {len(marketplace.get_account_nfts(wallets[1].classic_address))} NFTS\n",
    )

    buy_1 = marketplace.create_buy_offer(wallets[1], nfts[0]["NFTokenID"], wallets[0].classic_address, 9.0)
    print(
        f"buy: {marketplace.get_buy_offers(nfts[0]['NFTokenID'])}"
    )     
    accept_1 = marketplace.accept_buy_offer(wallets[0], buy_1.result['meta']['offer_id'])
    print(
        f"Wallet 0 has {len(marketplace.get_account_nfts(wallets[0].classic_address))} NFTS\n" 
        f"Wallet 1 has {len(marketplace.get_account_nfts(wallets[1].classic_address))} NFTS\n",
    )

    
    accept_2 = marketplace.accept_sell_offer(wallets[2], offer_1.result['meta']['offer_id'])

    print(
        f"Wallet 0 has {len(marketplace.get_account_nfts(wallets[0].classic_address))} NFTS\n" 
        f"Wallet 1 has {len(marketplace.get_account_nfts(wallets[1].classic_address))} NFTS\n",
        f"Wallet 2 has {len(marketplace.get_account_nfts(wallets[2].classic_address))} NFTS\n",
    )
