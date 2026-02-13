@echo off
cd /d "%~dp0"

:: 1. 한글 깨짐 방지 (UTF-8 강제 설정)
chcp 65001 > nul

title SHAVRE_BOT_PROCESS

echo.
echo ========================================================
echo [Launcher] 샤브르 봇 가동 시작
echo [Launcher] 현재 경로: %cd%
echo ========================================================
echo.

:: 2. 파이썬 연결 상태 확인 (여기서 에러나면 파이썬 설치 문제)
echo [Check] Python 버전 확인 중...
python --version
if %errorlevel% neq 0 (
    echo [Error] 'python' 명령어를 찾을 수 없습니다! 환경 변수를 확인하세요.
    pause
    exit
)

echo.
echo [Launcher] 봇 스크립트(telegram_ai.py) 실행...
echo --------------------------------------------------------

:: 3. 실행 및 로그 강제 출력 (-u: 버퍼링 끔 / 2>&1: 에러도 화면에 표시)
python -u telegram_ai.py 2>&1

:: 4. 봇이 꺼지면 창을 닫지 않고 멈춤 (에러 확인용)
echo.
echo --------------------------------------------------------
echo [Launcher] ⚠️ 봇이 종료되었습니다. 위 에러 메시지를 확인하세요.
pause