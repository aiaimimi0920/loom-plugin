$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")
. (Join-Path $PSScriptRoot "photoroom.ps1")

try {
    [Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $request = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $grants = @(Get-JsonPropertyValue -Object $request.context -Name "credentials")
    $keys = @($grants | Where-Object { $_.name -ceq "photoroom_api_key" })
    if ($keys.Count -ne 1 -or $keys[0].value -isnot [string] -or
            $keys[0].value -cnotmatch '\A[!-~]{1,512}\z') {
        Write-ErrorResponse -Code "remove_bg_credential_missing" `
            -Message "Configure the Photoroom API key in this Art's management settings."
        return
    }

    $inputImage = Read-CutoutInput -Value (Get-RequestInputValue -Request $request -Names @("input"))
    $workRoot = Get-RequestWorkRoot -Request $request
    $outputPath = Join-Path $workRoot (New-WorkRootFileName -Stem "remove-bg-output")
    $client = New-PhotoroomClient
    try {
        $output = Invoke-PhotoroomCutout -Client $client -Image $inputImage `
            -ApiKey $keys[0].value -OutputPath $outputPath
    }
    finally { $client.Dispose() }
    Write-SuccessResponse -Output $output
}
catch {
    Write-ErrorResponse -Code "remove_bg_failed" -Message $_.Exception.Message
}
