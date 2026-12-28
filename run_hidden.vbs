Option Explicit
Dim fso, shell, baseDir, cmd
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = baseDir
cmd = "pythonw.exe """ & baseDir & "\fetch_prices.py"""
shell.Run cmd, 0, False
