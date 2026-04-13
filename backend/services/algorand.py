"""Algorand helper functions for FitStake oracle operations."""

import base64
import os
from typing import Any

from algosdk import mnemonic, transaction
from algosdk.v2client import algod


def get_algod_client() -> algod.AlgodClient:
    """Connect to Algorand node using environment variables."""
    algod_url = os.getenv("ALGORAND_NODE_URL", "").strip()
    if not algod_url:
        raise ValueError("ALGORAND_NODE_URL is not configured")

    algod_token = os.getenv("ALGORAND_NODE_TOKEN", "")
    return algod.AlgodClient(algod_token, algod_url)


def _oracle_keys() -> tuple[str, str]:
    oracle_mnemonic = os.getenv("ORACLE_MNEMONIC", "").strip()
    if not oracle_mnemonic:
        raise ValueError("ORACLE_MNEMONIC is not configured")

    private_key = mnemonic.to_private_key(oracle_mnemonic)
    public_key = mnemonic.to_public_key(oracle_mnemonic)
    return private_key, public_key


def _call_method(app_id: int, method_name: str, user_address: str) -> str:
    private_key, sender = _oracle_keys()
    client = get_algod_client()

    sp = client.suggested_params()
    app_args = [method_name.encode("utf-8"), user_address.encode("utf-8")]

    txn = transaction.ApplicationNoOpTxn(
        sender=sender,
        sp=sp,
        index=app_id,
        app_args=app_args,
    )
    signed_txn = txn.sign(private_key)
    txid = client.send_transaction(signed_txn)
    transaction.wait_for_confirmation(client, txid, 4)
    return txid


def call_verify_completion(app_id: int, user_address: str) -> str:
    """Sign and send verify_completion app call using oracle wallet."""
    return _call_method(app_id, "verify_completion", user_address)


def call_slash_stake(app_id: int, user_address: str) -> str:
    """Sign and send slash_stake app call using oracle wallet."""
    return _call_method(app_id, "slash_stake", user_address)


def get_user_local_state(app_id: int, user_address: str) -> dict[str, Any]:
    """Read selected local state values for a user in the stake contract."""
    client = get_algod_client()
    account_app = client.account_application_info(user_address, app_id)

    kv = account_app.get("app-local-state", {}).get("key-value", [])
    parsed: dict[str, Any] = {
        "stake_amount": 0,
        "status": None,
        "deadline": 0,
    }

    for item in kv:
        key_raw = item.get("key")
        value = item.get("value", {})
        if not key_raw:
            continue

        key = base64.b64decode(key_raw).decode("utf-8", errors="ignore")
        value_type = value.get("type")

        if key == "stake_amt" and value_type == 2:
            parsed["stake_amount"] = value.get("uint", 0)
        elif key == "deadline" and value_type == 2:
            parsed["deadline"] = value.get("uint", 0)
        elif key == "status" and value_type == 1:
            bytes_value = value.get("bytes", "")
            parsed["status"] = base64.b64decode(bytes_value).decode("utf-8", errors="ignore")

    return parsed
