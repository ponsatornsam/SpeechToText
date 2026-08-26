Set WshShell = WScript.CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Create local launcher with logo icon (in same folder)
Set oLocalLink = WshShell.CreateShortcut(scriptDir & "\Speech-to-Text.lnk")
oLocalLink.TargetPath = scriptDir & "\SpeechToText.bat"
oLocalLink.IconLocation = scriptDir & "\app_icon.ico,0"
oLocalLink.WorkingDirectory = scriptDir
oLocalLink.Description = "Speech to Text (Thai)"
oLocalLink.Save

WScript.Echo "Created Speech-to-Text.lnk with logo in this folder. Use this file to launch (it will show the custom icon)."