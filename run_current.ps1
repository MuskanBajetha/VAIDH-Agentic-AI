param(
    [string]$Candidate = "candidate-google-grounded-v33",
    [int]$Port = 8769
)
Set-Location -LiteralPath $PSScriptRoot
$taskPython = Join-Path $PSScriptRoot ".runtime/vector-venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath $taskPython)) { $taskPython = Join-Path $PSScriptRoot "drdoom/Scripts/python.exe" }
if (-not (Test-Path -LiteralPath $taskPython)) { $taskPython = (Get-Command python -ErrorAction Stop).Source }
& $taskPython -X utf8 "$PSScriptRoot/tools/serve_current_candidate.py" --candidate $Candidate --port $Port --execute
exit $LASTEXITCODE
