$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms.DataVisualization
Add-Type -AssemblyName System.Drawing
$palette = [Drawing.Color]::FromArgb(26,84,134), [Drawing.Color]::FromArgb(174,67,31), [Drawing.Color]::FromArgb(30,113,85), [Drawing.Color]::FromArgb(115,76,153), [Drawing.Color]::FromArgb(91,104,114)

function New-Chart($title, $height) {
    $chart = [Windows.Forms.DataVisualization.Charting.Chart]::new()
    $chart.Width = 1020
    $chart.Height = $height
    $chart.BackColor = [Drawing.Color]::White
    $heading = $chart.Titles.Add($title)
    $heading.Font = [Drawing.Font]::new('Segoe UI', 17, [Drawing.FontStyle]::Bold)
    $heading.ForeColor = [Drawing.Color]::FromArgb(22,39,53)
    $chart
}

function Add-Panel($chart, $name, $xTitle, $yTitle, $xMin, $xMax, $xInterval) {
    $area = $chart.ChartAreas.Add($name)
    $area.AxisX.Title = $xTitle
    $area.AxisY.Title = $yTitle
    $area.AxisX.Minimum = $xMin
    $area.AxisX.Maximum = $xMax
    $area.AxisX.Interval = $xInterval
    $area.AxisY.IsStartedFromZero = $false
    foreach ($axis in $area.AxisX,$area.AxisY) {
        $axis.TitleFont = [Drawing.Font]::new('Segoe UI', 10)
        $axis.LabelStyle.Font = [Drawing.Font]::new('Segoe UI', 10)
        $axis.LineColor = [Drawing.Color]::FromArgb(88,109,125)
        $axis.MajorGrid.LineColor = [Drawing.Color]::FromArgb(222,229,235)
    }
    $area
}

function Add-Line($chart, $panel, $label, $color, $rows, $xKey, $yKey, [double]$scale=1) {
    $trace = $chart.Series.Add("$panel-$yKey")
    $trace.ChartArea = $panel
    $trace.ChartType = 'Line'
    $trace.Color = $color
    $trace.BorderWidth = 3
    $trace.LegendText = $label
    foreach ($row in $rows) {
        $value = [double]$row.$yKey * $scale
        if ($value -gt -999) { [void]$trace.Points.AddXY([double]$row.$xKey, $value) }
    }
    $trace
}

function Add-PanelLegend($chart, $panel, $heightPosition) {
    $legend = $chart.Legends.Add("legend_$panel")
    $legend.DockedToChartArea = $panel
    $legend.Docking = 'Bottom'
    $legend.IsDockedInsideChartArea = $false
    $legend.Font = [Drawing.Font]::new('Segoe UI', 9)
    $legend
}

$sweep = Import-Csv -LiteralPath (Join-Path $PSScriptRoot 'sweep41.csv')
$phaseOffset = 0
$previousPhase = $null
foreach ($row in $sweep) {
    $phase = [double]$row.ratio_phase_deg
    if ($null -ne $previousPhase) {
        if ($phase - $previousPhase -gt 180) { $phaseOffset -= 360 }
        if ($phase - $previousPhase -lt -180) { $phaseOffset += 360 }
    }
    $row | Add-Member -NotePropertyName unwrapped_phase_deg -NotePropertyValue ($phase + $phaseOffset)
    $previousPhase = $phase
}
$xAxis = 'Parasitic series reactance (ohms)'
$chart = New-Chart 'Radiation and feedpoint response at 7.05 MHz' 1040
foreach ($panel in 'gain','frontback','impedance') {
    $label = switch ($panel) {
       'gain' {'Gain at 20 degrees (dBi)'}
       'frontback' {'East minus west (dB)'}
       'impedance' {'Feedpoint Z (ohms)'}
    }
    [void](Add-Panel $chart $panel $xAxis $label -500 500 100)
    [void](Add-PanelLegend $chart $panel)
}
foreach ($spec in @(
    @('gain','East gain',0,'east_dbi'),@('gain','West gain',1,'west_dbi'),
    @('frontback','Positive favors east',2,'east_minus_west_db'),
    @('impedance','Resistance',0,'r_ohm'),@('impedance','Reactance',1,'x_ohm'))) {
    $line = Add-Line $chart $spec[0] $spec[1] $palette[$spec[2]] $sweep 'reactance_ohm' $spec[3]
    $line.Legend = "legend_$($spec[0])"
}
$chart.SaveImage((Join-Path $PSScriptRoot 'sweep_gain_impedance.png'),'Png')
$chart.Dispose()

$chart = New-Chart 'Element currents versus parasitic load' 1100
foreach ($panel in 'currents','ratio','phase') {
    $label = switch ($panel) {
       'currents' {'Peak current (mA)'}
       'ratio' {'Parasitic / driven magnitude'}
       'phase' {'Relative phase (deg)'}
    }
    [void](Add-Panel $chart $panel $xAxis $label -500 500 100)
    [void](Add-PanelLegend $chart $panel)
}
foreach ($spec in @(
    @('currents','Driven real',0,'driven_real_a',1000),@('currents','Driven imaginary',1,'driven_imag_a',1000),
    @('currents','Parasitic real',2,'parasitic_real_a',1000),@('currents','Parasitic imaginary',3,'parasitic_imag_a',1000),
    @('ratio','Current magnitude ratio',0,'ratio_magnitude',1),@('phase','Unwrapped phase',1,'unwrapped_phase_deg',1))) {
    $line = Add-Line $chart $spec[0] $spec[1] $palette[$spec[2]] $sweep 'reactance_ohm' $spec[3] $spec[4]
    $line.Legend = "legend_$($spec[0])"
}
$chart.SaveImage((Join-Path $PSScriptRoot 'sweep_currents.png'),'Png')
$chart.Dispose()

foreach ($name in 'elevation_east','elevation_west','azimuth_at_20') {
    $rows = Import-Csv -LiteralPath (Join-Path $PSScriptRoot "$name.csv")
    if ($name -eq 'azimuth_at_20') {
        $chart = New-Chart 'Azimuth pattern at 20 degrees elevation' 510
        [void](Add-Panel $chart 'cut' 'NEC phi (east = 0, north = 90 degrees)' 'Total gain (dBi)' 0 360 45)
        $xKey = 'phi_deg'
    } else {
        $direction = $name.Split('_')[1]
        $chart = New-Chart "Broadside elevation pattern toward the $direction" 510
        [void](Add-Panel $chart 'cut' 'Elevation above horizon (degrees)' 'Total gain (dBi)' 0 90 15)
        $xKey = 'elevation_deg'
    }
    [void](Add-PanelLegend $chart 'cut')
    foreach ($spec in @(@('single','Single dipole',0),@('unloaded','Unloaded array',1),
                        @('east','East optimum',2),@('west','West optimum',3))) {
        $line = Add-Line $chart 'cut' $spec[1] $palette[$spec[2]] $rows $xKey $spec[0]
        $line.Legend = 'legend_cut'
        if ($spec[0] -eq 'east') { $line.BorderDashStyle = 'Dash' }
        if ($spec[0] -eq 'west') { $line.BorderDashStyle = 'DashDot' }
    }
    $chart.SaveImage((Join-Path $PSScriptRoot "$name.png"),'Png')
    $chart.Dispose()
}
