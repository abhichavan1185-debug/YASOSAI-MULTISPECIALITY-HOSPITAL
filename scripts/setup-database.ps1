# Creates the PostgreSQL role + database used by the project.
# Requires psql on PATH (PostgreSQL bin folder) and the postgres superuser password.
param([string]$DbName = "yasosai_hospital", [string]$DbUser = "yasosai", [string]$PgSuperUser = "postgres", [string]$PgHost = "localhost")
$ErrorActionPreference = "Stop"
$secure = Read-Host "Choose a password for database user '$DbUser'" -AsSecureString
$pwd = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
$sql = "CREATE USER $DbUser WITH PASSWORD '$($pwd.Replace("'", "''"))' CREATEDB; CREATE DATABASE $DbName OWNER $DbUser ENCODING 'UTF8';"
psql -h $PgHost -U $PgSuperUser -c $sql
Write-Host "Done. Put this password in .env as POSTGRES_PASSWORD." -ForegroundColor Green
