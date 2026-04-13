"""
FitStake Reward Pool Contract - Algorand Stateful Smart Contract
Manages reward distribution and bonus payouts
"""

from pyteal import *

# Global State Keys
GLOBAL_STAKE_CONTRACT_ID = Bytes("stake_contract")
GLOBAL_TOTAL_BALANCE = Bytes("total_balance")


def reward_pool_contract():
    """
    Reward pool contract that receives slashed stakes and distributes bonuses
    """
    
    # Method: create_app
    create_app = Seq([
        App.globalPut(GLOBAL_STAKE_CONTRACT_ID, Uint64(0)),
        App.globalPut(GLOBAL_TOTAL_BALANCE, Uint64(0)),
        Approve(),
    ])
    
    # Method: set_stake_contract
    # Args: stake_contract_app_id (uint)
    set_stake_contract = Seq([
        Assert(Txn.sender() == Global.creator()),
        App.globalPut(GLOBAL_STAKE_CONTRACT_ID, Btoi(Arg(0))),
        Approve(),
    ])
    
    # Method: receive_payment
    # Called by slash_stake to receive slashed stakes
    receive_payment = Seq([
        Assert(Txn.sender() == Global.creator()),
        # Update total balance
        App.globalPut(
            GLOBAL_TOTAL_BALANCE,
            App.globalGet(GLOBAL_TOTAL_BALANCE) + Gtxn[Txn.group_index() - Uint64(1)].amount()
        ),
        Approve(),
    ])
    
    # Method: get_balance (view)
    # Returns current balance of reward pool
    get_balance = Seq([
        Log(Itob(App.globalGet(GLOBAL_TOTAL_BALANCE))),
        Approve(),
    ])
    
    # Method: pay_bonus
    # Args: amount (uint)
    # Accounts: receiver_address
    pay_bonus = Seq([
        Assert(Txn.sender() == Global.creator()),
        
        bonus_amount = Btoi(Arg(0)),
        receiver = Txn.accounts[1],
        
        # Verify pool has sufficient balance
        Assert(App.globalGet(GLOBAL_TOTAL_BALANCE) >= bonus_amount),
        
        # Send bonus payment
        InnerTxnFieldArray([
            InnerTxn.Field.type_enum: TxnType.Payment,
            InnerTxn.Field.amount: bonus_amount,
            InnerTxn.Field.receiver: receiver,
        ]),
        InnerTxn.submit(),
        
        # Update balance
        App.globalPut(
            GLOBAL_TOTAL_BALANCE,
            App.globalGet(GLOBAL_TOTAL_BALANCE) - bonus_amount
        ),
        
        Approve(),
    ])
    
    # Main program
    program = Cond(
        # On creation
        [Txn.application_id() == Int(0), create_app],
        # NoOp calls
        [Txn.on_completion() == OnComplete.NoOp,
         Cond(
            [Txn.application_args[0] == Bytes("set_stake_contract"), set_stake_contract],
            [Txn.application_args[0] == Bytes("receive_payment"), receive_payment],
            [Txn.application_args[0] == Bytes("get_balance"), get_balance],
            [Txn.application_args[0] == Bytes("pay_bonus"), pay_bonus],
         )],
        # Default reject
        [Int(1), Reject()],
    )
    
    return program


if __name__ == "__main__":
    print(compileTeal(reward_pool_contract(), Mode.Application, version=8))
