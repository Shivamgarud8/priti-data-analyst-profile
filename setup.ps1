# Puts the profile on the GitHub account you sign in with. Windows.
# Double-click setup.bat to start it.
$Source = Join-Path $PSScriptRoot "profile-repo"

function Say($text) { Write-Host "`n$text" -ForegroundColor Cyan }
function Stop-Here($text) { Write-Host "`n$text" -ForegroundColor Yellow; exit 1 }
function Ask($text) { (Read-Host "$text (y/n)") -match '^[yY]' }
function Check($text) { if ($LASTEXITCODE -ne 0) { Stop-Here $text } }
function Write-Text($path, $text) { [IO.File]::WriteAllText($path, $text, (New-Object Text.UTF8Encoding $false)) }
function Read-Text($path) { [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8) }

function Install-Tool($command, $package) {
  if (Get-Command $command -ErrorAction SilentlyContinue) { return }
  if (-not (Ask "$command is needed and is not installed. Install it now?")) { Stop-Here "Install $command, then run this again." }
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Stop-Here "Get it from https://git-scm.com or https://cli.github.com, then run this again." }
  winget install --id $package -e --source winget --accept-package-agreements --accept-source-agreements
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
  if (-not (Get-Command $command -ErrorAction SilentlyContinue)) { Stop-Here "$command was installed. Close this window and double-click setup.bat again." }
}

Say "1. Checking tools"
Install-Tool "git" "Git.Git"
Install-Tool "gh" "GitHub.cli"

Say "2. Signing in to GitHub"
$status = gh auth status -h github.com 2>&1 | Out-String
if ($LASTEXITCODE -ne 0) {
  gh auth login -h github.com -p https -w -s workflow
  Check "Sign-in did not finish. Run this again."
} elseif ($status -notmatch "workflow") {
  Write-Host "GitHub needs your permission to add the daily update."
  gh auth refresh -h github.com -s workflow
  Check "Permission was not given. Run this again."
}
$Login = gh api user --jq .login
Check "Could not read your GitHub account. Check the internet connection and run this again."
$Id = gh api user --jq .id
$Repo = "$Login/$Login"

Say "3. This will publish the profile at https://github.com/$Login"
Write-Host "Wrong account? Answer n, run 'gh auth login', then start again."
if (-not (Ask "Continue as ${Login}?")) { Stop-Here "Nothing was changed." }

Say "4. Preparing the repository"
$private = gh repo view $Repo --json isPrivate --jq .isPrivate 2>$null
if ($LASTEXITCODE -ne 0) {
  gh repo create $Repo --public --description "My GitHub profile"
  Check "Could not create $Repo."
} elseif ($private -ne "false") {
  Stop-Here "$Repo is private. GitHub only shows a profile from a public repo. Make it public in its Settings, then run this again."
}
$Work = Join-Path ([IO.Path]::GetTempPath()) ("profile-" + [Guid]::NewGuid())
$Target = Join-Path $Work "repo"
New-Item -ItemType Directory $Work | Out-Null
gh repo clone $Repo $Target -- --quiet
Check "Could not download $Repo."
Push-Location $Target
git rev-parse --verify HEAD 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { git checkout -q -B main }

Get-ChildItem -File | Where-Object { $_.Name -match '^readme' } | ForEach-Object {
  if ((Read-Text $_.FullName) -notmatch "Made by profile/build.py") { # keep any README that this tool did not make
    git mv $_.Name ("old-profile-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".md")
    Write-Host "Your old README is kept in the repo as old-profile-*.md"
  }
}
$config = Join-Path $Target "profile/config.json"
$kept = $null
if (Test-Path $config) { $kept = Read-Text $config }
Get-ChildItem $Source -Force | Copy-Item -Destination $Target -Recurse -Force
if ($kept) {
  Write-Text $config $kept
  Write-Host "Kept the details you already had in profile/config.json"
  # Keep the cards with real numbers too, instead of the sample ones.
  git checkout -q HEAD -- profile/cards 2>$null
  if ((git show HEAD:README.md 2>$null | Out-String) -match "Made by profile/build.py") { git checkout -q HEAD -- README.md }
}
foreach ($file in $config, (Join-Path $Target "README.md")) {
  Write-Text $file (Read-Text $file).Replace("YOUR-USERNAME", $Login)
}

git add -A 2>$null
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
  Write-Host "Everything is already in place."
} else {
  git -c "user.name=$Login" -c "user.email=$Id+$Login@users.noreply.github.com" commit -q -m "Set up my profile"
  Check "Could not save the files."
  git -c "credential.helper=" -c "credential.helper=!gh auth git-credential" push -q -u origin HEAD
  Check "Could not send the files to GitHub."
}
Pop-Location
Remove-Item $Work -Recurse -Force -ErrorAction SilentlyContinue

Say "5. Getting your real GitHub numbers (about a minute)"
if ($kept) { gh workflow run profile.yml -R $Repo 2>$null | Out-Null }
Start-Sleep -Seconds 8
$run = gh run list -R $Repo -w profile.yml -L 1 --json databaseId --jq '.[0].databaseId' 2>$null
$finished = $false
if ($run) { gh run watch $run -R $Repo --exit-status 2>$null | Out-Null; $finished = $LASTEXITCODE -eq 0 }
if ($finished) { Write-Host "Your numbers are in." }
else { Write-Host "The update has not finished. Check it here: https://github.com/$Repo/actions" }

Say "Done: https://github.com/$Login"
try { Start-Process "https://github.com/$Login" } catch { }
