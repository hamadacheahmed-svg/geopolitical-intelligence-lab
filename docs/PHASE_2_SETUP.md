# Phase 2: switching on the database and sign-in

Do these once, in order, after the phase 2 pull request is merged. About 10 minutes.
No keys or passwords go into GitHub or into chat.

Your app's addresses: Vercel project **Overview** > **Domains** shows the main address (it ends in
`.vercel.app`). Below it is called **YOUR-APP-ADDRESS**.

## 1. Create the tables (Supabase SQL Editor)

1. Supabase > your project > **SQL Editor** (icon `>_` on the left) > **New query**.
2. On GitHub, open `supabase/migrations/20261213000000_initial_schema.sql` > **Copy raw file**.
3. Paste into the editor > **Run**. Expect "Success. No rows returned".

## 2. Tell Supabase where the app lives

Supabase > **Authentication** > **URL Configuration**:

- **Site URL**: `https://YOUR-APP-ADDRESS`
- **Redirect URLs** > **Add URL**, add each of these:
  - `https://YOUR-APP-ADDRESS/**`
  - `https://*-med-1dd8.vercel.app/**` (preview versions of pull requests)
  - `http://localhost:3000/**` (only if you ever run the app on your own computer)
- **Save**.

## 3. Allow only you to sign in

1. Supabase > **Authentication** > **Sign In / Providers** (may be called **Providers**): check that
   **Email** is enabled, then switch **off** "Allow new users to sign up" > **Save**.
2. Supabase > **Authentication** > **Users** > **Add user** > **Create new user**:
   - your email address
   - any long password (you will never use it; sign-in is by email link)
   - tick **Auto Confirm User**
   - **Create user**.

## 4. Try it

1. Open `https://YOUR-APP-ADDRESS`. You are sent to **Sign in**.
2. Enter your email > **Email me a sign-in link**.
3. Open the email from Supabase **on the same computer and browser** > click the link.
4. You land on the dashboard. Open **Account** (bottom-left): it should say
   "Database connected: all 21 tables are reachable".

Notes:
- Supabase's built-in email service sends only a few emails per hour. If a link does not arrive, wait
  a few minutes before asking again, and check spam.
- The link works once and expires after an hour.
