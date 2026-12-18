# pdf-pro installer for Windows (PowerShell 5.1 or newer):
#
#   irm https://pdf-pro.setabyte.com/install.ps1 | iex
#
# 1. Copies the pdf-pro skill into the skills folder of every AI agent it finds.
# 2. Runs scripts\setup.py: a private Python environment, the pinned packages, a test PDF.
#    If Pango is missing it asks before installing it with MSYS2 (set $env:PDF_PRO_YES=1 to skip the question).
# Run it again at any time to update. Source: https://github.com/subothr14/pdf-pro
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $repo = if ($env:PDF_PRO_REPO) { $env:PDF_PRO_REPO } else { 'subothr14/pdf-pro' }
    $ref = if ($env:PDF_PRO_REF) { $env:PDF_PRO_REF } else { 'main' }
    $homeDir = if ($env:PDF_PRO_HOME) { $env:PDF_PRO_HOME } else { $HOME }
    $files = 'SKILL.md', 'README.md', 'LICENSE', 'CHANGELOG.md', 'requirements.txt', 'scripts', 'assets', 'references', 'examples'

    function Write-Ok($m) { Write-Host "  [ok] $m" -ForegroundColor Green }
    function Write-Warn($m) { Write-Host "  [!!] $m" -ForegroundColor Yellow }

    function Install-To($dir, $label) {
        $dest = Join-Path $dir 'pdf-pro'
        if (Test-Path $dest) {
            $item = Get-Item $dest -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { Write-Ok "${label}: linked copy, updated through its target"; return }
            $skill = Join-Path $dest 'SKILL.md'
            if (-not ((Test-Path $skill) -and (Select-String -Path $skill -Pattern '^name: pdf-pro' -Quiet))) {
                Write-Warn "${label}: $dest exists and is not pdf-pro, skipped"; return
            }
        }
        New-Item -ItemType Directory -Force $dir | Out-Null
        $tmpDest = "$dest.tmp"
        if (Test-Path $tmpDest) { Remove-Item $tmpDest -Recurse -Force }
        New-Item -ItemType Directory $tmpDest | Out-Null
        foreach ($f in $files) {
            $p = Join-Path $src $f
            if (Test-Path $p) { Copy-Item $p $tmpDest -Recurse -Force }
        }
        if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
        Move-Item $tmpDest $dest
        Write-Ok "${label}: $dest"
    }

    function Find-Python {
        # No quotes inside: PowerShell 5.1 mangles embedded quotes in native arguments.
        $code = 'import sys; print(sys.executable if sys.version_info >= (3, 11) else 0)'
        foreach ($c in 'py', 'python', 'python3') {
            if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
            try {
                if ($c -eq 'py') { $exe = & py -3 -c $code 2>$null | Select-Object -First 1 }
                else { $exe = & $c -c $code 2>$null | Select-Object -First 1 }
            } catch { $exe = $null }
            if ($exe -and (Test-Path $exe)) { return $exe }
        }
        return $null
    }

    Write-Host 'pdf-pro installer'
    $src = $env:PDF_PRO_SOURCE
    if (-not $src -and $PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'SKILL.md'))) { $src = $PSScriptRoot }
    $tmp = $null
    if (-not $src) {
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("pdf-pro-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory $tmp | Out-Null
        Write-Host "Downloading $repo ($ref) ..."
        $zip = Join-Path $tmp 'src.zip'
        Invoke-WebRequest -UseBasicParsing "https://codeload.github.com/$repo/zip/$ref" -OutFile $zip
        Expand-Archive $zip -DestinationPath $tmp
        $src = (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName
    }
    try {
        if (-not (Test-Path (Join-Path $src 'SKILL.md'))) { Write-Warn "SKILL.md not found in $src"; return }

        Write-Host 'Installing the skill:'
        Install-To (Join-Path $homeDir '.agents\skills') 'Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Windsurf and 40+ more'
        if ((Test-Path (Join-Path $homeDir '.claude')) -or (Get-Command claude -ErrorAction SilentlyContinue)) {
            Install-To (Join-Path $homeDir '.claude\skills') 'Claude Code'
        }
        if ((Test-Path (Join-Path $homeDir '.gemini\config')) -or (Test-Path (Join-Path $homeDir '.gemini\antigravity'))) {
            Install-To (Join-Path $homeDir '.gemini\config\skills') 'Antigravity'
        }
        foreach ($d in '.cursor\skills', '.gemini\skills', '.copilot\skills', '.codex\skills', '.gemini\antigravity\skills', '.kiro\skills') {
            $dir = Join-Path $homeDir $d
            if (Test-Path (Join-Path $dir 'pdf-pro\SKILL.md')) { Install-To $dir "older copy in ~\$d" }
        }

        $py = Find-Python
        if (-not $py) {
            Write-Warn 'Python 3.11+ not found. Install it from https://www.python.org/downloads/ (tick "Add to PATH"), then run this again.'
            return
        }
        $setup = Join-Path $homeDir '.agents\skills\pdf-pro\scripts\setup.py'
        Write-Host "Setting up Python packages (with $py):"
        & $py $setup
        $code = $LASTEXITCODE
        if ($code -eq 2) {
            $yes = $env:PDF_PRO_YES -eq '1'
            if (-not $yes -and [Environment]::UserInteractive -and -not [Console]::IsInputRedirected) {
                $a = Read-Host 'Install the Pango text engine now with MSYS2 (about 45 MB download, into C:\msys64)? [Y/n]'
                $yes = ($a -eq '') -or ($a -match '^(y|yes)$')
            }
            if ($yes) { & $py $setup --system; $code = $LASTEXITCODE }
            else { Write-Host "Skipped. Run later: & '$py' '$setup' --system" }
        }
        Write-Host ''
        if ($code -eq 0) { Write-Host 'Done. Restart your agent, then ask: "Use pdf-pro to make a report."' -ForegroundColor Green }
        else { Write-Warn 'The skill is installed, but setup is not finished (see above).' }
    }
    finally {
        if ($tmp) { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    }
}
