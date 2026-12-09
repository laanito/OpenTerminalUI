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
    parser.add_argument("--name")
    parser.add_argument("--redirect-uri", action="append")
    parser.add_argument("--scope", action="append", choices=["connection:read", "market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings"])
    parser.add_argument("--update-scopes", action="store_true", help="Change only an existing client permission ceiling; grants remain unchanged")
    args = parser.parse_args()
    try:
        settings = configured_settings()
        if settings is None:
            raise ValueError("Configure and enable the MCP connection foundation first")
        store = ConsentStore(SessionLocal, settings)
        scopes = args.scope or ["connection:read"]
        if "connection:read" not in scopes:
            parser.error("Include --scope connection:read")
        if args.update_scopes:
            if not args.scope or args.name or args.redirect_uri:
                parser.error("--update-scopes requires explicit --scope values and cannot change name/callbacks")
            store.set_client_scopes(client_id=args.client_id, scopes=scopes)
        else:
            if not args.name or not args.redirect_uri:
                parser.error("Registration requires --name and --redirect-uri")
            store.register_client(client_id=args.client_id, name=args.name,
                redirect_uris=args.redirect_uri, scopes=scopes)
    except (ValueError, OAuthError, SQLAlchemyError):
        parser.exit(1, "Client enrollment failed; verify configuration, migration, metadata and client ID uniqueness.\n")
    print("Client scope ceiling updated; existing grants are unchanged. Reconnect for new permissions." if args.update_scopes else "Public client registered. No grant or token exists until its owner approves a browser connection.")


if __name__ == "__main__":
    main()
