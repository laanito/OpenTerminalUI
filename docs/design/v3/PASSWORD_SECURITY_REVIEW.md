# Verified password changes

Separate security correction authorized after merged #332. Implementation is
pending PR review and host acceptance; no production accounts or database were
modified during development. The broader v3 frontend audit remains open.

The old unauthenticated reset accepted an email and new password without ownership
verification. It is now a deprecated HTTP 410 tombstone with no account reads or
writes. The recovery screen collects no credentials and directs users to a trusted
host administrator. Account has a separate, labelled password form requiring the
current password and an authenticated session. Profile saves/exports remain
separate. Errors keep masked drafts, requests are not automatically replayed, and
confirmed success clears the browser session and returns to Login. Late refresh
responses cannot restore a session after logout.

Password replacement uses a conditional update against the verified hash and
revokes stored refresh tokens in the same transaction. Existing stateless access
JWTs retain their normal lifetime (up to 15 minutes). API keys are unaffected.
Trusted host recovery uses the same replacement transaction through an interactive
command; the operator must independently verify identity. No migration or provider
change. The runtime image includes the recovery script.

[Operator instructions and API behavior](../../wiki/Password-Management.md).

## Validation

Backend integration tests cover retired recovery with no DB dependency, access
and current-password checks, policy bounds, refresh revocation/account isolation,
concurrent updates and rollback. CLI tests cover hidden-input refusal, mismatch,
noninteractive input and safe database errors. OpenAPI checks describe the new
Bearer operation and deprecated tombstone.

Frontend tests cover password payloads, validation, retained failures, duplicate
submission, abandoned requests, successful sign-out and stale refresh responses.
Browser coverage exercises the real frontend auth context with synthetic API
fixtures at 1440px and 390px, plus the existing Account/auth/native-zoom journeys.
Fixtures do not establish production authentication or deployment acceptance.

The [narrow recovery screen](evidence/password-recovery-unavailable-390.png) shows
operator guidance without collecting an email or replacement password.

Captured synthetic states: [desktop failed verification](evidence/password-change-failed-1440.png),
[mobile retained draft](evidence/password-change-failed-390.png), and
[confirmed sign-out](evidence/password-change-confirmed-390.png).

Final local checks: 34 backend auth/OpenAPI tests; all 997 frontend tests across
161 files; production build; all 242 Chrome smoke journeys; API-reference, surface,
production-mock, retained-source, review-link and whitespace guards pass. Backend
mutations were tested with disposable SQLite; local Postgres and Docker image
acceptance were not run. No production data was accessed or changed.
