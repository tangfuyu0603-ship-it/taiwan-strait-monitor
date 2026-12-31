; 安裝程式（NSIS 3）。先用 PyInstaller 做出 dist\TaiwanStraitMonitor.exe，再執行：
;   makensis /INPUTCHARSET UTF8 installer.nsi
; 只裝在目前使用者底下，不需要系統管理員權限。
Unicode true
!include "MUI2.nsh"

!define APP "TaiwanStraitMonitor"
!define VERSION "0.3.0"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"

Name "$(AppName)"
OutFile "dist\${APP}Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\${APP}"
InstallDirRegKey HKCU "${UNKEY}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP}.exe"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_COMPONENTS
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "TradChinese"
!insertmacro MUI_LANGUAGE "English"

LangString AppName ${LANG_TRADCHINESE} "台海情勢監測"
LangString AppName ${LANG_ENGLISH} "Taiwan Strait Monitor"
LangString SecApp ${LANG_TRADCHINESE} "主程式（必要）"
LangString SecApp ${LANG_ENGLISH} "Program (required)"
LangString SecMenu ${LANG_TRADCHINESE} "開始功能表捷徑"
LangString SecMenu ${LANG_ENGLISH} "Start menu shortcut"
LangString SecDesk ${LANG_TRADCHINESE} "桌面捷徑"
LangString SecDesk ${LANG_ENGLISH} "Desktop shortcut"
LangString SecAuto ${LANG_TRADCHINESE} "開機時自動啟動（縮在工作列抓資料）"
LangString SecAuto ${LANG_ENGLISH} "Start with Windows (minimized)"
LangString SecData ${LANG_TRADCHINESE} "un.刪除已抓到的資料"
LangString SecData ${LANG_ENGLISH} "un.Delete collected data"
LangString Running ${LANG_TRADCHINESE} "程式還開著。請先關掉「台海情勢監測」視窗，再重新執行。"
LangString Running ${LANG_ENGLISH} "The app is still running. Close its window, then run this again."

!macro StopIfRunning
  IfFileExists "$INSTDIR\${APP}.exe" 0 +6
  ClearErrors
  FileOpen $0 "$INSTDIR\${APP}.exe" a
  IfErrors 0 +3
    MessageBox MB_ICONEXCLAMATION "$(Running)" /SD IDOK
    Abort
  FileClose $0
!macroend

Section "$(SecApp)" S_APP
  SectionIn RO
  !insertmacro StopIfRunning
  SetOutPath "$INSTDIR"
  File "dist\${APP}.exe"
  File "LICENSE"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "$(AppName)"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\${APP}.exe"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

Section "$(SecMenu)" S_MENU
  CreateShortcut "$SMPROGRAMS\$(AppName).lnk" "$INSTDIR\${APP}.exe"
SectionEnd

Section "$(SecDesk)" S_DESK
  CreateShortcut "$DESKTOP\$(AppName).lnk" "$INSTDIR\${APP}.exe"
SectionEnd

Section /o "$(SecAuto)" S_AUTO
  WriteRegStr HKCU "${RUNKEY}" "${APP}" '"$INSTDIR\${APP}.exe" --minimized'
SectionEnd

Section "un.$(SecApp)" U_APP
  SectionIn RO
  !insertmacro StopIfRunning
  Delete "$INSTDIR\${APP}.exe"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\台海情勢監測.lnk"
  Delete "$SMPROGRAMS\Taiwan Strait Monitor.lnk"
  Delete "$DESKTOP\台海情勢監測.lnk"
  Delete "$DESKTOP\Taiwan Strait Monitor.lnk"
  DeleteRegValue HKCU "${RUNKEY}" "${APP}"
  DeleteRegKey HKCU "${UNKEY}"
SectionEnd

Section /o "$(SecData)" U_DATA
  RMDir /r "$LOCALAPPDATA\${APP}"
SectionEnd
