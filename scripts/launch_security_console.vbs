Option Explicit

Const HIDDEN_WINDOW = 0

Dim shell, fso, repoRoot, launcherScript, nodeExe, processClass, startupConfig, processId, result

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

repoRoot = fso.GetParentFolderName(WScript.ScriptFullName)
repoRoot = fso.GetParentFolderName(repoRoot)
launcherScript = repoRoot & "\apps\nullclaw-desktop\electron\launchDesktop.cjs"
nodeExe = ResolveNode(shell, fso)

If Not fso.FileExists(launcherScript) Then
  WScript.Quit 2
End If

If Len(nodeExe) = 0 Then
  WScript.Quit 3
End If

Set processClass = GetObject("winmgmts:root\cimv2:Win32_Process")
Set startupConfig = GetObject("winmgmts:root\cimv2:Win32_ProcessStartup").SpawnInstance_
startupConfig.ShowWindow = HIDDEN_WINDOW

result = processClass.Create("""" & nodeExe & """ """ & launcherScript & """ --checkpoint-aware-launch", repoRoot, startupConfig, processId)
If result <> 0 Then
  WScript.Quit result
End If

Function ResolveNode(shellObj, fsoObj)
  Dim programFiles, localAppData, candidates, candidate
  programFiles = shellObj.ExpandEnvironmentStrings("%ProgramFiles%")
  localAppData = shellObj.ExpandEnvironmentStrings("%LOCALAPPDATA%")
  candidates = Array( _
    programFiles & "\nodejs\node.exe", _
    localAppData & "\Programs\nodejs\node.exe" _
  )
  For Each candidate In candidates
    If fsoObj.FileExists(candidate) Then
      ResolveNode = candidate
      Exit Function
    End If
  Next
  ResolveNode = ""
End Function
