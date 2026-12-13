# Database (Supabase)

- `migrations/` holds the SQL that creates the database: tables, links between records and security
  rules. Files run in name order. Never edit a migration that has already been applied; add a new file.
- `tests/` holds security tests that run automatically on GitHub (job "database security") against a
  plain PostgreSQL database. `00_supabase_stub.sql` imitates the parts of Supabase the migrations need
  and must **never** be run on the real project.

## Applying a migration to the real project

1. Supabase dashboard > **SQL Editor** > **New query**.
2. Open the migration file on GitHub, click **Copy raw file**, paste it into the editor.
3. Click **Run**. "Success. No rows returned" means it worked.
4. In the app, open **Account**: it checks that every table is reachable.

Run each migration once, in order.

## What the security rules guarantee (tested)

- Visitors who are not signed in can read nothing.
- A signed-in person can read, add, change and delete only their own records.
- A record cannot link to another person's record.
- Deleting a record clears links to it; it never deletes other records.
- Probabilities stay between 0 and 100, coordinates stay on the globe.
