# Python, Clerk and SQLite verification

Creates and reads two synthetic Clerk users through the isolated Clerk twin. The local FastAPI fixture binds those verified IDs to test actors and checks unauthenticated, viewer, own-tenant and cross-tenant requests. SQLite independently checks that only the permitted tenant changed. The actor authenticator is a fixture injection. This demo does not measure production Clerk session or JWT verification.

Set `FS_DEMO_BROKEN=1` to disable the tenant boundary while retaining the role check. Use a fresh SQLite file per run. The action, API and npm version must be released before the public PR test.
