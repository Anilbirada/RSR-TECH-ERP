param(
    [string]$ContainerName = "rsr_erp_mysql84",
    [string]$RootPassword = $env:MYSQL_ROOT_PASSWORD,
    [string]$BackupDir = "e:\anil erp\backups"
)

if (-not $RootPassword) { $RootPassword = "RsrRootPass84!" }
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$Timestamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmssZ")
$OutFile = Join-Path $BackupDir "rsr_erp_mysql84_$Timestamp.sql"

Write-Host "Starting consistent InnoDB backup of MySQL 8.4 LTS -> $OutFile"
docker exec $ContainerName mysqldump -u root "-p$RootPassword" --single-transaction --routines --triggers --databases rsr_platform_db rsr_erp_shared > $OutFile
if ($LASTEXITCODE -ne 0) { throw "MySQL 8.4 backup failed with exit code $LASTEXITCODE" }
Write-Host "Backup complete: $OutFile"
