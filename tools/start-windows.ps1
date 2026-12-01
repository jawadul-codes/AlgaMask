param([int]$ApiPort = 8124, [int]$WebPort = 3001)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
$api = $null
$env:ALGAMASK_MODE = 'development'
$env:HF_HUB_OFFLINE = '1'
$env:ALGAMASK_GENERATION_PROVIDER = 'extractive'
try {
  $api = Start-Process $python -ArgumentList '-m','uvicorn','algamask.api:app','--host','127.0.0.1','--port',$ApiPort -WorkingDirectory $root -WindowStyle Hidden -PassThru
  $url = "http://127.0.0.1:$ApiPort"
  $ready = $false
  for ($i = 0; $i -lt 60; $i++) {
    if ($api.HasExited) { throw "Backend exited. Check port $ApiPort and the local environment." }
    try {
      $ready = (Invoke-RestMethod "$url/rag/ready" -TimeoutSec 5).status -eq 'ready' -and (Invoke-RestMethod "$url/storage/ready" -TimeoutSec 5).status -eq 'ready'
    } catch { }
    if ($ready) { break }
    Start-Sleep -Seconds 1
  }
  if (!$ready -or $api.HasExited) { throw 'Backend readiness check failed.' }
  Push-Location (Join-Path $root 'apps/flutter')
  try {
    flutter build web --no-pub --no-wasm-dry-run "--dart-define=API_BASE_URL=$url" --output=build/windows-preview
    if ($LASTEXITCODE) { throw 'Flutter build failed.' }
    Write-Host "Open http://127.0.0.1:$WebPort/"
    & $python -m http.server $WebPort --bind 127.0.0.1 --directory build/windows-preview
    if ($LASTEXITCODE) { throw 'Web server stopped with an error.' }
  } finally { Pop-Location }
} finally {
  if ($api -and !$api.HasExited) { $api.Kill(); $api.WaitForExit() }
}
