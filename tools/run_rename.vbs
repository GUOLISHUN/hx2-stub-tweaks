Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
root = fso.GetParentFolderName(here)
py = root & "\Runtime\python\python.exe"
script = here & "\rename_server.py"
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = root
sh.Run """" & py & """ """ & script & """", 0, False
