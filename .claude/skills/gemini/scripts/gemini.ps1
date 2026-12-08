<#
.SYNOPSIS
  Send a prompt (optionally with images/PDFs) to the Google Gemini API (AI Studio key).

.DESCRIPTION
  The API key is never stored in plain text. It is read from a DPAPI-encrypted file
  (%APPDATA%\gemini\api-key.dpapi) that only the current Windows user on this machine
  can decrypt, decrypted in memory, sent in the x-goog-api-key header (never in the URL,
  so it does not end up in logs), and cleared afterwards.
  Manage the key with gemini-key.ps1.

.EXAMPLE
  .\gemini.ps1 -Prompt "Say hello"
  .\gemini.ps1 -Prompt "Transcribe this page" -File page1.jpg,page2.jpg -Model gemini-pro-latest
  .\gemini.ps1 -ListModels
#>
[CmdletBinding(DefaultParameterSetName = 'Generate')]
param(
  [Parameter(ParameterSetName = 'Generate', Mandatory, Position = 0)] [string] $Prompt,
  [Parameter(ParameterSetName = 'Generate')] [string[]] $File,
  [Parameter(ParameterSetName = 'Generate')] [string] $System,
  [Parameter(ParameterSetName = 'Generate')] [string] $Model = 'gemini-flash-latest',
  [Parameter(ParameterSetName = 'Generate')] [double] $Temperature = -1,
  [Parameter(ParameterSetName = 'Generate')] [string] $OutFile,
  [Parameter(ParameterSetName = 'Generate')] [switch] $RawJson,
  [Parameter(ParameterSetName = 'List', Mandatory)] [switch] $ListModels
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$KeyFile = Join-Path $env:APPDATA 'gemini\api-key.dpapi'
$Base = 'https://generativelanguage.googleapis.com/v1beta'

function Get-GeminiKey {
  if (-not (Test-Path $KeyFile)) { throw "No API key stored. Run gemini-key.ps1 -Set first." }
  $sec = (Get-Content $KeyFile -Raw).Trim() | ConvertTo-SecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}

function Get-Mime([string] $path) {
  switch ([IO.Path]::GetExtension($path).ToLowerInvariant()) {
    '.jpg' { 'image/jpeg' } '.jpeg' { 'image/jpeg' } '.png' { 'image/png' }
    '.webp' { 'image/webp' } '.gif' { 'image/gif' } '.heic' { 'image/heic' }
    '.pdf' { 'application/pdf' } '.txt' { 'text/plain' } '.md' { 'text/plain' }
    '.html' { 'text/html' } '.csv' { 'text/csv' }
    default { throw "Unsupported file type: $path" }
  }
}

$key = Get-GeminiKey
$headers = @{ 'x-goog-api-key' = $key }
try {
  if ($ListModels) {
    $r = Invoke-RestMethod -Uri "$Base/models?pageSize=200" -Headers $headers
    $r.models | Where-Object { $_.supportedGenerationMethods -contains 'generateContent' } |
      Select-Object @{n = 'model'; e = { $_.name -replace '^models/' } }, displayName, inputTokenLimit
    return
  }

  $parts = [System.Collections.Generic.List[object]]::new()
  foreach ($f in $File) {
    $full = (Resolve-Path -LiteralPath $f).Path
    $parts.Add(@{ inline_data = @{ mime_type = (Get-Mime $full); data = [Convert]::ToBase64String([IO.File]::ReadAllBytes($full)) } })
  }
  $parts.Add(@{ text = $Prompt })

  $body = @{ contents = @(@{ role = 'user'; parts = $parts }) }
  if ($System) { $body.system_instruction = @{ parts = @(@{ text = $System }) } }
  if ($Temperature -ge 0) { $body.generationConfig = @{ temperature = $Temperature } }

  $json = $body | ConvertTo-Json -Depth 10 -Compress
  $bytes = [Text.Encoding]::UTF8.GetBytes($json)
  if ($bytes.Length -gt 19MB) { Write-Warning "Request is $([math]::Round($bytes.Length/1MB,1)) MB; inline limit is ~20 MB. Send fewer/smaller files." }

  try {
    $resp = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$Base/models/${Model}:generateContent" `
      -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $bytes
  } catch {
    $msg = $_.ErrorDetails.Message; if (-not $msg) { $msg = $_.Exception.Message }
    throw "Gemini API error: $msg"
  }
  # decode as UTF-8 explicitly (Windows PowerShell 5.1 may guess the wrong charset)
  $text = [Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray())
  if ($RawJson) { $out = $text }
  else {
    $r = $text | ConvertFrom-Json
    $cand = $r.candidates | Select-Object -First 1
    if (-not $cand) { throw "No candidates returned. promptFeedback: $($r.promptFeedback | ConvertTo-Json -Compress)" }
    $out = ($cand.content.parts | Where-Object { $_.text -and -not $_.thought } | ForEach-Object { $_.text }) -join ''
    if ($cand.finishReason -and $cand.finishReason -ne 'STOP') { Write-Warning "finishReason: $($cand.finishReason)" }
  }
  if ($OutFile) { [IO.File]::WriteAllText($OutFile, $out, [Text.UTF8Encoding]::new($false)); "Saved to $OutFile" }
  else { $out }
}
finally {
  $headers.Clear(); Remove-Variable key, headers -ErrorAction SilentlyContinue
}
