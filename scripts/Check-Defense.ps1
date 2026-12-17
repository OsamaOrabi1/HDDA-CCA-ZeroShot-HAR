[CmdletBinding()]
param(
    [string]$Server = $env:HDDA_SSH_HOST,
    [string]$KeyFile = $env:HDDA_SSH_KEY
)
$ErrorActionPreference = 'Stop'
if (-not $Server -or $Server.StartsWith('-')) { throw 'Set HDDA_SSH_HOST or supply -Server with your SSH host alias.' }
$sshOptions = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=12')
if ($KeyFile) { $sshOptions += @('-i', $KeyFile) }
$remoteCheck = @'
cd "$HOME/hdda-defense-20261217-4d83e5b2" || exit 1
head -1 run.log
if test -f results/status.json; then cat results/status.json; fi
tail -6 run.log
if test -f exit_code; then
    code=$(cat exit_code)
    echo "Exit code $code"
    if test "$code" = 0 && grep -q '"stage": "complete"' results/status.json; then
        echo "Complete"
        ls -lh results/*.csv results/primary.json results/cycling.json
    else
        echo "Stopped before successful completion"
        exit 1
    fi
elif tmux has-session -t hdda-defense-4d83e5b2 2>/dev/null; then
    echo "Running"
else
    echo "No session or exit code. Check run.log."
    exit 1
fi
'@
& ssh @sshOptions $Server ($remoteCheck.Replace("`r", ""))
if ($LASTEXITCODE -ne 0) { throw "Server check failed. See the messages above." }
