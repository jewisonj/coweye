<#
CowEye data logger (Windows PowerShell).

Records what the head is doing 100 times a second to a CSV file: the command, the motor
output, pack voltage (highest and lowest in each 10 ms), motor amps, position and speed.
Made for checking how far the pack voltage rises during hard stops and reversals.

Use:
  1. Plug the PC into the head board's UART USB socket. Close the Arduino Serial Monitor.
  2. In PowerShell, in this folder:
         powershell -ExecutionPolicy Bypass -File .\coweye_log.ps1
     or name the port:
         powershell -ExecutionPolicy Bypass -File .\coweye_log.ps1 -Port COM5
     add  -Seconds 60  to stop by itself after a minute.
  3. Run the flag. Press Q (or Ctrl+C) to stop. The summary and the file name are printed.

The CSV opens in Excel. Columns:
  ms, target, out, state, vbat_max, vbat_min, amps, pos_turns, turns_per_s, faults, ramp_ms
  target/out are -1000..1000 (percent x 10, negative = left). state: 0 no link, 1 idle,
  2 run, 3 stopped, 4 fault, 5 waiting for zero.
#>
param(
  [string]$Port = "",
  [string]$OutDir = ".",
  [int]$Baud = 115200,
  [int]$Seconds = 0          # stop by itself after this many seconds (0 = until Q is pressed)
)

$inv = [System.Globalization.CultureInfo]::InvariantCulture

if (-not $Port) {
  $ports = @([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object -Unique)
  if ($ports.Count -eq 0) { Write-Host "No COM ports found. Is the head plugged in by its UART USB socket?"; exit 1 }
  if ($ports.Count -eq 1) { $Port = $ports[0] }
  else {
    Write-Host ("COM ports found: " + ($ports -join ", "))
    $Port = Read-Host "Which one is the head"
  }
}

if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }
$file = Join-Path (Resolve-Path $OutDir).Path ("coweye_log_{0:yyyyMMdd_HHmmss}.csv" -f (Get-Date))

$sp = New-Object System.IO.Ports.SerialPort $Port, $Baud, ([System.IO.Ports.Parity]::None), 8, ([System.IO.Ports.StopBits]::One)
$sp.DtrEnable = $false     # do not reset the board when the port opens
$sp.RtsEnable = $false
$sp.NewLine = "`n"
$sp.ReadTimeout = 300
try { $sp.Open() }
catch { Write-Host "Could not open $Port. Close the Arduino Serial Monitor and check the port name. ($($_.Exception.Message))"; exit 1 }

$writer = New-Object System.IO.StreamWriter($file, $false)
$writer.WriteLine("ms,target,out,state,vbat_max,vbat_min,amps,pos_turns,turns_per_s,faults,ramp_ms")

$lines = 0
$peakV = 0.0; $peakMs = 0; $peakOut = 0
$lowV = 1000.0
$restSum = 0.0; $restN = 0
$peakAmps = 0.0
$info = ""
$lastShow = Get-Date
$started = Get-Date
$gotData = $false
$firstData = Get-Date

Write-Host "Logging from $Port to $file"
Write-Host "Press Q to stop."

try {
  Start-Sleep -Milliseconds 300
  $sp.DiscardInBuffer()
  $sp.Write("L")
  while ($true) {
    try {
      if ([Console]::KeyAvailable) {
        $k = [Console]::ReadKey($true)
        if ($k.Key -eq 'Q') { break }
      }
    } catch { }   # no keyboard (run from another program): Ctrl+C or -Seconds still stop it
    if ($Seconds -gt 0 -and $gotData -and ((Get-Date) - $firstData).TotalSeconds -ge $Seconds) { break }
    $line = $null
    try { $line = $sp.ReadLine() } catch [System.TimeoutException] { }
    if ($null -eq $line) {
      if (-not $gotData -and ((Get-Date) - $started).TotalSeconds -gt 4) {
        Write-Host "Nothing from the head yet. Is it powered, on firmware 0.6.0 or later, and is this the right port? Asking again..."
        $sp.Write("L"); $started = Get-Date
      }
      continue
    }
    $line = $line.Trim()
    if ($line.StartsWith("H,fw=")) { $info = $line.Substring(2); Write-Host "Head: $info"; continue }
    if (-not $line.StartsWith("D,")) { continue }
    $f = $line.Substring(2).Split(',')
    if ($f.Count -lt 11) { continue }
    $writer.WriteLine($line.Substring(2))
    if (-not $gotData) { $gotData = $true; $firstData = Get-Date }
    $lines++
    try {
      $ms = [long]$f[0]; $out = [int]$f[2]
      $vmax = [double]::Parse($f[4], $inv); $vmin = [double]::Parse($f[5], $inv)
      $amps = [double]::Parse($f[6], $inv); $speed = [double]::Parse($f[8], $inv)
    } catch { continue }
    if ($vmax -gt $peakV) { $peakV = $vmax; $peakMs = $ms; $peakOut = $out }
    if ($vmin -lt $lowV) { $lowV = $vmin }
    if ($amps -gt $peakAmps) { $peakAmps = $amps }
    if ($out -eq 0 -and [math]::Abs($speed) -lt 0.2) { $restSum += ($vmax + $vmin) / 2; $restN++ }
    if (((Get-Date) - $lastShow).TotalMilliseconds -ge 500) {
      $lastShow = Get-Date
      $rest = 0.0; if ($restN -gt 0) { $rest = $restSum / $restN }
      $msg = "out {0,5}%  pack {1,5:F1} V  peak {2,5:F1} V  rest {3,5:F1} V  {4,5:F1} A  {5} lines   " -f ($out / 10), $vmax, $peakV, $rest, $amps, $lines
      Write-Host ("`r" + $msg) -NoNewline
    }
  }
}
finally {
  try { $sp.Write("l") } catch { }
  Start-Sleep -Milliseconds 100
  try { $sp.Close() } catch { }
  $writer.Close()
  Write-Host ""
  Write-Host "----------------------------------------------"
  if ($lines -eq 0) {
    Write-Host "No data was recorded."
  } else {
    $rest = 0.0; if ($restN -gt 0) { $rest = $restSum / $restN }
    Write-Host ("Lines recorded      : {0}  ({1:F0} s)" -f $lines, ($lines / 100.0))
    if ($restN -gt 0) {
      Write-Host ("Pack at rest        : {0:F1} V" -f $rest)
      Write-Host ("Highest pack voltage: {0:F1} V  ({1:F1} V above rest), at {2} ms with output {3}%" -f $peakV, ($peakV - $rest), $peakMs, ($peakOut / 10))
    } else {
      Write-Host ("Highest pack voltage: {0:F1} V, at {1} ms with output {2}%" -f $peakV, $peakMs, ($peakOut / 10))
    }
    Write-Host ("Lowest pack voltage : {0:F1} V  (dips are smoothed by the capacitor after the diode)" -f $lowV)
    Write-Host ("Highest motor amps  : {0:F1} A (estimate)" -f $peakAmps)
    if ($peakV -ge 33.0) { Write-Host "NOTE: readings stop at about 34 V. The real peak may have been higher." }
  }
  Write-Host "File: $file"
}
