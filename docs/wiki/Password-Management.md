# Password changes and recovery

Open **Account → Change password** while signed in. Enter your current password,
then the new password twice. Passwords require at least eight Unicode characters
and at most 72 UTF-8 bytes. A successful change signs this browser out; sign in
again using the new password. Failed requests retain masked drafts for manual retry.
Passwords are separate from browser-local profile settings and exports.

`POST /api/auth/change-password` requires an access-token Bearer header and JSON
`current_password` / `new_password`. It changes only the authenticated account;
extra fields (including an email target) are rejected. Success is HTTP 204.
Invalid policy returns 400, invalid/expired authentication 401, incorrect current
password 403, and a conflicting concurrent password update 409. See the generated
[API reference](../API_REFERENCE.md) for the request schema.

The former `POST /api/auth/forgot-access` always returns HTTP 410 without reading
or changing accounts. The recovery page directs users to the host administrator.
There is no self-service email/token recovery service.

## Forgotten passwords: trusted host operator

Independently verify the account owner's identity before resetting a password.
Run interactively in the configured backend environment, using its intended
application database. For Docker Compose deployments:

```sh
docker compose exec backend python -m scripts.reset_password
```

For a local backend environment, from the repository root:

```sh
PYTHONPATH=. backend/.venv/bin/python -m scripts.reset_password
```

The command prompts for account email and a hidden new password plus confirmation.
It accepts no command-line arguments and refuses noninteractive or echoed password
input. Do not pass passwords through shell arguments, environment variables or logs.
It changes an existing account only; it does not create accounts or change roles.

Both recovery and signed-in changes replace the password and revoke stored refresh
tokens in one transaction. Existing stateless access JWTs retain their normal
expiry, up to 15 minutes; this is not immediate revocation of all access. API keys
are separate credentials and are unaffected. A concurrent password update is
rejected instead of overwriting a newer password. No schema migration is needed.

For the opt-in v4 OAuth connection surface, password changes and trusted-host
recovery also revoke owned agent grants and invalidate pending approvals. OAuth
browser approval checks a password-version binding on the signed access token,
so a stale token cannot create a fresh grant after reset. Existing sessions can
refresh or sign in again to get the binding. Other browser APIs retain their
normal access-token expiry behavior. See [agent connections](../design/v4/CONNECTION.md).
