# usage: launch.ps1 <logname> <java args...>   -- starts java at Idle priority, single process, logs to logs/<logname>.log
param([string]$name, [Parameter(ValueFromRemainingArguments=$true)][string[]]$jargs)
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
New-Item -ItemType Directory -Force (Join-Path $dir 'logs') | Out-Null
$p = Start-Process -FilePath java -ArgumentList $jargs -WorkingDirectory $dir -RedirectStandardOutput (Join-Path $dir "logs\$name.log") -RedirectStandardError (Join-Path $dir "logs\$name.err") -WindowStyle Hidden -PassThru
Start-Sleep -Milliseconds 300
try { $p.PriorityClass = 'Idle' } catch {}
"started $name pid=$($p.Id)"
