[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'
[System.Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity=3
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2 -XX:+UseSerialGC -Xmx256m'
