#Requires -Version 5.1
# Sartor for Windows: gets what is missing, starts Sartor and opens the browser.
# What it does, step by step: docs/dev/starters.md. That page is the contract; change it first.
#
# Written for Windows PowerShell 5.1, and plain ASCII: 5.1 reads a script without a byte-order
# mark in the computer's old code page.
param([string]$Command = '', [string]$File = '')

# The one line a release changes. It is also the image's tag.
$Version = '1.0.9'

$Repository = 'ghcr.io/take-tempo-public/sartor'
$DownloadPage = 'https://github.com/containers/podman/releases/latest'
$FirstPort = 5000
$LastPort = 65535
$MorePorts = 20

# The page's messages: exit code (0 where the starter goes on), then the words.
$Messages = @{
    'floor' = @(10, 'Sartor needs {floor} or newer. This computer has {found}.')
    'engine-ask' = @(0, 'Sartor runs inside Podman, a free program that is not on this computer yet. Get it now? (y/n)')
    'engine-none' = @(11, 'Sartor cannot run without Podman. Start this again when you want to install it.')
    'engine-page' = @(11, 'The Podman download page is open in your browser. Download {asset}, install it, close this window, then start Sartor again.')
    'engine-old' = @(11, 'Podman no longer makes a version for {found}, so Sartor cannot install it here. If you already have Podman or Docker, start it and try again.')
    'engine-down' = @(12, '{engine} is installed but does not answer: {detail}')
    'machine-new' = @(0, 'Setting up Podman for the first time. This downloads a few files and can take several minutes.')
    'machine-up' = @(0, 'Starting Podman.')
    'wsl-ask' = @(0, 'Podman could not finish its setup. Windows may be missing a part called WSL. Install it now? Windows will ask for an administrator. (y/n)')
    'wsl-restart' = @(13, 'Restart Windows when the WSL setup has finished, then start Sartor again.')
    'foreign' = @(14, 'Another container named sartor is already here, and this starter did not make it. Rename or remove it, then start Sartor again.')
    'image-get' = @(0, 'Downloading Sartor {version}. This can take several minutes.')
    'image-failed' = @(15, 'Sartor could not be downloaded: {detail}')
    'image-missing' = @(15, 'The image {image} is not on this computer.')
    'volume-failed' = @(16, 'The place for your data could not be made: {detail}')
    'key-ask' = @(0, 'Paste your Anthropic API key and press Enter. It stays hidden. Press Enter alone to try Sartor without one.')
    'key-bad' = @(17, 'That does not look like an API key. It is one line with no spaces.')
    'key-failed' = @(17, 'The key could not be saved: {detail}')
    'key-saved' = @(0, 'The key is saved on this computer, with your Sartor data.')
    'demo' = @(0, 'Demo mode: the AI answers are examples, and nothing is sent. To use a real key, choose key.')
    'port-moved' = @(0, 'Port {old} is in use by another program, so Sartor uses {port}.')
    'port-none' = @(18, 'No free port was found between {first} and {last}.')
    'starting' = @(0, 'Starting Sartor.')
    'start-failed' = @(19, 'Sartor did not start: {detail}')
    'start-slow' = @(19, 'Sartor started but did not answer within {seconds} seconds.')
    'running' = @(0, 'Sartor is already running at http://localhost:{port}')
    'ready' = @(0, 'Sartor is ready at http://localhost:{port}')
    'icon-failed' = @(0, 'The Sartor icon could not be made: {detail}')
    'menu-ask' = @(0, 'Type {commands}, or press Enter alone to close this window. Closing it does not stop Sartor.')
    'stopped' = @(0, 'Sartor is stopped. Your data is kept.')
    'not-running' = @(0, 'Sartor is not running.')
    'update-ask' = @(0, 'Sartor will change from {old} to {new}. Your data is backed up first. Go on? (y/n)')
    'update-no' = @(20, 'Nothing was changed. The earlier Sartor is not on this computer, so it was not started.')
    'backup-start' = @(0, 'Making a backup. Sartor stops for a moment.')
    'backup-done' = @(0, 'Your backup is {path}. It holds your resume data but not your API key. If this folder is copied to a cloud service, the backup is too.')
    'backup-failed' = @(21, 'The backup was not made: {detail}')
    'backup-nothing' = @(21, 'There is no Sartor data on this computer to back up.')
    'restore-ask' = @(0, 'This replaces all Sartor data on this computer with the backup. A backup of what is here now is made first. Type yes to go on.')
    'restore-no' = @(22, 'Nothing was changed.')
    'restore-missing' = @(22, 'There is no file {path}')
    'restore-bad' = @(22, 'The backup could not be restored: {detail}')
    'restore-half' = @(22, 'The restore stopped partway, so your data here may not be complete: {detail}. Run restore again, with this backup or another: {path}')
    'restore-done' = @(0, 'Your data is restored.')
    'restore-key' = @(0, 'A backup never holds your API key, so please enter it again.')
}

# --- output and answers

function Show-Message([string]$Id, [hashtable]$Fields = @{}) {
    $words = $Messages[$Id][1]
    foreach ($name in $Fields.Keys) { $words = $words.Replace("{$name}", [string]$Fields[$name]) }
    Write-Host $words
}

# Ends the command: the message, then its exit code. Invoke-Starter catches it.
function Stop-Starter([string]$Id, [hashtable]$Fields = @{}) {
    Show-Message $Id $Fields
    Exit-Starter $Id
}

# The same, for a message that was already shown.
function Exit-Starter([string]$Id) {
    $script:StopCode = $Messages[$Id][0]
    throw (New-Object System.OperationCanceledException $Id)
}

function Read-Answer {
    if ([Console]::IsInputRedirected) { return ([string][Console]::In.ReadLine()).Trim() }
    return ([string](Read-Host)).Trim()
}

function Read-Yes { return (Read-Answer) -match '^(y|yes)$' }

function Read-Hidden {
    if ([Console]::IsInputRedirected) { return ([string][Console]::In.ReadLine()).Trim() }
    $typed = Read-Host -AsSecureString
    $memory = [Runtime.InteropServices.Marshal]::SecureStringToGlobalAllocUnicode($typed)
    try { $text = [Runtime.InteropServices.Marshal]::PtrToStringUni($memory) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeGlobalAllocUnicode($memory) }
    # A console that does not paste on Ctrl+V hands over the keystroke itself, as character 22.
    if ($text -eq [string][char]22) { $text = [string](Get-Clipboard -Raw) }
    return $text.Trim()
}

function Open-Page([string]$Address) {
    if ($env:SARTOR_STARTER_OPEN) {
        [IO.File]::AppendAllText($env:SARTOR_STARTER_OPEN, "$Address`n")
        return
    }
    # The address is in the message too, so a computer without a browser setting is no failure.
    try { Start-Process $Address } catch { }
}

# --- settings

function Get-Folder([string]$Override, [string]$Default) {
    if ($Override) { return [IO.Path]::GetFullPath($Override) }
    return $Default
}

$HomeFolder = Get-Folder $env:SARTOR_STARTER_HOME (Join-Path $env:LOCALAPPDATA 'Sartor Starter')
$SettingsFile = Join-Path $HomeFolder 'settings.txt'

function Read-Settings {
    $found = @{ version = ''; image = ''; override = ''; port = $FirstPort; mode = 'key' }
    try {
        # Not Get-Content: it guesses the encoding from the first bytes.
        $text = (New-Object Text.UTF8Encoding $false).GetString([IO.File]::ReadAllBytes($SettingsFile))
    } catch { return $found }
    foreach ($line in $text -split "`r?`n") {
        $name, $value = $line -split '=', 2
        if (-not $value) { continue }
        if (@('version', 'image', 'override') -ccontains $name) {
            if ($value -match '^\S+$') { $found[$name] = $value }
        } elseif ($name -ceq 'port') {
            $port = 0
            if ([int]::TryParse($value, [ref]$port) -and $port -ge 1 -and $port -le $LastPort) {
                $found.port = $port
            }
        } elseif ($name -ceq 'mode' -and @('key', 'demo') -ccontains $value) {
            $found.mode = $value
        }
    }
    return $found
}

# Whole to a second name, then in place of the first: a stop halfway leaves the old file.
function Save-Settings {
    $lines = foreach ($name in 'version', 'image', 'override', 'port', 'mode') {
        if ($Settings[$name]) { "$name=$($Settings[$name])" }
    }
    [void][IO.Directory]::CreateDirectory($HomeFolder)
    [IO.File]::WriteAllText("$SettingsFile.new", ($lines -join "`n") + "`n")
    if (Test-Path -LiteralPath $SettingsFile) {
        [IO.File]::Replace("$SettingsFile.new", $SettingsFile, [NullString]::Value)
    } else {
        [IO.File]::Move("$SettingsFile.new", $SettingsFile)
    }
}

# --- the engine

# One engine call. Code is its exit code, Out its standard output, and Last its last words, for a
# message. -Show prints everything as it comes, for the calls that take minutes. -Text is given to
# it on standard input.
function Invoke-Engine([string[]]$Arguments, [switch]$Show, [string]$Text) {
    $lines = New-Object Collections.Generic.List[string]
    $out = New-Object Collections.Generic.List[string]
    $keep = {
        $line = [string]$_
        # What a program writes to standard error arrives as an error record.
        if ($_ -isnot [Management.Automation.ErrorRecord]) { $out.Add($line) }
        $lines.Add($line)
        if ($Show) { Write-Host $line }
    }
    if ($Text) { $Text | & $Engine @Arguments 2>&1 | ForEach-Object $keep }
    else { & $Engine @Arguments 2>&1 | ForEach-Object $keep }
    $code = $LASTEXITCODE
    # Docker ends an error with a line that only says how to get help, and tar with one that only
    # says that it stops.
    $noise = '--help|^tar: (Exiting with failure|Error is not recoverable)'
    $said = @($lines | Where-Object { $_.Trim() -and $_ -notmatch $noise })
    $last = "it gave no reason (exit code $code)"
    if ($said.Count) { $last = $said[-1].Trim() }
    return [pscustomobject]@{ Code = $code; Out = ($out -join "`n"); All = ($lines -join "`n"); Last = $last }
}

# The engine programs on this computer, in the page's order.
function Find-Engines {
    if ($env:SARTOR_STARTER_ENGINE -eq 'none') { return }
    if ($env:SARTOR_STARTER_ENGINE) { return $env:SARTOR_STARTER_ENGINE }
    foreach ($name in 'podman', 'docker') {
        $found = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue
        if ($found) { @($found)[0].Path }
    }
}

function Get-EngineName([string]$Program) {
    if ([IO.Path]::GetFileNameWithoutExtension($Program) -eq 'docker') { return 'Docker' }
    return 'Podman'
}

# Uses the first engine that answers. Says whether there is one; $script:Down is what the first of
# the others said.
function Select-Engine {
    $script:Down = $null
    foreach ($program in $EnginesHere) {
        $script:Engine = $program
        $info = Invoke-Engine 'info'
        if ($info.Code -eq 0) { return $true }
        if (-not $script:Down) { $script:Down = $info.Last }
    }
    return $false
}

function Initialize-Engine {
    $script:EnginesHere = @(Find-Engines)
    if (-not $EnginesHere.Count) { Get-NewEngine }
    if (Select-Engine) { return }
    $script:Engine = $EnginesHere[0]
    $name = Get-EngineName $Engine
    # Docker has no such machine: the person starts it.
    if ($name -eq 'Docker') { Stop-Starter 'engine-down' @{ engine = $name; detail = $Down } }

    $list = Invoke-Engine 'machine', 'list', '--format', '{{.Name}}'
    if ($list.Code -ne 0) { Stop-Starter 'engine-down' @{ engine = $name; detail = $list.Last } }
    if (-not $list.Out.Trim()) {
        Show-Message 'machine-new'
        $made = Invoke-Engine 'machine', 'init' -Show
        if ($made.Code -ne 0) {
            Show-Message 'wsl-ask'
            if (Read-Yes) { Install-Wsl $made.Last }
            Stop-Starter 'engine-down' @{ engine = $name; detail = $made.Last }
        }
    }
    Show-Message 'machine-up'
    $started = Invoke-Engine 'machine', 'start' -Show
    $info = Invoke-Engine 'info'
    if ($info.Code -eq 0) { return }
    $detail = $info.Last
    if ($started.Code -ne 0) { $detail = $started.Last }
    Stop-Starter 'engine-down' @{ engine = $name; detail = $detail }
}

# No engine here. Podman documents no command that runs its Windows installer, so this opens the
# download page and names the file.
function Get-NewEngine {
    # Windows 11 begins at build 22000, and Podman 6 needs it.
    if ($SystemVersion.Build -lt 22000) { Stop-Starter 'engine-old' @{ found = 'Windows 10' } }
    Show-Message 'engine-ask'
    if (-not (Read-Yes)) { Stop-Starter 'engine-none' }
    Open-Page $DownloadPage
    Stop-Starter 'engine-page' @{ asset = "podman-installer-windows-$SystemKind.msi" }
}

function Install-Wsl([string]$Reason) {
    if ($env:SARTOR_STARTER_OPEN) { Open-Page 'wsl --install' }
    else {
        try { Start-Process 'wsl.exe' -ArgumentList '--install' -Verb RunAs -Wait -ErrorAction Stop }
        catch { Stop-Starter 'engine-down' @{ engine = 'Podman'; detail = $Reason } }
    }
    Stop-Starter 'wsl-restart'
}

# --- our container

# '' when there is none, else its state: running, exited, created ... Ends the command when a
# container of that name is not ours.
function Get-AppState {
    $found = Invoke-Engine 'container', 'inspect', '-f', '{{.State.Status}}/{{.Config.Labels}}', 'sartor'
    if ($found.Code -ne 0) { return '' }
    if ($found.Out -notmatch 'app\.sartor\.starter:1[ \]]') { Stop-Starter 'foreign' }
    return ($found.Out.Trim() -split '/', 2)[0]
}

# Does Sartor answer on this port? Asked without the computer's proxy, which may not know this
# computer's own addresses.
function Test-Answer([int]$Port) {
    $response = $null
    try {
        $request = [Net.WebRequest]::Create("http://127.0.0.1:$Port/healthz")
        $request.Proxy = $null
        $request.Timeout = 2000
        $request.ReadWriteTimeout = 2000
        $response = $request.GetResponse()
        $body = (New-Object IO.StreamReader $response.GetResponseStream()).ReadToEnd()
        return (ConvertFrom-Json $body).app -ceq 'sartor'
    } catch { return $false }
    finally { if ($response) { $response.Close() } }
}

# Does anything accept a connection there? The browser may try either address for localhost.
function Test-PortTaken([int]$Port) {
    foreach ($address in [Net.IPAddress]::Loopback, [Net.IPAddress]::IPv6Loopback) {
        $client = $null
        try {
            $client = New-Object Net.Sockets.TcpClient $address.AddressFamily
            # Windows takes 2 seconds to say that nothing listens; something that does is at once.
            $wait = $client.BeginConnect($address, $Port, $null, $null)
            if ($wait.AsyncWaitHandle.WaitOne(300)) {
                $client.EndConnect($wait)
                return $true
            }
        } catch { }  # refused, or a computer without IPv6
        finally { if ($client) { $client.Close() } }
    }
    return $false
}

# The first free port from $From on, up to the last one the page allows.
function Find-Port([int]$From, [int]$Last) {
    for ($port = $From; $port -le $Last; $port++) {
        if (-not (Test-PortTaken $port)) { return $port }
    }
    Stop-Starter 'port-none' @{ first = $Settings.port; last = $Last }
}

# --- the image, the volume and the key

function Get-WantedImage {
    if ($env:SARTOR_IMAGE -eq 'published') { $Settings.override = '' }
    elseif ($env:SARTOR_IMAGE) { $Settings.override = $env:SARTOR_IMAGE.Trim() }
    if ($Settings.override) { return $Settings.override }
    return "${Repository}:$Version"
}

function Get-ImageLabel([string]$Image) {
    if ($Image.StartsWith("${Repository}:")) { return $Image.Substring($Repository.Length + 1) }
    return $Image
}

function Test-Image([string]$Image) { return (Invoke-Engine 'image', 'inspect', $Image).Code -eq 0 }

function Initialize-Image([string]$Image) {
    if (Test-Image $Image) { return }
    if ($Settings.override -or -not $Image.StartsWith("${Repository}:")) {
        Stop-Starter 'image-missing' @{ image = $Image }
    }
    Show-Message 'image-get' @{ version = (Get-ImageLabel $Image) }
    $got = Invoke-Engine 'pull', $Image -Show
    if ($got.Code -ne 0) { Stop-Starter 'image-failed' @{ detail = $got.Last } }
}

function Test-Volume { return (Invoke-Engine 'volume', 'inspect', 'sartor-data').Code -eq 0 }

function Initialize-Volume {
    if (Test-Volume) { return }
    $made = Invoke-Engine 'volume', 'create', 'sartor-data'
    if ($made.Code -ne 0) { Stop-Starter 'volume-failed' @{ detail = $made.Last } }
}

# Asks for a key and saves it, or sets demo mode when there is no answer.
function Request-Key([string]$Image) {
    $save = 'run', '--rm', '-i', '-v', 'sartor-data:/data', $Image, 'python', '-m', 'save_key'
    for ($try = 1; $try -le 3; $try++) {
        Show-Message 'key-ask'
        $key = Read-Hidden
        if (-not $key) {
            $Settings.mode = 'demo'
            Show-Message 'demo'
            return
        }
        # On standard input only: an argument or a setting could be read back.
        $saved = Invoke-Engine $save -Text $key
        $key = $null
        if ($saved.Code -eq 0) {
            $Settings.mode = 'key'
            Show-Message 'key-saved'
            return
        }
        if ($saved.Code -ne 3) { Stop-Starter 'key-failed' @{ detail = $saved.Last } }
        if ($try -lt 3) { Show-Message 'key-bad' }
    }
    Stop-Starter 'key-bad'
}

function Initialize-Key([string]$Image) {
    if ($Settings.mode -eq 'demo') {
        Show-Message 'demo'
        return
    }
    $check = Invoke-Engine 'run', '--rm', '-v', 'sartor-data:/data', $Image, 'test', '-s', '/data/.api_key'
    if ($check.Code -eq 1) { Request-Key $Image }
    elseif ($check.Code -ne 0) { Stop-Starter 'key-failed' @{ detail = $check.Last } }
}

# --- starting

function Stop-WithLogs([string]$Id, [hashtable]$Fields) {
    $logs = Invoke-Engine 'logs', '--tail', '20', 'sartor'
    if ($logs.Code -eq 0) {
        Write-Host $logs.All
        if (-not $Fields.Count) { $Fields.detail = $logs.Last }
    } elseif (-not $Fields.Count) { $Fields.detail = 'it stopped at once' }
    Stop-Starter $Id $Fields
}

function Remove-App {
    $removed = Invoke-Engine 'rm', 'sartor'
    if ($removed.Code -ne 0) { Stop-Starter 'start-failed' @{ detail = $removed.Last } }
}

function New-App([string]$Image, [int]$Port) {
    $call = 'run', '-d', '--name', 'sartor', '--label', 'app.sartor.starter=1',
        '-p', "127.0.0.1:${Port}:5000", '-v', 'sartor-data:/data'
    if ($Settings.mode -eq 'demo') { $call += '-e', 'SARTOR_DEMO=1' }
    return Invoke-Engine ($call + $Image)
}

# Steps 9 to 12: the port, a new container, the wait, then what is remembered.
function Start-App([string]$Image, [string]$State, [bool]$KeepCopy = $false) {
    if ($State -eq 'running') {
        $stopped = Invoke-Engine 'stop', 'sartor'
        if ($stopped.Code -ne 0) { Stop-Starter 'start-failed' @{ detail = $stopped.Last } }
    }
    $last = [Math]::Min($Settings.port + $MorePorts, $LastPort)
    $port = Find-Port $Settings.port $last
    if ($port -ne $Settings.port) { Show-Message 'port-moved' @{ old = $Settings.port; port = $port } }

    if ($State) { Remove-App }
    Show-Message 'starting'
    $run = New-App $Image $port
    # The engine can refuse a port on which nothing answers: Windows keeps some for itself.
    if ($run.Code -ne 0 -and $run.All -match 'already in use|already allocated|not available|forbidden|\bbind\b') {
        $next = Find-Port ($port + 1) $last
        Show-Message 'port-moved' @{ old = $port; port = $next }
        $port = $next
        # A container that could not have its port may have been made all the same.
        if (Get-AppState) { Remove-App }
        $run = New-App $Image $port
    }
    if ($run.Code -ne 0) { Stop-Starter 'start-failed' @{ detail = $run.Last } }

    $seconds = 120
    if ($env:SARTOR_STARTER_WAIT) { $seconds = [int]$env:SARTOR_STARTER_WAIT }
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $look = 3
    while (-not (Test-Answer $port)) {
        if ($clock.Elapsed.TotalSeconds -ge $look) {
            if ((Get-AppState) -ne 'running') { Stop-WithLogs 'start-failed' @{} }
            $look = $clock.Elapsed.TotalSeconds + 3
        }
        if ($clock.Elapsed.TotalSeconds -ge $seconds) {
            Stop-WithLogs 'start-slow' @{ seconds = $seconds }
        }
        Start-Sleep -Milliseconds 500
    }

    $Settings.version = $Version
    $Settings.image = $Image
    $Settings.port = $port
    Save-Settings
    Save-Copy $KeepCopy
    Open-Page "http://localhost:$port"
    Show-Message 'ready' @{ port = $port }
}

# The icon runs a saved copy of this file, because the one the person downloaded may go.
function Save-Copy([bool]$KeepCopy) {
    $copy = Join-Path $HomeFolder 'sartor-windows.ps1'
    $here = Test-Path -LiteralPath $copy
    if ($copy -ne $PSCommandPath -and -not ($here -and $KeepCopy)) {
        Copy-Item -LiteralPath $PSCommandPath -Destination $copy -Force -ErrorAction Stop
    }
    # The app runs by now, so an icon that Windows refuses is said and no more.
    try {
        $desktop = Get-Folder $env:SARTOR_STARTER_DESKTOP ([Environment]::GetFolderPath('Desktop'))
        $icon = Join-Path $desktop 'Sartor.lnk'
        if (Test-Path -LiteralPath $icon) { return }
        $link = (New-Object -ComObject WScript.Shell).CreateShortcut($icon)
        $link.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $link.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$copy`" menu"
        $link.WorkingDirectory = $HomeFolder
        $link.Description = 'Start Sartor'
        $link.Save()
    } catch { Show-Message 'icon-failed' @{ detail = $_.Exception.Message } }
}

# --- backups

function Get-BackupFolder {
    $own = [Environment]::GetFolderPath('MyDocuments')
    return Join-Path (Get-Folder $env:SARTOR_STARTER_DOCUMENTS $own) 'Sartor backups'
}

function Remove-Helpers { [void](Invoke-Engine 'rm', '-f', 'sartor-backup', 'sartor-restore') }

# One engine call that names a file of this computer, made from inside its folder.
function Invoke-EngineIn([string]$Folder, [string[]]$Arguments) {
    Push-Location -LiteralPath $Folder -ErrorAction Stop
    try { return Invoke-Engine $Arguments } finally { Pop-Location }
}

# Makes a backup and gives back its path. It leaves the app stopped. When it fails, the app runs
# again if it ran, and the command ends.
function Backup-Data([string]$State) {
    $image = $Settings.image
    if (-not $image -or -not (Test-Image $image)) {
        $image = Get-WantedImage
        Initialize-Image $image
    }
    Show-Message 'backup-start'
    $left = $State
    try {
        $folder = Get-BackupFolder
        [void][IO.Directory]::CreateDirectory($folder)
        if ($State -eq 'running') {
            $stopped = Invoke-Engine 'stop', 'sartor'
            if ($stopped.Code -ne 0) { throw $stopped.Last }
            $left = 'exited'
        }
        Remove-Helpers
        try { $path = Copy-DataOut $image $folder } finally { Remove-Helpers }
    } catch { Stop-AsItWas 'backup-failed' @{ detail = $_.Exception.Message } $State $left }
    Show-Message 'backup-done' @{ path = $path }
    return $path
}

# The name ends in .partial until the file is whole.
function Copy-DataOut([string]$Image, [string]$Folder) {
    # Two backups in one second would have one name.
    while ($true) {
        $name = 'sartor-backup-{0}.tar' -f [DateTime]::Now.ToString('yyyy-MM-dd-HHmmss', [Globalization.CultureInfo]::InvariantCulture)
        $path = Join-Path $Folder $name
        if (-not (Test-Path -LiteralPath $path)) { break }
        Start-Sleep -Seconds 1
    }
    $made = Invoke-Engine 'run', '--name', 'sartor-backup', '-v', 'sartor-data:/data:ro', $Image, 'tar', '-C', '/data',
        '--exclude=./.api_key', '--exclude=./sartor-instance.json', '-cf', '/tmp/sartor-backup.tar', '.'
    if ($made.Code -ne 0) { throw $made.Last }
    try {
        $copied = Invoke-EngineIn $Folder 'cp', 'sartor-backup:/tmp/sartor-backup.tar', "./$name.partial"
        if ($copied.Code -ne 0) { throw $copied.Last }
        $file = New-Object IO.FileInfo "$path.partial"
        if (-not $file.Exists -or $file.Length -eq 0) { throw "no whole file arrived in $Folder" }
        $file.MoveTo($path)
    } finally {
        Remove-Item -LiteralPath "$path.partial" -Force -ErrorAction SilentlyContinue
    }
    return $path
}

# A command that changed no data and cannot go on: the message, the app again if it ran and is
# stopped, and the end.
function Stop-AsItWas([string]$Id, [hashtable]$Fields, [string]$Before, [string]$Now) {
    Show-Message $Id $Fields
    Restart-App $Before $Now
    Exit-Starter $Id
}

function Restart-App([string]$Before, [string]$Now) {
    if ($Before -ne 'running' -or $Now -eq 'running') { return }
    $image = $Settings.image
    if (-not $image) { $image = Get-WantedImage }
    Start-App $image $Now $true
}

# The file a person means. One dropped into a console window comes in quotes.
function Find-Backup([string]$Name) {
    $Name = $Name.Trim('"', "'", ' ')
    $places = @($Name)
    if ($Name -notmatch '[\\/:]') { $places += Join-Path (Get-BackupFolder) $Name }
    foreach ($place in $places) {
        # A name that Windows does not allow is an error here, and no file.
        try {
            if (Test-Path -LiteralPath $place -PathType Leaf -ErrorAction Stop) {
                return (Get-Item -LiteralPath $place -Force -ErrorAction Stop)
            }
        } catch { }
    }
    Stop-Starter 'restore-missing' @{ path = $Name }
}

# Puts the data back from the file. Says how it went: 'done', 'unchanged', or 'half' when it stopped
# partway or may have. $script:Down is the engine's last words.
function Restore-Data([string]$Image, [IO.FileInfo]$File) {
    $command = 'set -e; if tar -tf /tmp/sartor-restore.tar ./db/resume.sqlite; then find /data -mindepth 1 -delete; code=4; if tar -C /data --numeric-owner -xpf /tmp/sartor-restore.tar; then code=0; fi; rm -rf /data/.api_key /data/sartor-instance.json; exit $code; else exit 3; fi'
    Remove-Helpers
    try {
        $step = Invoke-Engine 'create', '--name', 'sartor-restore', '--user', '0', '-v', 'sartor-data:/data', $Image, 'sh', '-c', $command
        if ($step.Code -eq 0) {
            $step = Invoke-EngineIn $File.DirectoryName 'cp', "./$($File.Name)", 'sartor-restore:/tmp/sartor-restore.tar'
        }
        $script:Down = $step.Last
        if ($step.Code -ne 0) { return 'unchanged' }
        $step = Invoke-Engine 'start', '-a', 'sartor-restore'
        $script:Down = $step.Last
        if ($step.Code -eq 0) { return 'done' }
        if ($step.Code -eq 3) { return 'unchanged' }
        return 'half'
    } finally { Remove-Helpers }
}

# --- the commands

function Assert-Floor {
    # Windows 10 and 11 are both 10.0, so the build number decides.
    if ($SystemVersion -lt [version]'10.0.19045') {
        $floor = 'Windows 10 22H2 (build 19045)'
        Stop-Starter 'floor' @{ floor = $floor; found = "Windows version $SystemVersion" }
    }
}

function Invoke-Start {
    Assert-Floor
    $image = Get-WantedImage
    Initialize-Engine
    $state = Get-AppState
    $declined = $false
    if ($Settings.image -and $Settings.image -cne $image) {
        $change = @{ old = (Get-ImageLabel $Settings.image); new = (Get-ImageLabel $image) }
        Show-Message 'update-ask' $change
        if (Read-Yes) {
            Update-App $image $state
            return
        } elseif (Test-Image $Settings.image) {
            $image = $Settings.image
            $declined = $true
        } else { Stop-Starter 'update-no' }
    }
    if ($state -eq 'running' -and $Settings.image -ceq $image -and (Test-Answer $Settings.port)) {
        Show-Message 'running' @{ port = $Settings.port }
        Open-Page "http://localhost:$($Settings.port)"
        return
    }
    if (-not $declined) { Initialize-Image $image }
    Initialize-Volume
    Initialize-Key $image
    Start-App $image $state $declined
}

# The image comes first, so that a download that fails stops nothing.
function Update-App([string]$Image, [string]$State) {
    Initialize-Image $Image
    if (Test-Volume) {
        [void](Backup-Data $State)
        if ($State) { $State = 'exited' }
    } else { Initialize-Volume }
    Initialize-Key $Image
    Start-App $Image $State
}

function Invoke-Update {
    Assert-Floor
    $image = Get-WantedImage
    Initialize-Engine
    Update-App $image (Get-AppState)
}

function Invoke-Backup {
    [void](Get-WantedImage)
    Initialize-Engine
    $state = Get-AppState
    if (-not (Test-Volume)) { Stop-Starter 'backup-nothing' }
    [void](Backup-Data $state)
    Restart-App $state 'exited'
}

function Invoke-Restore([string]$Name) {
    $file = Find-Backup $Name
    $image = Get-WantedImage
    Initialize-Engine
    $before = Get-AppState
    $state = $before
    $safe = $file.FullName
    if (Test-Volume) {
        Show-Message 'restore-ask'
        if ((Read-Answer) -cne 'yes') { Stop-Starter 'restore-no' }
        Initialize-Image $image
        $safe = Backup-Data $before
        if ($state) { $state = 'exited' }
    } else {
        Initialize-Image $image
        Initialize-Volume
    }
    $how = Restore-Data $image $file
    if ($how -eq 'half') { Stop-Starter 'restore-half' @{ detail = $Down; path = $safe } }
    if ($how -ne 'done') { Stop-AsItWas 'restore-bad' @{ detail = $Down } $before $state }
    Show-Message 'restore-done'
    if ($Settings.mode -ne 'demo') { Show-Message 'restore-key' }
    Initialize-Key $image
    Start-App $image $state
}

function Invoke-Stop {
    $script:EnginesHere = @(Find-Engines)
    if (-not (Select-Engine) -or (Get-AppState) -ne 'running') {
        Show-Message 'not-running'
        return
    }
    $stopped = Invoke-Engine 'stop', 'sartor'
    if ($stopped.Code -ne 0) { throw $stopped.Last }
    Show-Message 'stopped'
}

function Invoke-Key {
    $wanted = Get-WantedImage
    $image = $Settings.image
    if (-not $image) { $image = $wanted }
    Initialize-Engine
    $state = Get-AppState
    Initialize-Image $image
    Initialize-Volume
    $before = $Settings.mode
    Request-Key $image
    Save-Settings
    # Demo mode is a setting of the container. A key is read from its file at each AI step.
    if ($Settings.mode -ne $before -and $state -eq 'running') { Start-App $image $state $true }
}

$Commands = [ordered]@{
    'menu' = 'start Sartor, then offer the other commands (what the icon runs)'
    'stop' = 'stop Sartor and keep everything'
    'key' = 'enter an API key, in place of any saved one'
    'backup' = 'save a copy of your data in your Documents folder'
    'restore' = 'put a backup back: type restore, a space, and the name of the file'
    'update' = 'make a backup, then start this version of Sartor anew'
    'help' = 'show this list'
}

function Show-Help {
    Write-Host 'With no command, this starts Sartor and opens it in your browser. The commands:'
    foreach ($name in $Commands.Keys) { Write-Host ('  {0,-9}{1}' -f $name, $Commands[$name]) }
}

# Runs one command, given with the file after it for `restore`, and gives back its exit code. Every
# message has been printed by then.
function Invoke-Starter([string]$Line) {
    $word, $rest = $Line.Trim() -split '\s+', 2
    # Only `restore` has a file after it, and it always has.
    if ([bool]$rest -ne ($word -ceq 'restore')) { $word = 'wrong' }
    $script:StopCode = 1
    # Fresh for each command, so that one that failed halfway leaves nothing behind for the next.
    $script:Settings = Read-Settings
    try {
        switch -CaseSensitive ($word) {
            '' { Invoke-Start }
            'stop' { Invoke-Stop }
            'key' { Invoke-Key }
            'backup' { Invoke-Backup }
            'restore' { Invoke-Restore $rest }
            'update' { Invoke-Update }
            'help' { Show-Help }
            default {
                Show-Help
                return 2
            }
        }
        return 0
    } catch [System.OperationCanceledException] {
        return $script:StopCode
    } catch {
        Write-Host $_.Exception.Message
        return 1
    }
}

function Invoke-Menu {
    $code = Invoke-Starter ''
    $offered = @($Commands.Keys | Where-Object { $_ -ne 'menu' }) -join ', '
    while ($true) {
        Show-Message 'menu-ask' @{ commands = $offered }
        $answer = Read-Answer
        if (-not $answer) { return $code }
        [void](Invoke-Starter $answer)
    }
}

# --- this computer

# A program that writes to standard error is no failure by itself; its exit code says that.
$ErrorActionPreference = 'Continue'
# Without this, 5.1 turns a character it cannot send into a question mark, inside the key too.
$OutputEncoding = New-Object Text.UTF8Encoding $false

if ($env:SARTOR_STARTER_SYSTEM) {
    $kind, $number = $env:SARTOR_STARTER_SYSTEM -split ' ', 2
    $SystemKind = $kind -replace '^windows-', ''
    $SystemVersion = [version]$number
} else {
    $SystemKind = 'amd64'
    if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { $SystemKind = 'arm64' }
    $SystemVersion = [Environment]::OSVersion.Version
}

if ($Command -ceq 'menu') { exit (Invoke-Menu) }
# A path with a space, given without quotes, comes in parts.
exit (Invoke-Starter ((@($Command, $File) + $args) -join ' '))
