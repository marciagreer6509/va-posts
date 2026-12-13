# Story 3 full render on the RTX 5090 (Cycles OptiX, 1080x1920, 30 fps). Resumable: a shot whose mp4 exists is skipped.
$BL = 'E:\blender\blender-5.3.1-windows-x64\blender.exe'; $FF = 'D:\aifilm\tools\ffmpeg\bin\ffmpeg.exe'
$OUT = 'D:\aifilm\out\rtx5090\test\bl_s03\shots'; $FR = 'E:\blender\s03\frames'; $LOG = 'E:\blender\s03\render.log'
New-Item -ItemType Directory -Force $OUT, $FR | Out-Null
$shots = 'A01','A02','A03','A04','A05','A06','A07','A08','A09','A10','A11','A12','A13','A14','A15','A16','A17'
try { Invoke-WebRequest -UseBasicParsing -Method Post -Body '{"unload_models":true,"free_memory":true}' -ContentType 'application/json' http://127.0.0.1:8189/free -TimeoutSec 10 | Out-Null } catch {}
"START $(Get-Date -Format s)" | Add-Content $LOG
foreach ($s in $shots) {
  if (Test-Path "$OUT\$s.mp4") { "SKIP $s" | Add-Content $LOG; continue }
  $t = Get-Date
  & $BL -b --factory-startup --python E:\blender\s03\shots3.py -- $s final 2>&1 | Select-String 'Error|Traceback|DONE' | ForEach-Object { "  $s $_" } | Add-Content $LOG
  $n = (Get-ChildItem "$FR\$s\*.jpg" -ErrorAction SilentlyContinue).Count
  & $FF -y -v error -framerate 30 -i "$FR\$s\%04d.jpg" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$OUT\$s.mp4"
  $temp = (& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader -i 0)
  "DONE $s frames=$n secs=$([int]((Get-Date)-$t).TotalSeconds) gpu0=${temp}C $(Get-Date -Format s)" | Add-Content $LOG
  Start-Sleep -Seconds 15
}
"ALLDONE $(Get-Date -Format s)" | Add-Content $LOG
