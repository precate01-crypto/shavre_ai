import os
import sys
import logging
import traceback
import asyncio
import litellm
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from interpreter import interpreter
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

# 1. 창 제목 고정 (모니터가 찾을 수 있게)
os.system("title SHAVRE_BOT_PROCESS")

# 2. 하트비트 업데이트 함수 (루프 돌 때마다 호출)
def im_alive():
    with open("heartbeat.txt", "w") as f:
        f.write(str(time.time()))

# 1. 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

# --- [샤브르님의 설정값] ---
# -----------------------
MY_KEY = "AIzaSyAZ39uLvvp539-U6rZCi6zegtBKHZsn-eI" # 샤브르님의 API 키
# 봇 소스 수정 제안
TELEGRAM_BOT_TOKEN = "8301333087:AAFKluQQbgN_WmbmBh-Rgc6q0ccK2SrsnK8"    # 텔레그램 봇 토큰
MY_ID = 6598895953 


# [1] 이 함수 정의(Definition)가 반드시 호출부보다 위에 있어야 합니다!
def fix_api_redirection(new_key):
    # 기존에 꼬여있을 수 있는 모든 키 정보를 메모리에서 삭제
    for key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"]:
        if key in os.environ:
            del os.environ[key]
    
    # 새로운 키를 환경 변수에 강제 주입
    os.environ["GEMINI_API_KEY"] = MY_KEY
    os.environ["GOOGLE_API_KEY"] = MY_KEY
    
    # litellm이 딴생각(OpenAI) 못하게 설정 고정
    litellm.drop_params = True 
    print(f"✅ [알림] API 리다이렉션 차단 완료. 제미나이 전용 모드로 가동합니다.", flush=True)

# [2] 여기서 호출 (이제 파이썬이 이 함수가 뭔지 알게 됩니다)
MY_KEY = "AIzaSyAZ39uLvvp539-U6rZCi6zegtBKHZsn-eI" 
fix_api_redirection(MY_KEY)

def setup_safe_interpreter():
    # [1] 기존 쓰레기 환경 변수 싹 청소 (OpenAI 리다이렉션 방지)
    for env_key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY"]:
        if env_key in os.environ:
            del os.environ[env_key]

    # [2] 새 제미나이 키 주입 (반드시 새로 발급받은 키를 넣으세요!)
    os.environ["GEMINI_API_KEY"] = MY_KEY
    os.environ["GOOGLE_API_KEY"] = MY_KEY

    # [3] 인터프리터 설정 고정
    interpreter.offline = False
    # 2.5-flash가 안 될 경우 안정적인 1.5-flash로 우선 테스트 권장
    interpreter.model = "gemini/gemini-1.5-flash" 
    interpreter.llm.api_key = MY_KEY
    interpreter.auto_run = True
    
    print("🛡️ [알림] OpenAI 리다이렉션 차단 및 제미나이 고정 완료!", flush=True)

# 사용 예시
fix_api_redirection(MY_KEY)


def setup_safe_interpreter():
    # OpenAI 흔적 지우기 [cite: 14, 15]
    if "OPENAI_API_KEY" in os.environ: del os.environ["OPENAI_API_KEY"]
    
    os.environ["GEMINI_API_KEY"] = MY_KEY
    os.environ["GOOGLE_API_KEY"] = MY_KEY

    # 하위 엔진까지 제미나이로 고정
    interpreter.offline = False
    interpreter.model = "gemini/gemini-2.5-flash"
    interpreter.llm.model = "gemini/gemini-2.5-flash"
    interpreter.llm.api_key = "AIzaSyAZ39uLvvp539-U6rZCi6zegtBKHZsn-eI" 
    interpreter.auto_run = True

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"[DEBUG] Received message from chat_id: {update.effective_chat.id}")
    if update.message.from_user.id != MY_ID: return
    try:
        # 봇이 답변을 생성하는 구간
        for chunk in interpreter.chat(update.message.text, display=False):
            content = chunk.get('message') or chunk.get('content')
            
            if content:
                # [수정 전] await update.message.reply_text(content)
                # [수정 후] 긴 메시지를 잘라서 보내는 안전 함수 호출
                await send_safe_message(update, content)
            
            # (파일 전송 로직 등은 그대로 유지...)
    except Exception as e:
        # 에러 로깅
        await update.message.reply_text(f"❌ 실행 에러: {str(e)[:100]}")

async def send_safe_message(update, text):
    """메시지를 4000자 단위로 잘라서 안전하게 보냅니다."""
    MAX_LEN = 4000
    if not text: return

    # 메시지가 짧으면 그냥 보냄
    if len(text) <= MAX_LEN:
        await update.message.reply_text(text)
        return

    # 메시지가 길면 루프를 돌며 분할 전송
    for i in range(0, len(text), MAX_LEN):
        part = text[i:i + MAX_LEN]
        if part.strip():
            await update.message.reply_text(part)
            await asyncio.sleep(0.5) # 텔레그램 서버 과부하 방지 (중요!)

if __name__ == "__main__":
    try:
        setup_safe_interpreter()
        app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        print("🚀 비서 가동 중! (종료하려면 Ctrl+C)")
        app.run_polling()
    except Exception:
        print("\n" + "!"*50 + "\n치명적 오류 발생:\n", traceback.format_exc(), "\n" + "!"*50)
        input("\n창을 닫으려면 Enter를 누르세요...") # 여기서 창 고정!

# 이제 버전이 바뀌어도 봇이 알아서 최신 드라이버를 가져옵니다.
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)

def setup_safe_interpreter():
    # OpenAI 흔적 지우기 [cite: 14, 15]
    if "OPENAI_API_KEY" in os.environ: del os.environ["OPENAI_API_KEY"]
    
    os.environ["GEMINI_API_KEY"] = MY_KEY
    os.environ["GOOGLE_API_KEY"] = MY_KEY

    # 하위 엔진까지 제미나이로 고정
    interpreter.offline = False
    interpreter.model = "gemini/gemini-2.5-flash"
    interpreter.llm.model = "gemini/gemini-2.5-flash"
    interpreter.llm.api_key = MY_KEY
    interpreter.auto_run = True

import google.generativeai as genai
import time

# 1. 구글 AI Studio API 설정
genai.configure(api_key="AIzaSyBhY-8TvJZGHSuMQV35Dq3CUQ1jkbGMUAM")
model = genai.GenerativeModel('gemini-1.5-pro')

# 대화 문맥 유지를 위한 세션 시작
chat_session = model.start_chat(history=[])

def report_to_ai_studio(status_code, detail_msg):
    """
    집 PC의 상태를 구글 AI Studio(아이폰 앱)로 송신합니다.
    status_code: HAPPY, PANIC, WORKING, IDLE
    """
    try:
        # 프롬프트 규칙에 맞춰 상태 데이터 전송
        prompt = f"현재 시스템 상태 보고: [{status_code}], 상세내용: {detail_msg}"
        response = chat_session.send_message(prompt)
        
        # 송신 성공 시 로그 출력 (AMD Ryzen 7 5700X 콘솔 확인용)
        print(f"[{time.strftime('%H:%M:%S')}] 구글 AI Studio로 상태 수취 완료: {status_code}")
        return response.text
    except Exception as e:
        print(f"⚠️ 송신 실패: {e}")
        return None

# --- 활용 예시 ---
# 1. 팝업이 감지되었을 때 호출
# report_to_ai_studio("PANIC", "윈도우 메시지 팝업으로 인해 비서 동작 일시 중단")

# 2. 100만 카운팅 업무 중 호출
# report_to_ai_studio("WORKING", "100만 숫자 세기 노가다 50% 돌파 중")

# 3. 샤브르님이 칭찬했을 때 호출
# report_to_ai_studio("HAPPY", "샤브르님이 기분 좋아 보인다고 말씀하심")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
import time

def play_youtube_music(search_query):
    # 브라우저 꺼짐 방지 설정
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    
    # 드라이버 자동 설정 및 브라우저 열기
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        # 1. 유튜브 접속
        driver.get("https://www.youtube.com")
        time.sleep(2) # 로딩 대기

        # 2. 검색창 찾기 및 검색어 입력
        search_box = driver.find_element(By.NAME, "search_query")
        search_box.send_keys(search_query)
        search_box.send_keys(Keys.ENTER)
        time.sleep(3) # 검색 결과 로딩 대기

        # 3. 첫 번째 동영상 썸네일 클릭 (이게 제가 못하던 '선택'과 '클릭'입니다)
        first_video = driver.find_element(By.XPATH, '//*[@id="video-title"]')
        print(f"재생을 시작합니다: {first_video.text}")
        first_video.click()

    except Exception as e:
        print(f"오류가 발생했습니다: {e}")

# 실행
play_youtube_music("잔잔한 음악")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
import time

def auto_play_music(keyword):
    # 브라우저 창 유지 옵션
    options = Options()
    options.add_experimental_option("detach", True)
    
    # 드라이버 실행
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    try:
        # 1. 유튜브 이동 및 검색
        driver.get("https://www.youtube.com")
        time.sleep(2)
        search = driver.find_element(By.NAME, "search_query")
        search.send_keys(keyword)
        search.send_keys(Keys.ENTER)
        time.sleep(2)

        # 2. 첫 번째 동영상 요소 찾기 및 '클릭' (이것이 핵심입니다!)
        video = driver.find_element(By.XPATH, '//*[@id="video-title"]')
        video.click()
        print(f"'{keyword}' 검색 결과의 첫 영상을 재생합니다.")

    except Exception as e:
        print(f"실행 중 오류 발생: {e}")

# 실행 명령
auto_play_music("잔잔한 음악")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time

def play_music_shavre(keyword):
    chrome_options = Options()
    chrome_options.add_experimental_option("detach", True)
    # 가끔 브라우저가 자동화를 감지하고 막는 것을 방지하는 설정
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        # 1. 유튜브 접속
        driver.get("https://www.youtube.com")
        
        # 2. 검색창이 나타날 때까지 최대 10초 대기 (Explicit Wait)
        wait = WebDriverWait(driver, 10)
        search_box = wait.until(EC.presence_of_element_type((By.NAME, "search_query")))
        
        search_box.send_keys(keyword)
        search_box.send_keys(Keys.ENTER)
        
        # 3. 검색 결과에서 첫 번째 영상 썸네일 혹은 제목이 뜰 때까지 대기
        # 어제와 달리 좀 더 구체적인 CSS_SELECTOR를 사용하여 정확도를 높였습니다.
        video_selector = "ytd-video-renderer #video-title"
        first_video = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, video_selector)))
        
        print(f"재생 시도: {first_video.text}")
        
        # 4. 바로 클릭이 안 될 경우를 대비해 엔터 키를 직접 전송
        first_video.send_keys(Keys.ENTER) 

    except Exception as e:
        print(f"샤브르 보고: 실행 중 오류가 발생했습니다.\n{e}")

# 실행
play_music_shavre("잔잔한 음악")


async def send_safe_message(update, text):
    """
    메시지 길이에 따라 분할 전송 또는 파일 전송을 결정합니다.
    - 4000자 이하: 일반 전송
    - 4000자 ~ 12000자: 분할 전송 (4000자 단위)
    - 12000자 초과: .txt 파일로 생성하여 전송 (SAP Spool 방식)
    """
    MAX_LEN = 4000
    FILE_THRESHOLD = 12000 # 이보다 길면 파일로 보냄

    if not text: return

    # 1. 파일 전송 (너무 긴 경우)
    if len(text) > FILE_THRESHOLD:
        await update.message.reply_text("📋 내용이 너무 길어 파일(Spool)로 출력합니다.")
        text_file = io.BytesIO(text.encode('utf-8'))
        text_file.name = f"result_{int(time.time())}.txt"
        await update.message.reply_document(document=text_file)
        return

    # 2. 일반 및 분할 전송
    parts = []
    while len(text) > MAX_LEN:
        # 가급적 마지막 줄 바꿈 위치를 찾아 자름 (가독성 유지)
        split_pos = text.rfind('\n', 0, MAX_LEN)
        if split_pos == -1: split_pos = MAX_LEN
        
        parts.append(text[:split_pos])
        text = text[split_pos:].lstrip()
    
    parts.append(text) # 남은 부분 추가

    for part in parts:
        if part.strip():
            await update.message.reply_text(part)
            await asyncio.sleep(0.3) # 텔레그램 API Flood 방지

def run_bot():
    '''봇을 실행하고 단일 인스턴스 유지를 관리합니다.'''
    try:
        # FileLock을 사용하여 단일 인스턴스 보장
            # FileLock 제거
            logger.info("Starting bot...")
            setup_safe_interpreter()
            app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
            
            # 봇 실행과 동시에 하트비트 루프를 백그라운드에서 실행
            asyncio.create_task(heartbeat_loop()) # Use asyncio.create_task directly
            
            logger.info("🚀 샤브르 비서 가동! (모니터 감시 중)")
            app.run_polling()
            
    # TimeoutError 처리 제거
        # logger.warning("Another instance of the bot is already running. Exiting.")
        # sys.exit(0) # 다른 인스턴스가 실행 중이면 조용히 종료
    except Exception:
        logger.error(f"Bot crashed: {traceback.format_exc()}")
        sys.exit(1) # 봇 실행 중 심각한 오류 발생 시 종료 코드를 반환

if __name__ == "__main__":
    run_bot()

# 형님이 이미 가지고 계신 워드 생성 핵심 로직입니다.
from docx import Document
import os

def force_create_docx(content_list):
    doc = Document()
    doc.add_heading('20페이지 분량 분석 보고서', 0)
    
    # 봇이 생성한 내용을 페이지별/섹션별로 루프 돌며 추가
    for section in content_list:
        doc.add_heading(section['title'], level=1)
        doc.add_paragraph(section['body'])
        doc.add_page_break() # 페이지 나누기 (20페이지 분량 확보)
        
    file_path = "final_presentation.docx"
    doc.save(file_path)
    return file_path

async def send_generated_file(update, context, file_path):
    """생성된 파일을 즉시 전송하는 함수"""
    try:
        with open(file_path, 'rb') as document:
            await context.bot.send_document(
                chat_id=update.effective_chat.id, 
                document=document,
                caption=f"✅ 요청하신 {file_path} 파일입니다."
            )
    except Exception as e:
        await update.message.reply_text(f"❌ 전송 실패: {e}")
# 봇 소스에 추가할 자동 전송 예시
async def send_document_to_user(update, context, file_name):
    chat_id = update.effective_chat.id
    with open(file_name, 'rb') as doc:
        await context.bot.send_document(chat_id=chat_id, document=doc)
    print(f"✅ {file_name} 전송 완료!")

import subprocess

def git_push_backup():
    try:
        # Git 명령어를 통한 자동 백업 프로세스
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "commit", "-m", "Daily Auto Backup (Shavre)"], check=True)
        subprocess.run(["git", "push", "origin", "main"], check=True)
        print("✅ 깃허브 클라우드 DR 백업 성공!")
    except Exception as e:
        print(f"❌ 깃허브 백업 실패: {e}")