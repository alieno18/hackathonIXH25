# Dungeon Ledger - Rogue-like Game on XRPL (Hackathon Project)

🏆 **3rd Place Winner** at Italian XRPL Hackathon 2025 (Prize: 500€)  

Dungeon Ledger is a proof-of-concept rogue-like game with sustainable play-to-earn mechanics built on the XRP Ledger during the Italian XRPL Hackathon 2025. Developed by the University of Trento team, where I served as Team Leader, this project demonstrates how XRPL's native features like NFTs, escrow and digital signatures can be used for true asset ownership and decentralized gaming economies.

## Problem Statement

In a nutshell, play-to-earn games fail because they prioritize short-term rewards over actual gameplay, leading to inflationary economies and eventual player drop-off. Therefore, the goal of the project is to create a game that is genuinely fun to play while allowing players to truly own their characters and items through NFTs, implementing a sustainable play-to-earn model that avoids the pitfalls of traditional P2E games i.e. layer 2 tokens with no real value, over-inflation, etc.

- See **`Dungeon Ledger.pdf`** for the original hackathon presentation.


## Features

- **Engaging Rogue-like Gameplay**: Pygame-based dungeon crawler with combat mechanics
- **True Asset Ownership**: Characters and items represented as XRPL NFTs
- **Decentralized Marketplace**: Buy, sell, and trade in-game items on XRPL
- **Sustainable P2E Model**: Balanced economy that rewards players time investment without inflation
- **Secure XRPL Integration**: All transactions secured by XRPL's native cryptography and features, no third-party smart contracts
- **Character Progression**: Level up characters and acquire better equipment, which are all NFTs

## Prerequisites

- Python 3.7+
- Pygame for game graphics and input handling
- Basic understanding of XRPL and blockchain concepts
- XRPL Testnet/Devnet account (there are hardcoded credentials in the demo for the sake of simplicity)

## Components

- **game.py**: Main game demo and client-side logic.
  - Game class manages the game state, player movement, and combat mechanics
  - Handles pygame-based rendering and user input
  - XRPL integration for asset ownership

- **marketplace.py**: XRPL NFT marketplace logic for in-game assets.
  - XRPLNFTMarketplace class handles NFT operations (mint, buy, sell, transfer)
  - Manages marketplace listings and offers for game items
  - Implements secure transaction handling and validation

- **protocol.py**: Holds the relationship between game entities and XRPL interaction layer.
  - Manages XRPL account operations and NFT creation
  - Handles NFT operations (nft mint, nft send, query nft held by account, nft accept offer)
  - Implements game-specific protocols like character assignment and escrow systems

- **utils.py**: Utility functions for XRPL integration and authentication.
  - Provides wallet creation and account management functions
  - Implements cryptographic signing for authentication
  - Handles ledger time retrieval and account information queries

- **marketplace/interaction.py**: Advanced marketplace interaction utilities.
  - Handles batch operations and advanced NFT management
  - Provides helper functions for marketplace UI integration


## Demo

- **`game.py`**: runs an interactive demo with menu and gameplay to showcase:
  - Wallet Connection
  - NFT Character minting
  - Minimal PoC of game experience and combat mechanics
  - Marketplace integration for item trading
  - Play-to-earn mechanics with sustainable economy

## Configuration and Dependencies

- **Environment variables**: In the demo these are hardcoded for simplicity, in a production environment seed and other sensitive data should be stored in environment variables.


## Acknowledgments

- University of Trento team
- Organizers:
  - XRPL Commons
  - De Componendis Cifris
  - Roma Tre University

## Note

This is a hackathon project created within 17 hours marathon for the competition, and is intended for demonstration purposes only. It has not undergone security audits and should not be used in production environments without significant security review and refactoring.
