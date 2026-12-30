param([int]$Port = 8770)
& "$PSScriptRoot/run_current.ps1" -Candidate "candidate-groq-person-v37" -Port $Port
exit $LASTEXITCODE
