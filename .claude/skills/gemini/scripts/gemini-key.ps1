<#
.SYNOPSIS
  Store, test, or remove the Gemini (Google AI Studio) API key.

.DESCRIPTION
  The key is encrypted with Windows DPAPI (CurrentUser scope) and saved to
  %APPDATA%\gemini\api-key.dpapi, with the file's permissions limited to the current user.
  Only this Windows account on this machine can decrypt it. It is never written to the
  repository, an environment variable, or the console.

.EXAMPLE
  .\gemini-key.ps1 -Set      # prompts for the key (input hidden)
  .\gemini-key.ps1 -Test     # checks that the stored key works
  .\gemini-key.ps1 -Remove   # deletes the stored key
#>
param([switch] $Set, [switch] $Test, [switch] $Remove)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:APPDATA 'gemini'
$file = Join-Path $dir 'api-key.dpapi'

if ($Set) {
  $sec = Read-Host -AsSecureString 'Paste Gemini API key (input hidden)'
  if ($sec.Length -eq 0) { throw 'Empty key, nothing saved.' }
  New-Item -ItemType Directory -Force $dir | Out-Null
  $sec | ConvertFrom-SecureString | Set-Content -Path $file -Encoding ascii
  icacls $dir /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" | Out-Null
  icacls $file /inheritance:r /grant:r "$($env:USERNAME):F" | Out-Null
  "Key encrypted and saved to $file"
}
elseif ($Remove) {
  if (Test-Path $file) { Remove-Item $file -Force; "Key removed." } else { "No key stored." }
}
elseif ($Test) {
  if (-not (Test-Path $file)) { throw "No key stored at $file" }
  $n = (& (Join-Path $PSScriptRoot 'gemini.ps1') -ListModels | Measure-Object).Count
  "Key OK: $n models available."
}
else { Get-Help $MyInvocation.MyCommand.Path }
