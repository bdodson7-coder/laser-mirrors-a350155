param([string]$Mode='audit')
Set-Location -LiteralPath $PSScriptRoot
$proc=[System.Diagnostics.Process]::GetCurrentProcess()
$proc.PriorityClass='Idle'
$proc.ProcessorAffinity=20
$env:TMP=$PWD.Path
$env:TEMP=$PWD.Path
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2 -Xmx7000m -XX:-UsePerfData -XX:+UseSerialGC -XX:CICompilerCount=2 -Djava.io.tmpdir=.'
function Invoke-LinkJava {
    java @args
    if($LASTEXITCODE){throw 'Java failed'}
}
switch($Mode){
    audit {
        javac LinkSummit.java Link.java LinkAudit.java Frontier.java Gale.java HollowAudit.java
        if($LASTEXITCODE){throw 'compile failed'}
        Invoke-LinkJava LinkAudit
        Invoke-LinkJava '-Dcheck=true' Link 5 '0,0'
    }
    bench {
        Invoke-LinkJava Link 5 '0,0' '0,0' '0,0' '0,0' '0,0'
        Invoke-LinkJava Link 7 '5,472'
    }
    ceiling {Invoke-LinkJava LinkSummit 719 2}
    estimate {Invoke-LinkJava Frontier 7 12000 12 link}
}
