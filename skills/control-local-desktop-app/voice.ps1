param([string]$Action = "voices", [string]$Text = "", [int]$Seconds = 8)

Add-Type -AssemblyName System.Speech

if ($Action -eq "voices") {
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $s.GetInstalledVoices() | ForEach-Object { "{0} | {1}" -f $_.VoiceInfo.Name, $_.VoiceInfo.Culture }
    $s.Dispose()
    exit 0
}

if ($Action -eq "say") {
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $s.Volume = 100
    $s.Rate = 1
    $s.Speak($Text)
    $s.Dispose()
    exit 0
}

if ($Action -eq "listen") {
    $r = New-Object System.Speech.Recognition.SpeechRecognitionEngine
    $r.SetInputToDefaultAudioDevice()
    $g = New-Object System.Speech.Recognition.DictationGrammar
    $r.LoadGrammar($g)
    $r.InitialSilenceTimeout = [TimeSpan]::FromSeconds(5)
    $r.BabbleTimeout = [TimeSpan]::FromSeconds(2)
    $r.EndSilenceTimeout = [TimeSpan]::FromSeconds(1)
    $r.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromSeconds(1)
    try {
        $res = $r.Recognize([TimeSpan]::FromSeconds($Seconds))
        if ($res) { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Write-Output $res.Text }
        else { Write-Output "" }
    } catch {
        [Console]::Error.WriteLine($_.Exception.Message)
        exit 2
    } finally {
        $r.Dispose()
    }
    exit 0
}

Write-Output "usage: voice.ps1 voices | say -Text '...' | listen -Seconds 8"
