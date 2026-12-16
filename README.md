# Priti Durgule: animated GitHub profile

A GitHub profile for a data analyst, drawn entirely from contribution squares. Each card builds itself, holds, clears and builds again. The numbers update every day from GitHub.

<p align="center">
<picture><source media="(prefers-color-scheme: light)" srcset="profile-repo/profile/cards/header-light.svg"><img src="profile-repo/profile/cards/header-dark.svg" width="100%" alt="Priti Durgule, Data Analyst, with a portrait made of squares"></picture>
<picture><source media="(prefers-color-scheme: light)" srcset="profile-repo/profile/cards/method-light.svg"><img src="profile-repo/profile/cards/method-dark.svg" width="100%" alt="How I work with data: collect, clean, analyse, explain"></picture>
</p>

[See the full profile](profile-repo/README.md). It shows sample numbers until it is set up on your account.

## Set it up

You need a GitHub account. The setup asks before it installs or publishes anything.

### Windows

1. [Download the ZIP](https://github.com/Shivamgarud8/priti-data-analyst-profile/archive/refs/heads/main.zip) and extract it.
2. Double-click **`setup.bat`**.

If Windows shows a blue warning, choose **More info**, then **Run anyway**.

### Mac or Linux

```bash
git clone https://github.com/Shivamgarud8/priti-data-analyst-profile.git
cd priti-data-analyst-profile
./setup.sh
```

### What the setup does

1. Installs Git and the GitHub command line tool if they are missing.
2. Opens the browser so you can sign in to GitHub.
3. Shows which account it will use and asks you to confirm.
4. Creates the repo `your-username/your-username`, or uses the one you have. An old README is kept as `old-profile-….md`.
5. Publishes the profile, gets your real numbers and opens your profile page.

## Change your details

On GitHub, open `your-username/your-username`, then `profile/config.json`. Click the pencil, edit and commit. The cards redraw themselves in about a minute.

| Setting | What it changes |
|:--|:--|
| `name` | The big name, one line per item. Letters A to Z |
| `full_name`, `role`, `tagline` | The text under the name |
| `about` | The rows in the SQL result. Add or remove any |
| `stack` | The tool tiles. Icon names are in `profile/icons.json` |
| `projects` | Up to four project cards, each with a link |
| `links` | LinkedIn and email. The email button shows only when an address is set |
| `hide_languages` | Languages to leave out, for example `["HTML"]` |

**Check `stack` and `about` before you share the profile.** They start with common data analyst tools, so keep only the ones you really use.

## Set it up by hand

1. Create a public repo named exactly like your username.
2. Upload everything inside `profile-repo`, including the hidden `.github` folder.
3. Open the **Actions** tab. If the **Profile cards** run has not started, choose it and click **Run workflow**.

## If something looks wrong

| Problem | Fix |
|:--|:--|
| Cards still say "Sample data" | Open the Actions tab and run **Profile cards** |
| The run fails when it saves | Go to Settings, Actions, General, Workflow permissions. Choose **Read and write permissions** and run it again |
| Numbers look low | Only public work is counted. Turn on private contributions in **Contribution settings** above your graph |
| Old cards still show | GitHub keeps images for a few minutes. Wait, then refresh |

## Preview on your computer

```bash
python3 profile-repo/profile/build.py
```

This needs only Python 3.9 or newer. Open any file in `profile-repo/profile/cards` in a browser.

## Credits

Idea from the [Github Readme guide](https://striped-carriage-b4a.notion.site/Github-Readme-437a8b9a2ac6804d831cdb22b9b22556) by @neev_buildss. Tool icons from [Simple Icons](https://simpleicons.org/).
