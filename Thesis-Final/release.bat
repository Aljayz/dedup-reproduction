@echo off
chcp 65001 >nul
echo ========================================
echo    GitHub Release Tag Creator
echo ========================================
echo.

REM Check if we're in a git repository
git status >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Not a git repository or git not installed.
    pause
    exit /b 1
)

REM Get current branch
for /f "delims=" %%i in ('git branch --show-current 2^>nul') do set "CURRENT_BRANCH=%%i"

if "%CURRENT_BRANCH%"=="" (
    echo Warning: Could not determine current branch.
    set CURRENT_BRANCH=unknown
)

echo Current branch: %CURRENT_BANCH%
echo.

:input_version
set "VERSION_TAG="
set /p VERSION_TAG=Enter version tag ^(e.g., v1.0.0, v2.1.3^): 

if "%VERSION_TAG%"=="" (
    echo Version tag cannot be empty.
    echo.
    goto input_version
)

REM Validate tag format (basic check)
echo %VERSION_TAG% | findstr /r "^v" >nul
if %errorlevel% neq 0 (
    echo.
    echo Warning: Tag doesn't start with 'v'. Recommended format: v1.0.0
    echo Do you want to continue anyway? [Y/N]: 
    set /p CHOICE=
    if /i not "%CHOICE%"=="y" (
        if /i not "%CHOICE%"=="yes" (
            goto input_version
        )
    )
)

echo.
echo ========================================
echo Creating tag: %VERSION_TAG%
echo ========================================

REM Check if tag already exists
git tag | findstr /x "%VERSION_TAG%" >nul
if %errorlevel% equ 0 (
    echo Error: Tag '%VERSION_TAG%' already exists.
    echo.
    echo Existing tags:
    git tag
    echo.
    pause
    exit /b 1
)

REM Create the tag
git tag %VERSION_TAG%
if %errorlevel% neq 0 (
    echo Error: Failed to create tag.
    pause
    exit /b 1
)

echo.
echo Tag created successfully locally.
echo.

:push_choice
echo Do you want to push the tag to remote? [Y/N]: 
set /p PUSH_CHOICE=
if /i not "%PUSH_CHOICE%"=="y" (
    if /i not "%PUSH_CHOICE%"=="yes" (
        echo.
        echo Tag created locally but not pushed.
        echo To push manually later: git push origin %VERSION_TAG%
        pause
        exit /b 0
    )
)

echo.
echo Pushing tag %VERSION_TAG% to origin...
git push origin %VERSION_TAG%

if %errorlevel% neq 0 (
    echo Error: Failed to push tag to remote.
    pause
    exit /b 1
)

echo.
echo ========================================
echo SUCCESS!
echo ========================================
echo Tag %VERSION_TAG% created and pushed successfully.
echo.
echo This will trigger the GitHub Actions release workflow.
echo Check the 'Actions' tab in your repository.
echo.
pause