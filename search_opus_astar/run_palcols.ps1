# Idle-priority, single-core sequential run of the three 7x7 palindrome classes with per-entry-column buckets.
Set-Location -LiteralPath $PSScriptRoot
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'
foreach($c in 'T','R180','UD'){ cmd /c "java -XX:ActiveProcessorCount=1 -XX:+UseSerialGC -Xmx256m PalCols 7 $c out\palcols7_$c.txt > out\palcols7_$c.log 2>&1" }
