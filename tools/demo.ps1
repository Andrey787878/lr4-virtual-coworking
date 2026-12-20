#requires -Version 7.2

param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string] $Python,

    [ValidateNotNullOrEmpty()]
    [string] $PgBin = 'D:/PostgreSQL/18/bin',

    [ValidateNotNullOrEmpty()]
    [string] $OpenSsl = 'C:/Program Files/Git/usr/bin/openssl.exe'
)

$ErrorActionPreference = 'Stop'

$repo = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$pythonPath = (Get-Command -Name $Python -ErrorAction Stop).Source
$pgBinPath = [System.IO.Path]::GetFullPath($PgBin)
$openSslPath = [System.IO.Path]::GetFullPath($OpenSsl)
$initdb = Join-Path $pgBinPath 'initdb.exe'
$pgCtl = Join-Path $pgBinPath 'pg_ctl.exe'
$createdb = Join-Path $pgBinPath 'createdb.exe'
foreach ($required in @($initdb, $pgCtl, $createdb, $openSslPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required executable not found: $required"
    }
}

$tempParent = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath()).TrimEnd('\', '/')
$tempRoot = Join-Path $tempParent ('lr4-demo-' + [Guid]::NewGuid().ToString('N'))
$data = Join-Path $tempRoot 'postgres'
$passwordFile = Join-Path $tempRoot 'init-pw'
$role = 'lr4_demo'
$database = 'lr4_demo'
$password = [Guid]::NewGuid().ToString('N')
$listener = $null
$httpListener = $null
$databaseListener = $null
$pgStarted = $false
$serverProcess = $null
$savedEnvironment = @{}
$jobId = $null
$locationPushed = $false

# Keep unrelated database and TLS settings out of Python and worker processes.
$environmentNames = @('DATABASE_URL', 'TEST_DATABASE_URL', 'UPGRADE_DATABASE_URL', 'HTTPS_ORIGIN', 'TLS_CERT_FILE', 'TLS_KEY_FILE', 'APP_HOST', 'APP_PORT', 'LR4_DEMO_HTTP_PORT', 'LR4_DEMO_DROP_ACK_ONCE')
foreach ($entry in [Environment]::GetEnvironmentVariables('Process').GetEnumerator()) {
    if ($entry.Key -match '^PG') { $environmentNames += [string]$entry.Key }
}
$environmentNames = @($environmentNames | Select-Object -Unique)
foreach ($name in $environmentNames) {
    $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
    if ($name -match '^PG') { [Environment]::SetEnvironmentVariable($name, $null, 'Process') }
}

try {
    Push-Location $repo
    $locationPushed = $true
    New-Item -ItemType Directory -Path $tempRoot | Out-Null
    Set-Content -LiteralPath (Join-Path $tempRoot '.lr4-demo-owned') -Value $tempRoot -Encoding ascii

    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    $listener.Start()
    $httpsPort = $listener.LocalEndpoint.Port
    $httpListener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    $httpListener.Start()
    $httpPort = $httpListener.LocalEndpoint.Port
    $databaseListener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    $databaseListener.Start()
    $databasePort = $databaseListener.LocalEndpoint.Port
    $listener.Stop()
    $listener = $null
    $httpListener.Stop()
    $httpListener = $null
    $databaseListener.Stop()
    $databaseListener = $null

    Set-Content -LiteralPath $passwordFile -Value $password -Encoding ascii
    & $initdb -D $data --auth=scram-sha-256 "--username=$role" "--pwfile=$passwordFile" --locale=C --encoding=UTF8 *> (Join-Path $tempRoot 'init.log')
    if ($LASTEXITCODE) { throw 'initdb failed; diagnostics are in the private temporary directory.' }

    & $pgCtl -D $data -l (Join-Path $tempRoot 'postgres.log') -o "-h 127.0.0.1 -p $databasePort" -w start
    if ($LASTEXITCODE) { throw 'pg_ctl start failed; diagnostics are in the private temporary directory.' }
    $pgStarted = $true
    $env:PGPASSWORD = $password
    & $createdb -h 127.0.0.1 -p $databasePort -U $role $database
    if ($LASTEXITCODE) { throw 'createdb failed.' }

    $databaseUrl = "postgresql://${role}:${password}@127.0.0.1:${databasePort}/${database}"
    $env:DATABASE_URL = $databaseUrl
$env:HTTPS_ORIGIN = "https://localhost:$httpsPort"
    $env:TLS_CERT_FILE = Join-Path $tempRoot 'localhost.crt'
    $env:TLS_KEY_FILE = Join-Path $tempRoot 'localhost.key'
    $env:PGPASSWORD = $null

    & $openSslPath req -x509 -newkey rsa:2048 -sha256 -nodes -days 2 -keyout $env:TLS_KEY_FILE -out $env:TLS_CERT_FILE -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' *> (Join-Path $tempRoot 'openssl.log')
    if ($LASTEXITCODE) { throw 'OpenSSL certificate creation failed; diagnostics are in the private temporary directory.' }

    & $pythonPath -c 'from lr4_foundation.migrations import upgrade_database; import os; upgrade_database(os.environ["DATABASE_URL"])'
    if ($LASTEXITCODE) { throw 'Database migrations failed.' }

    & $pythonPath -c 'import os, psycopg; from psycopg.types.json import Jsonb; db=os.environ["DATABASE_URL"]; c=psycopg.connect(db); c.execute("CREATE TABLE IF NOT EXISTS demo_adapter_effects (operation_id uuid PRIMARY KEY, payload jsonb NOT NULL, applied_at timestamptz NOT NULL DEFAULT clock_timestamp())"); c.commit(); c.close()'
    if ($LASTEXITCODE) { throw 'Could not prepare the demo adapter table.' }

    $enqueueOutput = & $pythonPath -c 'import os, psycopg; from lr4_foundation.application.outbox import enqueue; c=psycopg.connect(os.environ["DATABASE_URL"]); _, j=enqueue(c, event_type="demo.event", event_payload={"source":"windows-demo"}, consumer="demo", job_payload={"message":"LR4 demo delivery"}); c.commit(); print(j); c.close()'
    if ($LASTEXITCODE) { throw 'Could not enqueue the demo job.' }
    $jobId = ([string]($enqueueOutput | Select-Object -Last 1)).Trim()
    if ($jobId -notmatch '^[0-9a-fA-F-]{36}$') { throw 'The demo job did not return a valid UUID.' }

    $env:APP_HOST = '127.0.0.1'
    $env:APP_PORT = [string]$httpPort
    # Invoke Python directly so finally can stop the server process tree.
    $serverProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m', 'lr4_foundation.web') -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $tempRoot 'web.log') -RedirectStandardError (Join-Path $tempRoot 'web-error.log')
    $ready = $false
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    while ([DateTime]::UtcNow -lt $deadline) {
        $serverProcess.Refresh()
        if ($serverProcess.HasExited) { throw 'The local web server exited before becoming ready; diagnostics are in the private temporary directory.' }
        try {
            $readiness = Invoke-RestMethod -Uri "http://127.0.0.1:$httpPort/health/ready" -Method Get -TimeoutSec 2
            $ready = $true
            break
        }
        catch {
            $serverProcess.Refresh()
            if ($serverProcess.HasExited) { throw 'The local web server exited before becoming ready; diagnostics are in the private temporary directory.' }
            Start-Sleep -Milliseconds 250
        }
    }
    if (-not $ready) { throw 'The local web server did not become ready within 20 seconds; diagnostics are in the private temporary directory.' }

    $env:LR4_DEMO_DROP_ACK_ONCE = '1'
    & $pythonPath -m lr4_foundation.worker --demo --once
    if ($LASTEXITCODE) { throw 'The first demo worker run failed.' }
    $env:LR4_DEMO_DROP_ACK_ONCE = $null

    Write-Host "Job ID: $jobId"
    Write-Host "HTTP:  http://127.0.0.1:$httpPort/"
    Write-Host "HTTPS: https://localhost:$httpsPort/ (local self-signed certificate; browser warning is expected)"
    Write-Host 'Press Enter after viewing the pending/processing status to retry and reconcile this job.'
    [void](Read-Host)

    & $pythonPath -c 'import os, sys, psycopg; c=psycopg.connect(os.environ["DATABASE_URL"]); c.execute("UPDATE outbox_jobs SET available_at=clock_timestamp() WHERE id=%s", (sys.argv[1],)); c.commit(); c.close()' $jobId
    if ($LASTEXITCODE) { throw 'Could not make the demo job available for reconciliation.' }
    & $pythonPath -m lr4_foundation.worker --demo --once
    if ($LASTEXITCODE) { throw 'The reconciliation worker run failed.' }

    Write-Host "Job $jobId is ready to inspect again at https://localhost:$httpsPort/status/$jobId"
    Write-Host 'Press Enter to stop the local server and remove the temporary database.'
    [void](Read-Host)
}
finally {
    if ($null -ne $databaseListener) { $databaseListener.Stop() }
    if ($null -ne $listener) { $listener.Stop() }
    if ($null -ne $httpListener) { $httpListener.Stop() }
    if ($null -ne $serverProcess) {
        if (-not $serverProcess.HasExited) {
            $serverProcess.Kill($true)
            $serverProcess.WaitForExit()
        }
        $serverProcess.Dispose()
    }
    $databaseStopped = $true
    if ($pgStarted) {
        & $pgCtl -D $data -m fast -w stop *> $null
        if ($LASTEXITCODE) {
            $databaseStopped = $false
            Write-Warning "PostgreSQL did not stop cleanly; temporary directory left for recovery: $tempRoot"
        }
    }
    foreach ($name in $environmentNames) {
        [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name], 'Process')
    }
    if ($locationPushed) { Pop-Location }

    $resolvedTemp = [System.IO.Path]::GetFullPath($tempRoot).TrimEnd('\', '/')
    $resolvedParent = [System.IO.Path]::GetDirectoryName($resolvedTemp).TrimEnd('\', '/')
    $marker = Join-Path $resolvedTemp '.lr4-demo-owned'
    $validOwnedPath = ($resolvedParent -ieq $tempParent) -and
        ([System.IO.Path]::GetFileName($resolvedTemp) -match '^lr4-demo-[0-9a-f]{32}$') -and
        (Test-Path -LiteralPath $marker -PathType Leaf) -and
        ((Get-Content -LiteralPath $marker -TotalCount 1) -ieq $resolvedTemp)
    if ($validOwnedPath -and $databaseStopped) {
        Remove-Item -LiteralPath $resolvedTemp -Recurse -Force
    }
    elseif (Test-Path -LiteralPath $resolvedTemp) {
        Write-Warning "Temporary directory left for manual cleanup: $resolvedTemp"
    }
}
