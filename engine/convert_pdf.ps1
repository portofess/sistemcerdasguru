param(
    [Parameter(Mandatory=$true)][string]$JobsJsonPath
)

$ErrorActionPreference = 'Stop'
$jobs = Get-Content -Raw -Encoding UTF8 $JobsJsonPath | ConvertFrom-Json

$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    foreach ($item in $jobs) {
        $src = [System.IO.Path]::GetFullPath($item.docx)
        $dst = [System.IO.Path]::GetFullPath($item.pdf)
        $dstDir = [System.IO.Path]::GetDirectoryName($dst)
        if (-not (Test-Path $dstDir)) {
            New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
        }
        $doc = $word.Documents.Open($src, $false, $true, $false)
        try {
            # ExportFormat=17 (wdExportFormatPDF), OpenAfterExport=$false, OptimizeFor=1 (OnScreen -> crisp & light)
            $doc.ExportAsFixedFormat($dst, 17, $false, 1)
        } finally {
            $doc.Close($false)
        }
    }
    Write-Output '{"ok":true}'
} catch {
    Write-Error $_.Exception.Message
    exit 1
} finally {
    if ($word -ne $null) {
        try { $word.Quit() } catch {}
        try { [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null } catch {}
    }
}
