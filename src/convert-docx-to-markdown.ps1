[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [string]$OutputPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.IO.Compression.FileSystem

function Get-ArchiveXml {
    param(
        [Parameter(Mandatory = $true)]
        [System.IO.Compression.ZipArchive]$Archive,

        [Parameter(Mandatory = $true)]
        [string]$EntryPath
    )

    $entry = $Archive.GetEntry($EntryPath)
    if (-not $entry) {
        throw "Missing DOCX entry: $EntryPath"
    }

    $reader = [System.IO.StreamReader]::new($entry.Open())
    try {
        [xml]$reader.ReadToEnd()
    }
    finally {
        $reader.Dispose()
    }
}

function Get-ParagraphText {
    param(
        [Parameter(Mandatory = $true)]
        [System.Xml.XmlNode]$Paragraph,

        [Parameter(Mandatory = $true)]
        [System.Xml.XmlNamespaceManager]$NamespaceManager
    )

    $parts = [System.Collections.Generic.List[string]]::new()

    foreach ($node in $Paragraph.SelectNodes('.//w:r/*', $NamespaceManager)) {
        switch ($node.LocalName) {
            't' { $parts.Add($node.InnerText) }
            'tab' { $parts.Add(' ') }
            'br' { $parts.Add("`n") }
        }
    }

    return ($parts -join '')
}

function Normalize-ParagraphText {
    param(
        [Parameter(Mandatory = $true)]
        [AllowEmptyString()]
        [string]$Text
    )

    $normalized = $Text -replace "`r", ''
    $normalized = $normalized -replace "`t", ' '
    $normalized = [regex]::Replace($normalized, '([a-z0-9]):(?=[A-Z])', '$1:' + "`n")
    $normalized = $normalized -replace '(?<=[a-z0-9])\.(?=[A-Z])', '. '
    $normalized = $normalized -replace '[ ]{2,}', ' '

    $lines = foreach ($line in ($normalized -split "`n")) {
        $trimmed = $line.Trim()
        if ($trimmed.Length -gt 0) {
            $trimmed
        }
    }

    return ($lines -join "`n")
}

function Test-LikelyHeading {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Text
    )

    if ([string]::IsNullOrWhiteSpace($Text)) {
        return $false
    }

    if ($Text.Length -gt 90) {
        return $false
    }

    if ($Text -match '[\.!?]$') {
        return $false
    }

    if ($Text -match '^\d+(\.\d+)*\.\s+') {
        return $true
    }

    if ($Text -match ':$') {
        return $true
    }

    $wordCount = ($Text -split '\s+' | Where-Object { $_ }).Count
    if ($wordCount -le 12 -and $Text -match '^[A-Z]') {
        return $true
    }

    return $false
}

function Add-MarkdownBlock {
    param(
        [Parameter(Mandatory = $true)]
        [ref]$Lines,

        [Parameter(Mandatory = $true)]
        [string]$Block
    )

    $targetLines = $Lines.Value

    if ($targetLines.Count -gt 0 -and $targetLines[$targetLines.Count - 1] -ne '') {
        $targetLines.Add('')
    }

    foreach ($line in ($Block -split "`n")) {
        $targetLines.Add($line)
    }
}

$resolvedInput = (Resolve-Path -LiteralPath $InputPath).Path

if (-not $OutputPath) {
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($resolvedInput)
    $OutputPath = Join-Path (Split-Path -Parent $resolvedInput) ($baseName + '.md')
}

$resolvedOutput = [System.IO.Path]::GetFullPath($OutputPath)
$outputDirectory = Split-Path -Parent $resolvedOutput
$outputBaseName = [System.IO.Path]::GetFileNameWithoutExtension($resolvedOutput)
$assetDirectoryName = "$outputBaseName-assets"
$assetDirectory = Join-Path $outputDirectory $assetDirectoryName

New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null

$archive = [System.IO.Compression.ZipFile]::OpenRead($resolvedInput)

try {
    $documentXml = Get-ArchiveXml -Archive $archive -EntryPath 'word/document.xml'
    $namespaceManager = [System.Xml.XmlNamespaceManager]::new($documentXml.NameTable)
    $namespaceManager.AddNamespace('w', 'http://schemas.openxmlformats.org/wordprocessingml/2006/main')

    $mediaEntries = $archive.Entries |
        Where-Object { $_.FullName -like 'word/media/*' } |
        Sort-Object FullName

    $imageLinks = @()
    if ($mediaEntries.Count -gt 0) {
        New-Item -ItemType Directory -Path $assetDirectory -Force | Out-Null

        foreach ($mediaEntry in $mediaEntries) {
            $fileName = [System.IO.Path]::GetFileName($mediaEntry.FullName)
            $targetPath = Join-Path $assetDirectory $fileName

            $sourceStream = $mediaEntry.Open()
            $targetStream = [System.IO.File]::Create($targetPath)
            try {
                $sourceStream.CopyTo($targetStream)
            }
            finally {
                $sourceStream.Dispose()
                $targetStream.Dispose()
            }

            $imageLinks += "$assetDirectoryName/$fileName"
        }
    }

    $paragraphs = $documentXml.SelectNodes('//w:body/w:p', $namespaceManager)
    $lines = [System.Collections.Generic.List[string]]::new()
    $imageIndex = 0
    $titleWritten = $false

    foreach ($paragraph in $paragraphs) {
        $text = Normalize-ParagraphText -Text (Get-ParagraphText -Paragraph $paragraph -NamespaceManager $namespaceManager)
        $hasNumbering = $null -ne $paragraph.SelectSingleNode('w:pPr/w:numPr', $namespaceManager)
        $listLevelNode = $paragraph.SelectSingleNode('w:pPr/w:numPr/w:ilvl/@w:val', $namespaceManager)
        $listLevel = if ($listLevelNode) { [int]$listLevelNode.Value } else { 0 }
        $drawingCount = $paragraph.SelectNodes('.//w:drawing', $namespaceManager).Count

        if (-not [string]::IsNullOrWhiteSpace($text)) {
            if (-not $titleWritten) {
                Add-MarkdownBlock -Lines ([ref]$lines) -Block "# $text"
                $titleWritten = $true
            }
            elseif ($hasNumbering) {
                $indent = '  ' * $listLevel
                Add-MarkdownBlock -Lines ([ref]$lines) -Block ($indent + '- ' + $text)
            }
            elseif (Test-LikelyHeading -Text $text) {
                Add-MarkdownBlock -Lines ([ref]$lines) -Block "## $text"
            }
            else {
                Add-MarkdownBlock -Lines ([ref]$lines) -Block $text
            }
        }

        for ($index = 0; $index -lt $drawingCount; $index++) {
            if ($imageIndex -lt $imageLinks.Count) {
                Add-MarkdownBlock -Lines ([ref]$lines) -Block ("![Embedded image {0}]({1})" -f ($imageIndex + 1), $imageLinks[$imageIndex])
                $imageIndex++
            }
        }
    }

    if ($lines.Count -gt 0 -and $lines[$lines.Count - 1] -eq '') {
        $lines.RemoveAt($lines.Count - 1)
    }

    $content = ($lines -join "`n") + "`n"
    [System.IO.File]::WriteAllText($resolvedOutput, $content, [System.Text.UTF8Encoding]::new($false))

    Write-Output "Converted '$resolvedInput' to '$resolvedOutput'."
    if ($imageLinks.Count -gt 0) {
        Write-Output "Extracted $($imageLinks.Count) image(s) to '$assetDirectory'."
    }
}
finally {
    $archive.Dispose()
}