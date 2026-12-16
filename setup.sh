#!/usr/bin/env bash
# Puts the profile on the GitHub account you sign in with. Mac and Linux.
set -euo pipefail
cd "$(dirname "$0")"
SOURCE="$PWD/profile-repo"

say()  { printf '\n\033[1m%s\033[0m\n' "$1"; }
stop() { printf '\n%s\n' "$1" >&2; exit 1; }
yes()  { local a; read -r -p "$1 (y/n) " a; [[ "$a" == [yY]* ]]; }

install_tool() { # command name, package name
  command -v "$1" >/dev/null && return
  yes "$1 is needed and is not installed. Install it now?" || stop "Install $1, then run this again."
  if command -v brew >/dev/null; then brew install "$2"
  elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y "$2"
  elif command -v dnf >/dev/null; then sudo dnf install -y "$2"
  else stop "Could not install $1 automatically. Get it from https://git-scm.com or https://cli.github.com, then run this again."; fi
}

say "1. Checking tools"
install_tool git git
install_tool gh gh

say "2. Signing in to GitHub"
if ! gh auth status -h github.com >/dev/null 2>&1; then
  gh auth login -h github.com -p https -w -s workflow
elif ! gh auth status -h github.com 2>&1 | grep -q "workflow"; then
  echo "GitHub needs your permission to add the daily update."
  gh auth refresh -h github.com -s workflow
fi
LOGIN="$(gh api user --jq .login)"
ID="$(gh api user --jq .id)"
REPO="$LOGIN/$LOGIN"

say "3. This will publish the profile at https://github.com/$LOGIN"
echo "Wrong account? Answer n, run 'gh auth login', then start again."
yes "Continue as $LOGIN?" || stop "Nothing was changed."

say "4. Preparing the repository"
if gh repo view "$REPO" >/dev/null 2>&1; then
  [[ "$(gh repo view "$REPO" --json isPrivate --jq .isPrivate)" == "false" ]] \
    || stop "$REPO is private. GitHub only shows a profile from a public repo. Make it public in its Settings, then run this again."
else
  gh repo create "$REPO" --public --description "My GitHub profile"
fi
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
gh repo clone "$REPO" "$WORK/repo" -- --quiet
cd "$WORK/repo"
git rev-parse --verify HEAD >/dev/null 2>&1 || git checkout -q -B main

for old in [Rr][Ee][Aa][Dd][Mm][Ee]*; do # keep any README that this tool did not make
  [[ -f "$old" ]] || continue
  grep -q "Made by profile/build.py" "$old" && continue
  git mv "$old" "old-profile-$(date +%Y%m%d-%H%M%S).md"
  echo "Your old README is kept in the repo as old-profile-*.md"
done
[[ -f profile/config.json ]] && cp profile/config.json "$WORK/config.json"
cp -R "$SOURCE/." .
if [[ -f "$WORK/config.json" ]]; then
  cp "$WORK/config.json" profile/config.json
  echo "Kept the details you already had in profile/config.json"
  # Keep the cards with real numbers too, instead of the sample ones.
  git checkout -q HEAD -- profile/cards 2>/dev/null || true
  if git show HEAD:README.md 2>/dev/null | grep -q "Made by profile/build.py"; then git checkout -q HEAD -- README.md; fi
fi
for file in profile/config.json README.md; do
  sed "s/YOUR-USERNAME/$LOGIN/g" "$file" > "$WORK/tmp" && cat "$WORK/tmp" > "$file"
done

git add -A
if git diff --cached --quiet; then
  echo "Everything is already in place."
else
  git -c user.name="$LOGIN" -c user.email="$ID+$LOGIN@users.noreply.github.com" commit -q -m "Set up my profile"
  git -c credential.helper= -c credential.helper='!gh auth git-credential' push -q -u origin HEAD
fi

say "5. Getting your real GitHub numbers (about a minute)"
[[ -f "$WORK/config.json" ]] && { gh workflow run profile.yml -R "$REPO" >/dev/null 2>&1 || true; }
sleep 8
RUN="$(gh run list -R "$REPO" -w profile.yml -L 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null || true)"
if [[ -n "$RUN" ]] && gh run watch "$RUN" -R "$REPO" --exit-status >/dev/null 2>&1; then
  echo "Your numbers are in."
else
  echo "The update has not finished. Check it here: https://github.com/$REPO/actions"
fi

say "Done: https://github.com/$LOGIN"
(open "https://github.com/$LOGIN" || xdg-open "https://github.com/$LOGIN") >/dev/null 2>&1 || true
