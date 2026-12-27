$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms.DataVisualization
Add-Type -AssemblyName System.Drawing
$palette = [Drawing.Color]::FromArgb(22, 82, 131), [Drawing.Color]::FromArgb(176, 70, 30), [Drawing.Color]::FromArgb(43, 113, 80)

function New-Plot($title, $height) {
    $chart = New-Object Windows.Forms.DataVisualization.Charting.Chart
    $chart.Width = 950
    $chart.Height = $height
    $chart.BackColor = [Drawing.Color]::White
    $heading = $chart.Titles.Add($title)
    $heading.Font = [Drawing.Font]::new('Segoe UI', 17, [Drawing.FontStyle]::Bold)
    $heading.ForeColor = [Drawing.Color]::FromArgb(24, 40, 53)
    $chart
}

function Add-Area($chart, $name, $xTitle, $yTitle, $xMin, $xMax, $xStep, $yMin, $yMax, $yStep) {
    $area = $chart.ChartAreas.Add($name)
    $area.AxisX.Title = $xTitle
    $area.AxisY.Title = $yTitle
    $area.AxisX.Minimum = $xMin
    $area.AxisX.Maximum = $xMax
    $area.AxisX.Interval = $xStep
    $area.AxisY.Minimum = $yMin
    $area.AxisY.Maximum = $yMax
    $area.AxisY.Interval = $yStep
    foreach ($axis in $area.AxisX, $area.AxisY) {
        $axis.TitleFont = [Drawing.Font]::new('Segoe UI', 11)
        $axis.LabelStyle.Font = [Drawing.Font]::new('Segoe UI', 10)
        $axis.MajorGrid.LineColor = [Drawing.Color]::FromArgb(223, 231, 237)
        $axis.LineColor = [Drawing.Color]::FromArgb(91, 109, 122)
    }
    $area
}

function Add-Trace($chart, $areaName, $name, $color, $rows, $xColumn, $yColumn, [switch]$points) {
    $series = $chart.Series.Add($name)
    $series.ChartArea = $areaName
    $series.ChartType = 'Line'
    $series.BorderWidth = 3
    $series.Color = $color
    if ($points) { $series.MarkerStyle = 'Circle'; $series.MarkerSize = 5 }
    foreach ($row in $rows) {
        $gain = [double]$row.$yColumn
        if ($gain -gt -999) { [void]$series.Points.AddXY([double]$row.$xColumn, $gain) }
    }
    $series
}

$sweep = Import-Csv -LiteralPath (Join-Path $PSScriptRoot 'sweep.csv')
$summary = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'summary.json') | ConvertFrom-Json
$chart = New-Plot 'Dipole impedance at 7.05 MHz' 745
[void](Add-Area $chart 'resistance' 'Total wire length (ft)' 'Feedpoint resistance (ohms)' 60 75 2.5 30 120 15)
$reactance = Add-Area $chart 'reactance' 'Total wire length (ft)' 'Feedpoint reactance (ohms)' 60 75 2.5 -200 200 50
$zero = New-Object Windows.Forms.DataVisualization.Charting.StripLine
$zero.IntervalOffset = 0
$zero.BorderColor = [Drawing.Color]::FromArgb(101, 114, 124)
$zero.BorderDashStyle = 'Dash'
$zero.BorderWidth = 1
$reactance.AxisY.StripLines.Add($zero)
[void](Add-Trace $chart 'resistance' 'Resistance' $palette[0] $sweep 'length_ft' 'resistance_ohm' -points)
[void](Add-Trace $chart 'reactance' 'Reactance' $palette[1] $sweep 'length_ft' 'reactance_ohm' -points)
$peak = $chart.Series.Add('41-segment resonance')
$peak.ChartArea = 'reactance'
$peak.ChartType = 'Point'
$peak.MarkerStyle = 'Diamond'
$peak.MarkerSize = 11
$peak.Color = $palette[2]
$point = $summary.bisection41.best
$peakIndex = $peak.Points.AddXY([double]$point.length_ft, [double]$point.reactance_ohm)
$peak.Points[$peakIndex].Label = ('{0:F3} ft' -f $point.length_ft)
$peak.Points[$peakIndex].Font = [Drawing.Font]::new('Segoe UI', 10)
$chart.SaveImage((Join-Path $PSScriptRoot 'impedance_sweep.png'), 'Png')
$chart.Dispose()

foreach ($cutName in 'elevation', 'azimuth_at_20') {
    $rows = Import-Csv -LiteralPath (Join-Path $PSScriptRoot "$cutName.csv")
    if ($cutName -eq 'elevation') {
        $chart = New-Plot 'East broadside elevation pattern' 510
        [void](Add-Area $chart 'pattern' 'Elevation above horizon (degrees)' 'Total gain (dBi)' 0 90 15 -25 10 5)
        $xColumn = 'elevation_deg'
    } else {
        $chart = New-Plot 'Azimuth pattern at 20 degrees elevation' 510
        [void](Add-Area $chart 'pattern' 'NEC phi (degrees, east = 0, north = 90)' 'Total gain (dBi)' 0 360 45 -15 10 5)
        $xColumn = 'phi_deg'
    }
    $legend = $chart.Legends.Add('cases')
    $legend.Docking = 'Bottom'
    $legend.Font = [Drawing.Font]::new('Segoe UI', 10)
    $label = 'Resonant {0:F3} ft, 81 segments' -f $summary.resonant_81.length_ft
    [void](Add-Trace $chart 'pattern' $label $palette[1] $rows $xColumn 'resonant_81')
    $baseline = Add-Trace $chart 'pattern' 'Original 66 ft, 41 segments' $palette[0] $rows $xColumn 'original_66ft_41'
    $baseline.BorderDashStyle = 'Dash'
    $baseline.BorderWidth = 2
    $chart.SaveImage((Join-Path $PSScriptRoot "$cutName.png"), 'Png')
    $chart.Dispose()
}
