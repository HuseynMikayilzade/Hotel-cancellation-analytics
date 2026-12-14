<#
.SYNOPSIS
  Export every slide of the generated deck to PNG (1920x1080) and save a PDF backup.

.DESCRIPTION
  Uses PowerPoint COM automation when Microsoft PowerPoint is installed.
  Falls back to LibreOffice (soffice --headless) for the PDF if it is not; in that case the
  per-slide PNGs are rendered from the PDF only if pdftoppm is on PATH.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File presentation\render_preview.ps1
#>
param(
    [string]$Pptx = (Join-Path $PSScriptRoot "output\Bos-otagin-qiymeti.pptx"),
    [string]$OutDir = (Join-Path $PSScriptRoot "output\preview"),
    [int]$Width = 1920,
    [int]$Height = 1080
)

$ErrorActionPreference = "Stop"
$Pptx = (Resolve-Path $Pptx).Path
$Pdf = [System.IO.Path]::ChangeExtension($Pptx, ".pdf")
New-Item -ItemType Directory -Force $OutDir | Out-Null
Get-ChildItem $OutDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item -Force

$powerpoint = $null
try { $powerpoint = New-Object -ComObject PowerPoint.Application } catch { $powerpoint = $null }

if ($powerpoint) {
    Write-Host "Rendering with Microsoft PowerPoint (COM)"
    try {
        # Open(FileName, ReadOnly, Untitled, WithWindow)
        $pres = $powerpoint.Presentations.Open($Pptx, $true, $false, $false)
        $i = 0
        foreach ($slide in $pres.Slides) {
            $i++
            $png = Join-Path $OutDir ("slide_{0:D2}.png" -f $i)
            $slide.Export($png, "PNG", $Width, $Height)
        }
        # 32 = ppSaveAsPDF
        $pres.SaveAs($Pdf, 32)
        $pres.Close()
        Write-Host "Exported $i slides to $OutDir"
        Write-Host "PDF backup: $Pdf"
    }
    finally {
        $powerpoint.Quit()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($powerpoint) | Out-Null
        [GC]::Collect()
    }
}
else {
    Write-Warning "PowerPoint is not installed - falling back to LibreOffice."
    $soffice = (Get-Command soffice -ErrorAction SilentlyContinue).Source
    if (-not $soffice) {
        $candidate = "C:\Program Files\LibreOffice\program\soffice.exe"
        if (Test-Path $candidate) { $soffice = $candidate }
    }
    if (-not $soffice) { throw "Neither PowerPoint nor LibreOffice was found." }
    & $soffice --headless --convert-to pdf --outdir (Split-Path $Pptx) $Pptx | Out-Null
    Write-Host "PDF backup (LibreOffice): $Pdf"
    $pdftoppm = (Get-Command pdftoppm -ErrorAction SilentlyContinue).Source
    if ($pdftoppm) {
        & $pdftoppm -png -scale-to-x $Width -scale-to-y $Height $Pdf (Join-Path $OutDir "slide")
        Write-Host "PNG previews rendered from the PDF with pdftoppm."
    }
    else {
        Write-Warning "pdftoppm not found: no PNG previews. Note that LibreOffice may substitute fonts."
    }
}
