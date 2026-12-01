param([Parameter(Mandatory=$true)][string]$Pptx,[Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
[void][System.IO.Directory]::CreateDirectory($Output)
$app=New-Object -ComObject PowerPoint.Application
try {
 $deck=$app.Presentations.Open($Pptx,$true,$false,$false)
 $deck.Export($Output,'PNG',1600,900)
 Write-Output "PowerPoint rendered $($deck.Slides.Count) slides."
 $deck.Close()
} finally {$app.Quit();[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)}
