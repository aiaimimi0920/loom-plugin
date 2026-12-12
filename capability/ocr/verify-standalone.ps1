# Validate a separately provisioned model bundle without a Loom process or clipboard.
# The fixture and golden are embedded in the example, not read from the model directory.
[CmdletBinding()]
param(
    [string] $Resources = (Join-Path $PSScriptRoot 'resources\ocr'),
    [ValidateSet('debug', 'release')] [string] $BuildProfile = 'debug',
    [ValidateRange(1, 10)] [int] $Runs = 1
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($Resources -notmatch '^[cC]:[\\/]') {
    throw 'Use an absolute local C: resource path.'
}
$root = [IO.Path]::GetFullPath($Resources)
$directory = [IO.DirectoryInfo]::new($root)
while ($null -ne $directory) {
    if (-not $directory.Exists -or ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Use an existing, non-redirected resource directory.'
    }
    $directory = $directory.Parent
}
$probe = Join-Path $PSScriptRoot "target\$BuildProfile\examples\measure_baseline.exe"
if (-not [IO.File]::Exists($probe)) {
    throw 'Build the measure_baseline example for the selected profile first.'
}
$handles = [Collections.Generic.List[IO.FileStream]]::new()
$names = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
try {
    foreach ($line in [IO.File]::ReadLines((Join-Path $PSScriptRoot 'resources.lock'))) {
        if ($line -cnotmatch '^([a-f0-9]{64})  ([a-zA-Z0-9_.-]+\.(?:dll|onnx))$') {
            throw 'Invalid resources.lock row.'
        }
        $digest = $Matches[1]
        $name = $Matches[2]
        $file = [IO.FileInfo]::new((Join-Path $root $name))
        if (-not $names.Add($name) -or -not $file.Exists -or
            ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Invalid resource: $name"
        }
        # Deny overwrite and replacement while the probe opens the verified files.
        $stream = $file.Open([IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
        $handles.Add($stream)
        if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $digest) {
            throw "Resource hash mismatch: $name"
        }
    }
    if ($handles.Count -ne 6) { throw 'Expected six locked resources.' }
    for ($i = 1; $i -le $Runs; $i++) {
        $line = & $probe --verify-bundle $root
        if ($LASTEXITCODE -ne 0) { throw "Standalone OCR failed: $LASTEXITCODE" }
        $report = $line | ConvertFrom-Json
        if ($report.goldenVerified -ne $true) { throw 'Missing golden verification.' }
        $line
    }
} finally {
    foreach ($handle in $handles) { $handle.Dispose() }
}
