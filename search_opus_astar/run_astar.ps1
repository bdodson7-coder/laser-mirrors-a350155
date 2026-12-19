# Idle-priority single-thread best-first runs. Args: mode W16 seconds capM tag noise seed
param([string]$Mode='dive',[int]$W16=16,[int]$Secs=3600,[int]$Cap=12,[string]$Tag='a',[int]$Noise=0,[int]$Seed=1)
Set-Location -LiteralPath $PSScriptRoot
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'
cmd /c "java -Xmx3600m -XX:ActiveProcessorCount=1 -XX:+UseSerialGC -Dnoise=$Noise -Dseed=$Seed -cp classes AStar $Mode $W16 $Secs $Cap $Tag 472 381 > out\astar_$Tag.log 2>&1"
