"""Trusted-host public-client enrollment. No secret is issued or accepted.

Run in the configured backend environment; this writes only OAuth client metadata.
"""
import argparse
from sqlalchemy.exc import SQLAlchemyError
from backend.services.oauth.consent import ConsentStore
from backend.services.oauth.runtime import configured_settings
from backend.services.oauth.store import OAuthError
from backend.shared.db import SessionLocal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--redirect-uri", action="append", required=True)
    args = parser.parse_args()
    try:
        settings = configured_settings()
        if settings is None:
            raise ValueError("Configure and enable the MCP connection foundation first")
        ConsentStore(SessionLocal, settings).register_client(client_id=args.client_id, name=args.name,
            redirect_uris=args.redirect_uri, scopes=["connection:read"])
    except (ValueError, OAuthError, SQLAlchemyError):
        parser.exit(1, "Client enrollment failed; verify configuration, migration, metadata and client ID uniqueness.\n")
    print("Public client registered. No grant or token exists until its owner approves a browser connection.")


if __name__ == "__main__":
    main()
