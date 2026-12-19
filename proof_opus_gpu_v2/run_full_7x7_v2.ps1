# Full exact 7x7 proof (threshold 472) with the v2 GPU prover on the RTX 3060 Ti. Resumable.
#   Projection: ~3.9e13 nodes at ~2.23 G nodes/s  =>  about 5 hours (range ~4.2-5.6 h), see README.md.
#   (The baseline proof_opus_gpu\run_full_7x7.ps1 projects 33-38 h for the same proof.)
#
# Exactness: the search starts from incumbent 472. A leaf above 472 would raise the shared incumbent and
# be reported as an independently re-simulated witness, so the final "best" is A(7) exactly.
# If it finishes with done=true and best=472, then A(7) = 472.
#
# Checkpoint: ckpt\n7_472_v2.pt is written every 10 minutes and on Ctrl+C. To continue, just rerun this
# script; it resumes from the checkpoint. A crash (for example a GPU driver reset) resumes automatically
# from the last checkpoint, up to -MaxRestarts times. Progress goes to logs\n7_472_full_v2.txt.
# The GPU also drives the desktop, so the UI may be sluggish while this runs.
#
#   powershell -ExecutionPolicy Bypass -File .\run_full_7x7_v2.ps1
# (The other parameters exist only to test this script on a short run, e.g. -Init 640 -Ckpt ckpt\t.pt -Log logs\t.txt.)
param([int]$MaxRestarts = 20, [int]$Init = 472, [string]$Ckpt = 'ckpt\n7_472_v2.pt',
      [string]$Log = 'logs\n7_472_full_v2.txt', [int]$CkptEvery = 600, [int]$RetryDelay = 30, [string[]]$Extra = @())

Set-Location $PSScriptRoot
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'   # inherited by python
New-Item -ItemType Directory -Force -Path ckpt, logs | Out-Null

$py = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
$runArgs = @('bnb2.py', '7', '--init', "$Init",
             '--kernel', 'kernel_v3.cu', '--tables', 'tables\n7_313_422', '--block', '128',
             '-D', 'FCACHE=2', '-D', 'SYM=1', '--verify-tables',
             '--ckpt', $Ckpt, '--ckpt-every', "$CkptEvery", '--resume',
             '--log', $Log) + $Extra

for ($attempt = 0; $attempt -le $MaxRestarts; $attempt++) {
    & $py @runArgs
    $code = $LASTEXITCODE
    switch ($code) {
        0 { Write-Host "run_full_7x7_v2: search COMPLETE and verified (see the last line of $Log)."; exit 0 }
        2 { Write-Host 'run_full_7x7_v2: stopped early, checkpoint saved. Rerun this script to resume.'; exit 2 }
        3 { Write-Host 'run_full_7x7_v2: VERIFICATION FAILED (tables, checkpoint signature, witness or identity). Not retrying.'; exit 3 }
        default {
            Write-Host "run_full_7x7_v2: python exited with code $code; resuming from the last checkpoint in $RetryDelay s (restart $($attempt + 1) of $MaxRestarts)."
            Start-Sleep -Seconds $RetryDelay
        }
    }
}
Write-Host "run_full_7x7_v2: giving up after $MaxRestarts restarts."
exit 1
