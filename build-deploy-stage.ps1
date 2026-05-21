$ErrorActionPreference = 'Stop'

$stageRoot = Join-Path $PSScriptRoot '.deploy-stage'
if (Test-Path $stageRoot) {
  Remove-Item $stageRoot -Recurse -Force
}

function Copy-CleanDirectory {
  param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Destination,
    [string[]]$ExcludeDirs = @(),
    [string[]]$ExcludeFiles = @()
  )

  New-Item -ItemType Directory -Force $Destination | Out-Null
  $robocopyArgs = @($Source, $Destination, '/E', '/NFL', '/NDL', '/NJH', '/NJS', '/NP')
  if ($ExcludeDirs.Count -gt 0) {
    $robocopyArgs += '/XD'
    $robocopyArgs += $ExcludeDirs
  }
  if ($ExcludeFiles.Count -gt 0) {
    $robocopyArgs += '/XF'
    $robocopyArgs += $ExcludeFiles
  }

  & robocopy @robocopyArgs | Out-Host
  if ($LASTEXITCODE -gt 7) {
    throw "robocopy failed with exit code $LASTEXITCODE"
  }
}

New-Item -ItemType Directory -Force $stageRoot | Out-Null
New-Item -ItemType Directory -Force (Join-Path $stageRoot 'admin') | Out-Null

Copy-CleanDirectory `
  -Source (Join-Path $PSScriptRoot 'backend') `
  -Destination (Join-Path $stageRoot 'backend') `
  -ExcludeDirs @('.venv', 'media', '.pytest_cache', '__pycache__') `
  -ExcludeFiles @(
    '.env',
    '*.pyc',
    '*.log',
    '*.stdout.log',
    '*.stderr.log',
    'db.sqlite3',
    'db.sqlite3-shm',
    'db.sqlite3-wal',
    '*.sqlite3',
    '*.sqlite3-shm',
    '*.sqlite3-wal',
    'test.db'
  )
Copy-CleanDirectory `
  -Source (Join-Path $PSScriptRoot 'elderly-video-app') `
  -Destination (Join-Path $stageRoot 'elderly-video-app') `
  -ExcludeDirs @('node_modules') `
  -ExcludeFiles @()
Copy-Item (Join-Path $PSScriptRoot 'frontend\dist\*') (Join-Path $stageRoot 'admin') -Recurse -Force

$backendRoot = Join-Path $stageRoot 'backend'
$h5Root = Join-Path $stageRoot 'elderly-video-app'

Remove-Item (Join-Path $backendRoot '.venv') -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $backendRoot 'media') -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $backendRoot '.env') -Force -ErrorAction SilentlyContinue

Get-ChildItem $backendRoot -Recurse -Directory -Force |
  Where-Object { $_.Name -eq '__pycache__' } |
  Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

Get-ChildItem $backendRoot -Recurse -File -Force |
  Where-Object {
    $_.Extension -eq '.pyc' -or
    $_.Name -like '*.log' -or
    $_.Name -like '*.stdout.log' -or
    $_.Name -like '*.stderr.log'
  } |
  Remove-Item -Force -ErrorAction SilentlyContinue

Remove-Item (Join-Path $h5Root 'node_modules') -Recurse -Force -ErrorAction SilentlyContinue

Write-Host 'deploy stage ready:'
Get-ChildItem $stageRoot -Force | Select-Object Name, Mode
