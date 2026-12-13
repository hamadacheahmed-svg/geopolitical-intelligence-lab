# Setting up the private GitHub repository (Windows, GitHub Desktop)

No programming experience is needed. Do one step at a time and check the result before moving on.

**What you will end up with:** a private online copy of the app on GitHub, with a full history of every change. The app keeps working exactly as now: nothing is migrated.

---

## Step 1: Create or check your GitHub account

1. Go to <https://github.com/signup> and create an account, or sign in if you already have one.
2. Turn on two-factor authentication. Click your profile picture (top right), then **Settings → Password and authentication → Enable two-factor authentication**, and follow the steps with an authenticator app.
3. Save the recovery codes it shows you somewhere safe, not in this project.

**Check:** you can sign in at github.com, and two-factor authentication shows as enabled.

## Step 2: Install GitHub Desktop

1. Go to <https://desktop.github.com> and download GitHub Desktop for Windows.
2. Run the installer. It opens by itself when it finishes.
3. Choose **Sign in to GitHub.com**. Your browser opens; approve the sign-in.
4. If it asks you to configure Git, keep your name and choose the GitHub-provided private email address if offered. That address hides your real email in the project history.

**Check:** **File → Options → Accounts** shows you signed in.

## Step 3: Put the project folder in place

1. Download `geopolitical-intelligence-lab.zip` from the project.
2. Open **File Explorer** and go to **Documents**. If there is no `GitHub` folder, create one.
3. Right-click the zip → **Extract All…** → choose `Documents\GitHub` → **Extract**.
4. Open `Documents\GitHub\geopolitical-intelligence-lab`. You should see `index.html`, `styles.css`, `README.md`, and the folders `js` and `docs`.

The files `.gitignore` and `.env.example` start with a dot. Windows may hide them, which is normal. To see them: in File Explorer, **View → Show → Hidden items**.

**Check:** the folder is at `Documents\GitHub\geopolitical-intelligence-lab` and is not nested in a second folder of the same name. If it is, move the inner folder up one level.

## Step 4: Turn the folder into a repository

1. In GitHub Desktop: **File → Add local repository…**
2. Click **Choose…**, select `Documents\GitHub\geopolitical-intelligence-lab`, and click **Select Folder**.
3. GitHub Desktop says the folder "does not appear to be a Git repository". Click the link **create a repository** in that message.
4. In the form:
   - **Name:** `geopolitical-intelligence-lab`
   - **Description:** `Personal research platform for IR, geopolitics and conflict forecasting`
   - **Git ignore:** leave as **None** (the project already has its own `.gitignore`).
   - **License:** leave as **None** (the code stays private).
5. Click **Create repository**.

**Check:** the left panel shows a list of changed files, or a message that the first commit was created.

## Step 5: Check what will be uploaded

Before any upload, look at the file list in the **Changes** tab (or **History** → first commit).

It should include only:
- `index.html`, `styles.css`, `README.md`, `.gitignore`, `.env.example`
- everything in `js/` and `docs/`

It must **not** include:
- any file named `.env` or `.env.local`
- any `research-os-backup-….json` file
- any spreadsheet or CSV of your own research data

If something wrong appears, stop. Untick it, or move the file out of the folder, and ask me before continuing.

## Step 6: Make the first commit

If GitHub Desktop already created an "Initial commit" in step 4, skip to step 7.

1. In the bottom-left box **Summary**, type: `Initial commit: Research OS version 1`
2. Click **Commit to main**.

## Step 7: Publish as a PRIVATE repository

1. Click **Publish repository** in the top bar.
2. Keep the name `geopolitical-intelligence-lab`.
3. Make sure **Keep this code private** is **ticked**.
4. Click **Publish repository**.

**Check:** go to `https://github.com/<your-username>/geopolitical-intelligence-lab`. Next to the name you should see a **Private** label. Click into `js/` to confirm the files are there.

## Step 8: Connect the repository to this Claude project (optional, recommended)

This lets me read and update the code directly, through pull requests that you approve.

1. In the Claude project, open **Project settings → Resources** and add the repository.
2. If asked, install the Claude GitHub App and give it access to **only** `geopolitical-intelligence-lab`.

---

## Everyday maintenance

**Saving a change (a "commit"):**
1. Change files in the folder (or unzip a new version over the old one).
2. Open GitHub Desktop. The **Changes** tab lists every changed file, with red (removed) and green (added) lines.
3. Read the list and check that no secret or personal data file is included.
4. Write a short summary of what changed, for example `Add risk matrix to dashboard`, and click **Commit to main**.
5. Click **Push origin** to upload it.

**Working on another computer:** clone the repository with **File → Clone repository…**. Click **Fetch origin**, then **Pull origin**, before you start work each time.

**Trying something risky:** use **Branch → New branch…** (for example `try-new-map`). Work and commit there. If it works, use **Branch → Create pull request** and merge it on GitHub. If it doesn't, switch back to `main` and nothing is lost.

**Going back:** the **History** tab shows every version. Right-click a commit → **Revert changes in commit** to undo it safely.

## Secrets: the rules

- The current app needs no keys. Future keys go in a file called `.env.local`, which `.gitignore` blocks.
- Never paste a key into any `.js`, `.ts`, `.md` or `.html` file.
- Never upload a backup JSON: it contains all your research records.
- If a key is uploaded by mistake, **revoke it at the provider straight away** (Supabase, Anthropic, OpenAI or ACLED), then create a new one. Deleting the file is not enough, because Git history keeps old versions.
- GitHub offers secret scanning and push protection under the repository's **Settings → Code security**. Turn them on if they are available to you.
