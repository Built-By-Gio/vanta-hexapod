# VANTA auto-commit: stage everything, commit only if something changed, then push.
# Run by Task Scheduler ("VANTA autocommit") every 15 minutes.
$repo = Split-Path $PSScriptRoot -Parent
$log  = Join-Path $PSScriptRoot 'log.txt'
function Write-Log($msg) { Add-Content -LiteralPath $log -Value ("{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg) }

try {
    Set-Location -LiteralPath $repo
    git add -A 2>&1 | Out-Null
    $files = @(git diff --cached --name-only)
    if ($files.Count -eq 0) { exit 0 }

    # Block words that must never reach the public repo. The list lives in the
    # git-ignored blocklist.txt (one regex per line) so it is never pushed itself.
    $blockFile = Join-Path $PSScriptRoot 'blocklist.txt'
    if (Test-Path -LiteralPath $blockFile) {
        $pattern = (Get-Content -LiteralPath $blockFile | Where-Object { $_.Trim() }) -join '|'
        $added = git diff --cached -U0 --text --no-color | Where-Object { $_ -match '^\+' -and $_ -notmatch '^\+\+\+ ' }
        $hits = $added | Select-String -Pattern $pattern
        if ($hits) {
            git reset -q
            Write-Log ("SKIPPED commit: blocked word found in new changes ({0} line(s)). Files: {1}" -f @($hits).Count, ($files -join ', '))
            exit 1
        }
    }

    $shown = ($files | Select-Object -First 5) -join ', '
    if ($files.Count -gt 5) { $shown += " +$($files.Count - 5) more" }
    $out = git commit -q -m "Update: $shown" 2>&1
    if ($LASTEXITCODE -ne 0) { Write-Log "commit failed: $out"; exit 1 }
    $out = git push -q origin main 2>&1
    if ($LASTEXITCODE -ne 0) { Write-Log "push failed: $out"; exit 1 }
} catch {
    Write-Log "error: $($_.Exception.Message)"
    exit 1
}
