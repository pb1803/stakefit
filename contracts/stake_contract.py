"""
FitStake Stake Contract - Algorand Stateful Smart Contract
Manages user fitness challenges, staking, verification, and rewards
"""

from pyteal import *

# Global State Keys
GLOBAL_ORACLE_ADDRESS = Bytes("oracle")
GLOBAL_REWARD_POOL_APP_ID = Bytes("reward_pool")

# Local State Keys (per user)
LOCAL_STAKE_AMOUNT = Bytes("stake_amt")
LOCAL_TASK_TYPE = Bytes("task_type")
LOCAL_DEADLINE = Bytes("deadline")
LOCAL_STATUS = Bytes("status")
LOCAL_CHALLENGE_TYPE = Bytes("challenge_type")
LOCAL_GROUP_ID = Bytes("group_id")

# Status values
STATUS_PENDING = Bytes("pending")
STATUS_COMPLETED = Bytes("completed")
STATUS_FAILED = Bytes("failed")


def stake_contract():
    """
    Main stake contract for FitStake fitness challenges
    """
    
    # Method: create_app
    create_app = Seq([
        # Initialize global state
        App.globalPut(GLOBAL_ORACLE_ADDRESS, Txn.sender()),
        App.globalPut(GLOBAL_REWARD_POOL_APP_ID, Uint64(0)),
        Approve(),
    ])
    
    # Method: set_reward_pool
    set_reward_pool = Seq([
        Assert(Txn.sender() == App.globalGet(GLOBAL_ORACLE_ADDRESS)),
        App.globalPut(GLOBAL_REWARD_POOL_APP_ID, Btoi(Arg(0))),
        Approve(),
    ])
    
    # Method: create_stake
    # Args: task_type (bytes), deadline (uint), challenge_type (bytes), group_id (bytes)
    create_stake = Seq([
        # User must opt-in first
        Assert(Txn.sender() == Global.creator()),
        
        # Store local state
        App.localPut(Txn.sender(), LOCAL_TASK_TYPE, Arg(0)),
        App.localPut(Txn.sender(), LOCAL_DEADLINE, Btoi(Arg(1))),
        App.localPut(Txn.sender(), LOCAL_CHALLENGE_TYPE, Arg(2)),
        App.localPut(Txn.sender(), LOCAL_GROUP_ID, Arg(3)),
        App.localPut(Txn.sender(), LOCAL_STATUS, STATUS_PENDING),
        
        # Get payment amount from payment transaction
        Assert(Txn.group_index() > Uint64(0)),
        App.localPut(
            Txn.sender(),
            LOCAL_STAKE_AMOUNT,
            Gtxn[Txn.group_index() - Uint64(1)].amount()
        ),
        
        Approve(),
    ])
    
    # Method: verify_completion
    # Args: user_address (address)
    verify_completion = Seq([
        Assert(Txn.sender() == App.globalGet(GLOBAL_ORACLE_ADDRESS)),
        App.localPut(Arg(0), LOCAL_STATUS, STATUS_COMPLETED),
        Approve(),
    ])
    
    # Method: slash_stake
    # Args: user_address (address)
    slash_stake = Seq([
        Assert(Txn.sender() == App.globalGet(GLOBAL_ORACLE_ADDRESS)),
        Assert(Global.latest_confirmed_round() >= App.localGet(Arg(0), LOCAL_DEADLINE)),
        
        # Mark as failed
        App.localPut(Arg(0), LOCAL_STATUS, STATUS_FAILED),
        
        # Send stake to reward pool
        InnerTxnFieldArray([
            InnerTxn.Field.type_enum: TxnType.ApplicationCall,
            InnerTxn.Field.application_id: App.globalGet(GLOBAL_REWARD_POOL_APP_ID),
            InnerTxn.Field.application_args: [Bytes("receive_payment")],
            InnerTxn.Field.accounts: [Arg(0)],
        ]),
        InnerTxn.submit(),
        
        # Send ALGO to reward pool
        InnerTxnFieldArray([
            InnerTxn.Field.type_enum: TxnType.Payment,
            InnerTxn.Field.amount: App.localGet(Arg(0), LOCAL_STAKE_AMOUNT),
            InnerTxn.Field.receiver: Global.current_application_address(),
        ]),
        InnerTxn.submit(),
        
        Approve(),
    ])
    
    # Method: claim_reward
    claim_reward = Seq([
        Assert(App.localGet(Txn.sender(), LOCAL_STATUS) == STATUS_COMPLETED),
        
        # Retrieve stake amount
        stake_amt = App.localGet(Txn.sender(), LOCAL_STAKE_AMOUNT),
        
        # Call reward pool to get bonus and send to user
        InnerTxnFieldArray([
            InnerTxn.Field.type_enum: TxnType.ApplicationCall,
            InnerTxn.Field.application_id: App.globalGet(GLOBAL_REWARD_POOL_APP_ID),
            InnerTxn.Field.application_args: [Bytes("pay_bonus"), Itob(stake_amt)],
            InnerTxn.Field.accounts: [Txn.sender()],
        ]),
        InnerTxn.submit(),
        
        # Update status to prevent double claiming
        App.localPut(Txn.sender(), LOCAL_STATUS, Bytes("claimed")),
        
        Approve(),
    ])
    
    # Opt-in for user to store local state
    opt_in = Seq([
        Assert(Txn.application_id() == Global.current_application_id()),
        Approve(),
    ])
    
    # Main program
    program = Cond(
        # On creation
        [Txn.application_id() == Int(0), create_app],
        # NoOp calls
        [Txn.on_completion() == OnComplete.NoOp, 
         Cond(
            [Txn.application_args[0] == Bytes("set_reward_pool"), set_reward_pool],
            [Txn.application_args[0] == Bytes("create_stake"), create_stake],
            [Txn.application_args[0] == Bytes("verify_completion"), verify_completion],
            [Txn.application_args[0] == Bytes("slash_stake"), slash_stake],
            [Txn.application_args[0] == Bytes("claim_reward"), claim_reward],
         )],
        # Opt-in
        [Txn.on_completion() == OnComplete.OptIn, opt_in],
        # Default reject
        [Int(1), Reject()],
    )
    
    return program


if __name__ == "__main__":
    print(compileTeal(stake_contract(), Mode.Application, version=8))
