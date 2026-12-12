$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")

try {
    $request = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $inputA = Get-RequestInputValue -Request $request -Names @("input")
    $inputB = Get-RequestInputValue -Request $request -Names @("reference")
    if ($null -eq $inputA -or $null -eq $inputB) {
        Write-ErrorResponse -Code "image_compare_missing_input" -Message "Connect both Image A and Image B."
        return
    }
    $workRoot = Get-RequestWorkRoot -Request $request
    $a = Resolve-ImagePath -Value $inputA `
        -Label "compare-a" -WorkRoot $workRoot -AllowedRoots @($workRoot)
    $b = Resolve-ImagePath -Value $inputB `
        -Label "compare-b" -WorkRoot $workRoot -AllowedRoots @($workRoot)
    if ([string]::IsNullOrWhiteSpace($a) -or [string]::IsNullOrWhiteSpace($b)) {
        Write-ErrorResponse -Code "image_compare_invalid_input" -Message "Both inputs must be valid local image resources."
    } else {
        Write-SuccessResponse -Output @{
            output = @{ output_path = $a }
            comparison_image = @{ output_path = $b }
        }
    }
}
catch {
    Write-ErrorResponse -Code "image_compare_invalid_input" -Message "Both inputs must be valid local image resources."
}
