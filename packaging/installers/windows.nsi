Unicode true
RequestExecutionLevel user
CRCCheck force
SetCompressor /SOLID lzma
SetCompressorDictSize 16
!include "LogicLib.nsh"
!include "x64.nsh"
Icon "${ICON}"
OutFile "${OUTPUT}"
!ifdef DEMO
  Name "Cascade Demo"
!else
  Name "Cascade"
  InstallDir "$LOCALAPPDATA\Programs\Cascade"
!endif
Caption "$(^Name) · BETA"
AutoCloseWindow true
ShowInstDetails nevershow
Page instfiles
LoadLanguageFile "${NSISDIR}/Contrib/Language files/Russian.nlf"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Нужна 64-разрядная версия Windows."
    Abort
  ${EndIf}
FunctionEnd

Section
  SetShellVarContext current
  SetOverwrite off
!ifdef DEMO
  InitPluginsDir
  SetOutPath "$PLUGINSDIR\Cascade-Demo"
  File /r "${SOURCE}/Cascade-Demo/*"
  IfErrors failed
  ExecWait '"$PLUGINSDIR\Cascade-Demo\Cascade-Demo.exe"' $0
  IfErrors failed
  SetOutPath "$TEMP"
  SetErrorLevel $0
!else
  IfFileExists "$INSTDIR\*.*" occupied
  CreateDirectory "$LOCALAPPDATA\Programs"
  GetTempFileName $0 "$LOCALAPPDATA\Programs"
  IfErrors failed
  Delete "$0"
  CreateDirectory "$0"
  IfErrors failed
  SetOutPath "$0"
  File /r "${SOURCE}/Cascade/*"
  IfErrors failed
  SetOutPath "$LOCALAPPDATA\Programs"
  Rename "$0" "$INSTDIR"
  IfErrors failed
  SetOutPath "$INSTDIR"
  CreateShortcut "$SMPROGRAMS\Cascade.lnk" "$INSTDIR\Cascade.exe" "" "$INSTDIR\Cascade.exe" 0
  CreateShortcut "$DESKTOP\Cascade.lnk" "$INSTDIR\Cascade.exe" "" "$INSTDIR\Cascade.exe" 0
  ClearErrors
  Exec '"$INSTDIR\Cascade.exe"'
  IfErrors failed
  Goto done
occupied:
  MessageBox MB_ICONINFORMATION "Папка Cascade уже существует. Откройте установленное приложение для обновления."
  SetErrorLevel 2
  Quit
!endif
  Goto done
failed:
  MessageBox MB_ICONSTOP "Не удалось открыть $(^Name). Проверьте свободное место и права доступа."
  SetErrorLevel 1
  Quit
done:
SectionEnd
