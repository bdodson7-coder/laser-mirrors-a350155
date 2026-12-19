# 6x6 ordering comparison at incumbent 232 (target 233 = A(6)). 60 s each, idle, 1 core.
for cfg in "dfs 16" "dive 16" "dive 8" "dive 4" "pure 16"; do set -- $cfg
  powershell -NoProfile -Command "[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass='Idle'; java -Xmx2g -XX:ActiveProcessorCount=1 -XX:+UseSerialGC -cp classes -Dn=6 AStar $1 $2 60 6 c6_$1$2 232 233 > out/cmp6_$1$2.log 2>&1"
done
