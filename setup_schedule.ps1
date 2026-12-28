param(
    [switch]$Elevate
)

$ErrorActionPreference = 'Stop'

$TaskName = 'Korea2027HotelPriceTracker'
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ScriptPath = Join-Path $ProjectDir 'fetch_prices.py'

$Identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$PrincipalObj = New-Object Security.Principal.WindowsPrincipal($Identity)
$IsAdmin = $PrincipalObj.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $IsAdmin) {
    if ($Elevate) {
        Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
        exit 0
    }
    Write-Host "WARNING: Current shell is not elevated (Medium Mandatory Level)." -ForegroundColor Yellow
    Write-Host "Windows Task Scheduler requires Administrator elevation to register '$TaskName' on this PC." -ForegroundColor Yellow
    Write-Host "Double-click '安装6小时定时任务.bat' or run this script from an Administrator PowerShell." -ForegroundColor Cyan
}

$PythonW = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $PythonW) {
    throw 'Could not locate pythonw.exe on PATH.'
}

$CurrentUser = $Identity.Name
$Today = (Get-Date).ToString('yyyy-MM-dd')

function Escape-Xml([string]$s) {
    return [System.Security.SecurityElement]::Escape($s)
}

$XmlContent = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Silent 6-hour live OTA price tracker (00:05/06:05/12:05/18:05) for 2027 Korea Winter Busan and Seoul hotels</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>${Today}T00:05:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
    <CalendarTrigger>
      <StartBoundary>${Today}T06:05:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
    <CalendarTrigger>
      <StartBoundary>${Today}T12:05:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
    <CalendarTrigger>
      <StartBoundary>${Today}T18:05:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$(Escape-Xml $CurrentUser)</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT10M</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>$(Escape-Xml $PythonW)</Command>
      <Arguments>"$(Escape-Xml $ScriptPath)"</Arguments>
      <WorkingDirectory>$(Escape-Xml $ProjectDir)</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"@

$TempXml = Join-Path $env:TEMP "korea_2027_hotel_task.xml"
[System.IO.File]::WriteAllText($TempXml, $XmlContent, [System.Text.Encoding]::Unicode)

try {
    & schtasks.exe /Create /TN $TaskName /XML $TempXml /F
    if ($LASTEXITCODE -ne 0) {
        throw "schtasks /Create failed with exit code $LASTEXITCODE"
    }
    Write-Host "`nScheduled task '$TaskName' registered successfully!" -ForegroundColor Green
    Write-Host "Triggers: Daily 00:05 / 06:05 / 12:05 / 18:05 (silent pythonw.exe, StartWhenAvailable=true)" -ForegroundColor Green
    & schtasks.exe /Query /TN $TaskName /FO LIST
} finally {
    if (Test-Path $TempXml) { Remove-Item $TempXml -Force -ErrorAction SilentlyContinue }
}
