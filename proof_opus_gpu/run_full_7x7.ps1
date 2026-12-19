# Full exact 7x7 run on the RTX 3060 Ti (resumable). Projected ~33-38 h of GPU time.
# Starting from incumbent 472 the search is still exact: a leaf above 472 raises the
# shared incumbent and is recorded as a verified witness, so the final "best" is A(7).
# Safe to stop at any time (Ctrl+C loses at most --ckpt-every seconds); rerun to resume.
Set-Location $PSScriptRoot
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
..\.venv\Scripts\python.exe gpu_bnb.py 7 --init 472 --ckpt ckpt\n7_472.pt --ckpt-every 600 --resume --log logs\gpu_n7_472_full.txt
