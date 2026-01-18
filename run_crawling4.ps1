param(
  [Parameter(Mandatory=$false)][string]$Id = "04281",
  [switch]$Show
)

$ErrorActionPreference = 'Stop'
$py = "C:\Program Files\Python310\python.exe"

if (-not (Test-Path $py)) {
  throw "Python 3.10 not found at: $py"
}

$script = Join-Path $PSScriptRoot 'crawling4.py'
$argsList = @($script, '--id', $Id)
if ($Show) { $argsList += '--show' }

& $py @argsList
