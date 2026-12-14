param(
    [Parameter(Mandatory=$true)][string]$BackupFile,
    [string]$ContainerName = "rsr_erp_mysql84",
    [string]$RootPassword = $env:MYSQL_ROOT_PASSWORD
)

if (-not (Test-Path $BackupFile)) { throw "Backup file not found: $BackupFile" }
if (-not $RootPassword) { $RootPassword = "RsrRootPass84!" }

Write-Host "Restoring MySQL 8.4 LTS backup from $BackupFile into $ContainerName..."
Get-Content -Raw $BackupFile | docker exec -i $ContainerName mysql -u root "-p$RootPassword"
if ($LASTEXITCODE -ne 0) { throw "MySQL 8.4 restore failed with exit code $LASTEXITCODE" }
Write-Host "Restore complete. Verify Trial Balance equilibrium and stock ledger reconciliation."
