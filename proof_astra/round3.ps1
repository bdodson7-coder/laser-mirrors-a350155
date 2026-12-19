# Run from proof_astra with Windows PowerShell or PowerShell 7 and JDK 17.
param([ValidateSet('audit','six','seven','estimate','small')][string]$Mode='audit')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'
[System.Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity=84
$env:TMP=$PWD.Path
$env:TEMP=$PWD.Path
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=3 -Xmx3650m -XX:-UsePerfData -XX:+UseSerialGC -XX:CICompilerCount=2 -Djava.io.tmpdir=.'
javac Flow.java Wind.java WindEstimate.java Jet.java JetAudit.java JetEstimate.java Six.java Gale.java GaleAudit.java Bolt.java Summit.java Dual.java DualAudit.java Hollow.java HollowAudit.java Frontier.java GaleEstimate.java Nearby.java
if($LASTEXITCODE -ne 0){throw 'Compilation failed'}
function Invoke-ProofJava {
    java @args
    if($LASTEXITCODE -ne 0){throw "Java failed for $args"}
}
switch($Mode){
    audit {
        Invoke-ProofJava JetAudit
        Invoke-ProofJava DualAudit
        Invoke-ProofJava HollowAudit
        python -B check_witness.py
        if($LASTEXITCODE -ne 0){throw 'Witness replay failed'}
        python -B verify_six.py
        if($LASTEXITCODE -ne 0){throw 'Six log verification failed'}
        Invoke-ProofJava Nearby
    }
    six { Invoke-ProofJava Six }
    seven { Invoke-ProofJava Summit 720 2 }
    estimate {
        foreach($style in 'wind','bolt','hollow'){Invoke-ProofJava Frontier 7 12000 12 $style}
        Invoke-ProofJava Wind 7 '0,1,5,472'
        Invoke-ProofJava Bolt 7 '5,472'
        Invoke-ProofJava Hollow 7 '5,472'
    }
    small {
        foreach($n in 3,4,5){Invoke-ProofJava '-Dcheck=true' Bolt $n '0,0'}
        Invoke-ProofJava Bolt 5 '0,0' '0,0' '0,0' '0,0' '0,0' '0,120'
        Invoke-ProofJava Dual 5 '0,1,0,0' '0,1,0,0' '0,1,0,120'
    }
}
