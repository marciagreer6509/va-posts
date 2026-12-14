# Story 4 full render on the RTX 5090 (Cycles OptiX, 1920x1080 (16:9 cut), 30 fps). Resumable: a shot whose mp4 exists is skipped.
$BL = 'E:\blender\blender-5.3.1-windows-x64\blender.exe'; $FF = 'D:\aifilm\tools\ffmpeg\bin\ffmpeg.exe'
$OUT = 'D:\aifilm\out\rtx5090\test\bl_s04\shots16'; $FR = 'E:\blender\s04\frames_16x9'; $LOG = 'E:\blender\s04\render16.log'
New-Item -ItemType Directory -Force $OUT, $FR | Out-Null
$shots = 'C01','C02','C03','C04','C05','C06','C07','C08','C09','C10','C11','C12','C13','C14','C15','C16'
try { Invoke-WebRequest -UseBasicParsing -Method Post -Body '{"unload_models":true,"free_memory":true}' -ContentType 'application/json' http://127.0.0.1:8189/free -TimeoutSec 10 | Out-Null } catch {}
"START $(Get-Date -Format s)" | Add-Content $LOG
foreach ($s in $shots) {
  if (Test-Path "$OUT\$s.mp4") { "SKIP $s" | Add-Content $LOG; continue }
  $t = Get-Date
  & $BL -b --factory-startup --python E:\blender\s04\shots4.py -- $s final land 2>&1 | Select-String 'Error|Traceback|DONE' | ForEach-Object { "  $s $_" } | Add-Content $LOG
  $n = (Get-ChildItem "$FR\$s\*.jpg" -ErrorAction SilentlyContinue).Count
  & $FF -y -v error -framerate 30 -i "$FR\$s\%04d.jpg" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$OUT\$s.mp4"
  $temp = (& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader -i 0)
  "DONE $s frames=$n secs=$([int]((Get-Date)-$t).TotalSeconds) gpu0=${temp}C $(Get-Date -Format s)" | Add-Content $LOG
  Start-Sleep -Seconds 15
}
"ALLDONE $(Get-Date -Format s)" | Add-Content $LOG
