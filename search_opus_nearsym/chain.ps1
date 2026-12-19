# Runs a list of NsFast jobs sequentially at Idle priority (children inherit Idle). usage: chain.ps1 <name> "<args1>" "<args2>" ...
param([string]$name, [Parameter(ValueFromRemainingArguments=$true)][string[]]$jobs)
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path; Set-Location $dir
foreach($j in $jobs){ "=== $(Get-Date -Format s) START $j" | Out-File -Append -Encoding utf8 "logs\$name.log"
  cmd /c "java -cp . $j >> logs\$name.log 2>> logs\$name.err"
  "=== $(Get-Date -Format s) END" | Out-File -Append -Encoding utf8 "logs\$name.log" }
