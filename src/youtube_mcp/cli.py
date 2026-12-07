"""Trusted terminal actions; never exposed as MCP tools."""

import argparse
import json
import sys
import time

import keyring
from google_auth_oauthlib.flow import InstalledAppFlow

from .providers import (
    CHANNEL_BINDING,
    READ_CREDENTIALS,
    READ_SCOPE,
    WRITE_CREDENTIALS,
    WRITE_SCOPE,
    LiveProvider,
    ProviderError,
)
from .service import Service
from .store import Store


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["approve", "reject", "auth", "delete-data"])
    parser.add_argument("identifier", nargs="?")
    parser.add_argument("--account", default="synthetic-account")
    parser.add_argument("--client-secrets")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.error("Human terminal required; redirected approval is refused")
    store = Store()
    if args.action in {"approve", "reject"}:
        proposal = store.get("proposal", args.identifier)
        print(json.dumps(proposal, indent=2))
        if proposal["account"] != args.account:
            parser.error("Select the exact destination account with --account")
        if args.action == "reject":
            store.put("rejection", proposal["id"], {"account": args.account, "rejected_at": time.time()})
            print("Rejected. No remote write occurred. Generate a new preview to revise.")
            return
        if proposal["provider_mode"] == "live" and (result := existing_live_operation(store, proposal)):
            print(json.dumps(result, indent=2))
            return
        if time.time() >= proposal["expires"] or Service.digest(proposal) != proposal["hash"]:
            parser.error("Expired or modified proposal")
        if (
            input(
                "To save this exact private playlist to YouTube, type its full SHA256 hash: "
                if proposal["provider_mode"] == "live"
                else "After reviewing account, title and every video, type full SHA256 hash: "
            ).strip()
            != proposal["hash"]
        ):
            parser.error("Approval does not match")
        if store.db.execute(
            "SELECT 1 FROM state WHERE kind='rejection' AND id=?", (proposal["id"],)
        ).fetchone():
            parser.error("Rejected proposal; generate a new preview")
        store.record_approval(
            proposal["id"],
            {
                "hash": proposal["hash"],
                "approved_at": time.time(),
                "account": proposal["account"],
                "provider_mode": proposal["provider_mode"],
                "expires": proposal["expires"],
                "trusted_source": "interactive terminal",
            },
        )
        if proposal["provider_mode"] == "live":
            provider = LiveProvider(args.account, credential_service=WRITE_CREDENTIALS)
            try:
                operation = Service(provider, store, allow_live_writes=True).create_playlist(proposal["id"])
            except ProviderError as error:
                parser.exit(1, f"{error.code}: {error}\n")
            print(json.dumps(operation, indent=2))
        else:
            print("Approved exact proposal; expires with preview.")
    elif args.action == "auth":
        if not args.client_secrets:
            parser.error("--client-secrets required; keep outside repository")
        scopes = [READ_SCOPE, WRITE_SCOPE] if args.write else [READ_SCOPE]
        # The OS backend must fail closed rather than fall back to plaintext storage.
        backend = keyring.get_keyring()
        if backend.__class__.__module__ not in {
            "keyring.backends.Windows",
            "keyring.backends.macOS",
            "keyring.backends.SecretService",
        }:
            parser.error("Configure a supported OS credential vault (Windows/macOS/SecretService)")
        expected_channel = None
        if args.write:
            expected_channel = LiveProvider(args.account).bound_channel()
        credential_service = WRITE_CREDENTIALS if args.write else READ_CREDENTIALS
        credentials = InstalledAppFlow.from_client_secrets_file(
            args.client_secrets, scopes, autogenerate_code_verifier=True
        ).run_local_server(
            host="localhost",
            bind_addr="127.0.0.1",
            port=0,
            timeout_seconds=180,
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true" if args.write else "false",
        )
        if args.write and WRITE_SCOPE not in (credentials.granted_scopes or credentials.scopes or []):
            parser.error("Google did not grant playlist write permission")
        provider = LiveProvider(args.account, credential_service=credential_service, credentials=credentials)
        reservation = store.reserve({"general_units": 1}, {"general_units": 500})
        provider.meter = lambda bucket, cost: store.charge(reservation, bucket, cost)
        try:
            identity = provider.verify_identity(expected_channel)
            keyring.set_password(credential_service, args.account, credentials.to_json())
            if not args.write:
                keyring.set_password(CHANNEL_BINDING, args.account, identity)
        finally:
            store.release(reservation)
        if args.write:
            print("Playlist write permission saved for the verified channel in the OS credential store.")
        else:
            print("Credentials and verified YouTube channel binding saved in OS credential store.")
    else:
        if input("Delete local private state and account credentials? Type DELETE: ") != "DELETE":
            parser.error("Cancelled")
        store.delete_user_data(args.account)
        for credential_service in (READ_CREDENTIALS, WRITE_CREDENTIALS, CHANNEL_BINDING):
            try:
                keyring.delete_password(credential_service, args.account)
            except keyring.errors.PasswordDeleteError:
                pass
        print("Deleted local state and selected credential.")


def existing_live_operation(store, proposal):
    try:
        operation = store.get("operation", proposal["id"])
    except ValueError:
        return None
    if operation.get("account") == proposal["account"] and operation.get("provider_mode") == "live":
        return operation
    return None


if __name__ == "__main__":
    main()
