"""
FitStake Smart Contract Deployment Script
Deploys both stake_contract and reward_pool to Algorand Testnet
"""

import os
from pathlib import Path
from dotenv import load_dotenv

from algosdk.v2client import algod
from algosdk import account, mnemonic
from pyteal import compileTeal, Mode

from stake_contract import stake_contract
from reward_pool import reward_pool_contract

# Load environment variables
load_dotenv()

# Algorand network configuration
ALGORAND_NODE_URL = os.getenv("ALGORAND_NODE_URL", "https://testnet-api.algonode.cloud")
ALGORAND_INDEXER_URL = os.getenv("ALGORAND_INDEXER_URL", "https://testnet-idx.algonode.cloud")
ORACLE_MNEMONIC = os.getenv("ORACLE_MNEMONIC", "")

def get_algod_client():
    """Initialize Algorand client"""
    return algod.AlgodClient(
        algod_token="",
        algod_address=ALGORAND_NODE_URL
    )

def compile_contract(pyteal_program):
    """Compile PyTeal program to TEAL"""
    return compileTeal(pyteal_program, Mode.Application, version=8)

def deploy_contract(client, creator_account, approval_program, clear_program, app_name):
    """
    Deploy a smart contract to Algorand
    Returns the application ID
    """
    from algosdk import transaction
    
    creator_address = creator_account["address"]
    
    # Get the creator's account info to get the next valid round
    params = client.suggested_params()
    
    # Create application
    txn = transaction.ApplicationCreateTxn(
        sender=creator_address,
        index=0,
        on_complete=transaction.OnComplete.NoOpOC,
        approval_program=approval_program,
        clear_program=clear_program,
        foreign_apps=[],
        foreign_assets=[],
        accounts=[],
        app_args=[],
        sp=params,
    )
    
    # Sign transaction
    signed_txn = txn.sign(creator_account["private_key"])
    
    # Send transaction
    txid = client.send_transaction(signed_txn)
    
    # Wait for confirmation
    max_rounds = 1000
    current_round = params.first
    
    while current_round < max_rounds:
        try:
            confirmed_txn = client.pending_transaction_info(txid)
            if confirmed_txn.get("confirmed-round", 0) > 0:
                app_id = confirmed_txn["application-index"]
                print(f"✓ {app_name} deployed successfully!")
                print(f"  Application ID: {app_id}")
                print(f"  Transaction ID: {txid}")
                return app_id
        except Exception as e:
            pass
        
        current_round += 1
    
    return None

def get_creator_account():
    """Get creator account from mnemonic"""
    if not ORACLE_MNEMONIC:
        raise ValueError("ORACLE_MNEMONIC environment variable not set")
    
    private_key = mnemonic.to_private_key(ORACLE_MNEMONIC)
    address = account.address_from_private_key(private_key)
    
    return {
        "address": address,
        "private_key": private_key,
        "mnemonic": ORACLE_MNEMONIC
    }

def main():
    """Main deployment function"""
    print("=" * 60)
    print("FitStake Smart Contract Deployment")
    print("=" * 60)
    
    try:
        # Initialize client
        client = get_algod_client()
        
        # Get creator account
        creator = get_creator_account()
        print(f"\nDeploying from account: {creator['address']}")
        
        # Check network connectivity
        status = client.status()
        print(f"Connected to Algorand network")
        print(f"Latest round: {status['last-round']}")
        
        # Compile contracts
        print("\n" + "-" * 60)
        print("Compiling contracts...")
        print("-" * 60)
        
        stake_approval = compile_contract(stake_contract())
        stake_clear = compile_contract(Seq([Approve()]))  # Simple clear program
        
        reward_approval = compile_contract(reward_pool_contract())
        reward_clear = compile_contract(Seq([Approve()]))  # Simple clear program
        
        print("✓ Stake contract compiled")
        print("✓ Reward pool contract compiled")
        
        # Deploy contracts
        print("\n" + "-" * 60)
        print("Deploying contracts...")
        print("-" * 60)
        
        # Deploy reward pool first (since stake contract will reference it)
        print("\n1. Deploying Reward Pool Contract...")
        reward_pool_app_id = deploy_contract(
            client,
            creator,
            reward_approval,
            reward_clear,
            "Reward Pool Contract"
        )
        
        if not reward_pool_app_id:
            print("✗ Failed to deploy reward pool contract")
            return
        
        # Deploy stake contract
        print("\n2. Deploying Stake Contract...")
        stake_app_id = deploy_contract(
            client,
            creator,
            stake_approval,
            stake_clear,
            "Stake Contract"
        )
        
        if not stake_app_id:
            print("✗ Failed to deploy stake contract")
            return
        
        # Summary
        print("\n" + "=" * 60)
        print("Deployment Summary")
        print("=" * 60)
        print(f"Reward Pool App ID: {reward_pool_app_id}")
        print(f"Stake Contract App ID: {stake_app_id}")
        print("\nNext steps:")
        print(f"1. Set the reward pool app ID in the stake contract")
        print(f"2. Set the stake contract app ID in the reward pool")
        print(f"3. Update .env with these app IDs")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Deployment failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
