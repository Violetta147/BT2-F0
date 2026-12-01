param([Parameter(Mandatory=$true)][string]$Pptx,[Parameter(Mandatory=$true)][string]$Manifest)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.IO.Compression
$items=Get-Content -LiteralPath $Manifest -Raw -Encoding utf8 | ConvertFrom-Json
$xsl=New-Object System.Xml.Xsl.XslCompiledTransform
$xsl.Load('C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL')
$zip=[System.IO.Compression.ZipFile]::Open($Pptx,[System.IO.Compression.ZipArchiveMode]::Update)
try {
 foreach($item in $items){
  $entry=$zip.GetEntry("ppt/slides/slide$($item.slide).xml")
  $reader=[System.IO.StreamReader]::new($entry.Open())
  $xml=[xml]$reader.ReadToEnd();$reader.Close()
  $ns=[System.Xml.XmlNamespaceManager]::new($xml.NameTable)
  $ns.AddNamespace('p','http://schemas.openxmlformats.org/presentationml/2006/main')
  $ns.AddNamespace('a','http://schemas.openxmlformats.org/drawingml/2006/main')
  $shape=$xml.SelectSingleNode("//p:sp[p:nvSpPr/p:cNvPr[@name='$($item.name)']]",$ns)
  if($null -eq $shape){throw "Missing equation placeholder $($item.name)"}
  $mmlReader=[System.Xml.XmlReader]::Create([System.IO.StringReader]::new([string]$item.mathml))
  $sw=[System.IO.StringWriter]::new();$xsl.Transform($mmlReader,$null,$sw);$mmlReader.Close()
  $math=[xml]$sw.ToString()
  $mns=[System.Xml.XmlNamespaceManager]::new($math.NameTable)
  $mns.AddNamespace('m','http://schemas.openxmlformats.org/officeDocument/2006/math')
  foreach($np in $math.SelectNodes('//m:naryPr',$mns)){
   $grow=$np.SelectSingleNode('m:grow',$mns)
   if($null-eq$grow){$grow=$math.CreateElement('m','grow','http://schemas.openxmlformats.org/officeDocument/2006/math');[void]$np.AppendChild($grow)}
   [void]$grow.SetAttribute('val','http://schemas.openxmlformats.org/officeDocument/2006/math','0')
   $ctrl=$math.CreateElement('m','ctrlPr','http://schemas.openxmlformats.org/officeDocument/2006/math')
   $cr=$math.CreateElement('a','rPr','http://schemas.openxmlformats.org/drawingml/2006/main')
   $cr.SetAttribute('sz',[string]([int]($item.size*75)))
   $cf=$math.CreateElement('a','latin','http://schemas.openxmlformats.org/drawingml/2006/main');$cf.SetAttribute('typeface','Cambria Math')
   [void]$cr.AppendChild($cf);[void]$ctrl.AppendChild($cr);[void]$np.AppendChild($ctrl)
  }
  foreach($r in $math.SelectNodes('//m:r',$mns)){
   $pr=$math.CreateElement('a','rPr','http://schemas.openxmlformats.org/drawingml/2006/main')
   $pr.SetAttribute('lang','en-US');$pr.SetAttribute('sz',[string]([int]($item.size*75)))
   $latin=$math.CreateElement('a','latin','http://schemas.openxmlformats.org/drawingml/2006/main');$latin.SetAttribute('typeface','Cambria Math');[void]$pr.AppendChild($latin)
   $t=$r.SelectSingleNode('m:t',$mns);if($null-ne$t){[void]$r.InsertBefore($pr,$t)}else{[void]$r.AppendChild($pr)}
  }
  # PowerPoint puts n-ary limits beside the symbol inside fractions. Build
  # explicit lower/upper limit structures so every summation has stacked bounds.
  foreach($nary in @($math.SelectNodes('//m:nary',$mns))){
   $mUri='http://schemas.openxmlformats.org/officeDocument/2006/math'
   $lower=$nary.SelectSingleNode('m:sub',$mns);$upper=$nary.SelectSingleNode('m:sup',$mns)
   $glyph=$math.CreateElement('m','r',$mUri)
   $glyph.InnerXml='<a:rPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" sz="'+[string]([int]($item.size*75))+'"><a:latin typeface="Cambria Math"/></a:rPr><m:t xmlns:m="'+$mUri+'">&#x2211;</m:t>'
   $op=$glyph
   foreach($pair in @(@('limLow',$lower),@('limUpp',$upper))){
    if($null-ne$pair[1] -and $pair[1].InnerText.Trim().Length-gt0){
     $lim=$math.CreateElement('m',[string]$pair[0],$mUri)
     $e=$math.CreateElement('m','e',$mUri);[void]$e.AppendChild($op);[void]$lim.AppendChild($e)
     $bound=$math.CreateElement('m','lim',$mUri)
     foreach($child in @($pair[1].ChildNodes)){[void]$bound.AppendChild($child.CloneNode($true))}
     [void]$lim.AppendChild($bound);$op=$lim
    }
   }
   $parent=$nary.ParentNode
   [void]$parent.InsertBefore($op,$nary)
   foreach($child in @($nary.SelectSingleNode('m:e',$mns).ChildNodes)){[void]$parent.InsertBefore($child.CloneNode($true),$nary)}
   [void]$parent.RemoveChild($nary)
  }
  $body=$shape.SelectSingleNode('p:txBody',$ns)
  $body.InnerXml='<a:bodyPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" wrap="square" anchor="ctr"/><a:lstStyle xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/><a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:pPr algn="l"><a:defRPr sz="'+[string]([int]($item.size*75))+'"/></a:pPr><a14:m xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main">'+$math.DocumentElement.OuterXml+'</a14:m><a:endParaRPr sz="'+[string]([int]($item.size*75))+'"/></a:p>'
  $entry.Delete();$newEntry=$zip.CreateEntry("ppt/slides/slide$($item.slide).xml")
  $writer=[System.IO.StreamWriter]::new($newEntry.Open(),[System.Text.UTF8Encoding]::new($false));$writer.Write($xml.OuterXml);$writer.Close()
 }
} finally {$zip.Dispose()}
Write-Output "Inserted $($items.Count) native Office Math equations."
