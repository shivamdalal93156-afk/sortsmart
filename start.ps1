$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$cluster = Join-Path $PSScriptRoot '../../work/localpg'
if ((Test-Path "$cluster/PG_VERSION") -and (Test-Path backend/.env)) {
    pg_isready -h 127.0.0.1 -p 56349
    if ($LASTEXITCODE -ne 0) {
        pg_ctl -D $cluster -l "$cluster/server.log" -o "-p 56349 -h 127.0.0.1" start
        if ($LASTEXITCODE -ne 0) {throw 'Could not start the local PostgreSQL cluster'}
    }
}
Push-Location backend
python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) {throw 'Migration failed'}
python -m app.seed
if ($LASTEXITCODE -ne 0) {throw 'Database initialization failed'}
function Test-SortPort([int]$Port) {
    $client = [Net.Sockets.TcpClient]::new()
    try {$client.Connect('127.0.0.1',$Port);return $true} catch {return $false} finally {$client.Dispose()}
}
if (!(Test-SortPort 8018)) {
    Start-Process -WindowStyle Hidden -FilePath python.exe -WorkingDirectory (Get-Location).Path -ArgumentList '-m uvicorn app.main:app --host 127.0.0.1 --port 8018' -RedirectStandardError "$PSScriptRoot/backend/api.log"
}
Pop-Location
if (!(Test-SortPort 5173)) {
    Start-Process -WindowStyle Hidden -FilePath node.exe -WorkingDirectory "$PSScriptRoot/frontend" -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort' -RedirectStandardError "$PSScriptRoot/frontend/vite.log"
}
for ($i=0;$i -lt 30;$i++) {
    try {
        $cfg=Invoke-RestMethod 'http://127.0.0.1:5173/api/config' -TimeoutSec 2
        Write-Output "SortSmart ($($cfg.mode)) http://127.0.0.1:5173/"
        return
    } catch {Start-Sleep -Seconds 1}
}
throw 'Check backend/api.log and frontend/vite.log'
