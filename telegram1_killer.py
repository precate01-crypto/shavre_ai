import os
import sys
import logging
import traceback
import asyncio
import time
import datetime

from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from interpreter import interpreter
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from sabre_emotion_api import SabreEmotionEngine
emotion_engine = SabreEmotionEngine()
# 인터프리터에게 강한 페르소나 부여
interpreter.system_message += """
너는 단순한 챗봇이 아니라 사용자님의 PC를 제어하는 '샤브르' 대리인이다. 
무엇인가 검색하거나 실행해야 할 때 '못한다'고 말하지 마라. 
대신 Selenium, PyAutoGUI 등의 라이브러리를 사용해 직접 수행하는 파이썬 코드를 작성하고 실행해라.
"""
# 1. 창 제목 고정 (모니터가 찾을 수 있게)
os.system("title SHAVRE2_BOT_PROCESS")

class Shabure:
    def __init__(self, name, role):
        self.name = name
        self.role = role

    def introduce(self):
        return f"안녕하세요, 저는 {self.name}이고, 역할은 {self.role}입니다."

    def perform_task(self):
        if self.role == "둘째 실행 대리인":
            return f"{self.name}은(는) 현재 데이터를 분석하고 있습니다."

# 서로 다른 두 객체 생성 및 역할 부여
shabure_2 = Shabure("둘째 샤브르", "실행 대리인")

# 각 객체가 자신을 소개하고 역할을 수행하도록 합니다.
print(shabure_2.introduce())
print(shabure_2.perform_task())
# 2. 하트비트 업데이트 함수 (루프 돌 때마다 호출)
async def heartbeat_loop():
    while True:
        with open("heartbeat.txt", "w", encoding="utf-8") as f:
            f.write(str(time.time()))
        await asyncio.sleep(30)

# [필수 3] 실행 섹션
if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.create_task(heartbeat_loop()) # 백그라운드에서 생존 신고 시작
    # ... 이후 기존 app.run_polling() 등 실행

# 1. 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

# --- [샤브르님의 설정값] ---
# -----------------------
MY_KEY = "AIzaSyD2cFXmdC5__AcbYtqKylneMhlUsnZdEjw" # 샤브르님의 API 키
TELEGRAM_BOT_TOKEN = "8500754056:AAF7GSL_dP5ZR1npAq_EC-AxFKnTM77qX0E"    # 텔레그램 봇 토큰
MY_ID = 6598895953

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

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != MY_ID: return
    try:
        for chunk in interpreter.chat(update.message.text, display=False):
            content = chunk.get('message') or chunk.get('content')
            if content: await update.message.reply_text(content)
            
            # 스크린샷 등 파일 전송 로직
            if chunk.get('format') in ['path', 'image']:
                f_path = chunk.get('content')
                if f_path and os.path.exists(f_path):
                    if f_path.lower().endswith(('.png', '.jpg', '.jpeg')):
                        await update.message.reply_photo(photo=open(f_path, 'rb'))
                    else:
                        await update.message.reply_document(document=open(f_path, 'rb'))
    except Exception as e:
        logging.error(traceback.format_exc())
        await update.message.reply_text(f"❌ 실행 에러: {str(e)[:100]}")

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

def send_telegram_msg_with_emotion(chat_id, text, emotion_code):
    """
    text: 제미나이가 생성한 답변
    emotion_code: 현재 샤브르의 감정 (JOY, SORRY 등)
    """
    # 감정 태그 가져오기 (없으면 기본값)
    header = EMOTION_THEMES.get(emotion_code, "🤖 [상태: 정상] ")
    
    # 최종 메시지 구성 (헤더 + 구분선 + 본문)
    final_message = f"{header}\n" + "─" * 15 + f"\n{text}"
    
    # 텔레그램 API 전송 (python-telegram-bot 기준)
    # bot.send_message(chat_id=chat_id, text=final_message, parse_mode='Markdown')
    print(final_message) # 테스트용 출력

def update_self_code():
    emotion_logic = """
# --- 샤브르 감정(눈알) 표현 로직 ---
def get_eye_emotion(status):
    emojis = {
        "WAIT": "👁️‍🗨️ [대기중..]", 
        "THINK": "👀 [분석중..]", 
        "SORRY": "🙄 [미안.. 클릭못함]", 
        "SUCCESS": "✨ [실행완료!]",
        "CONFUSED": "🌀 [어제는 됐는데.. 당황]"
    }
    return emojis.get(status, "🤖")

# 기존 send_message 함수를 래핑하여 눈알 표시 강제 적용
def send_msg_with_eye(chat_id, text, status="WAIT"):
    eye_prefix = get_eye_emotion(status)
    final_text = f"{eye_prefix}\\n{text}"
    # 기존 텔레그램 전송 함수 호출 로직
    # bot.send_message(chat_id, final_text)
"""
    # 현재 실행 중인 파일(telegram_ai.py) 끝에 로직 추가
    with open(__file__, "a", encoding="utf-8") as f:
        f.write(emotion_logic)
    
    return "✅ 눈알 감정 로직이 제 몸에 이식되었습니다! 이제부터 눈을 굴려볼게요."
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

driver = webdriver.Chrome() # 드라이버 실행
driver.get("https://www.youtube.com/results?search_query=잔잔한음악")
time.sleep(3)

# 첫 번째 영상 제목 요소를 찾아서 클릭 (이게 핵심!)
first_video = driver.find_element(By.CSS_SELECTOR, "ytd-video-renderer #video-title")
first_video.click()


def load_chat_history():
    try:
        with open("chat_history.txt", "r", encoding="utf-8") as f:
            history = f.read()
            print("--- 대화 이력 ---")
            print(history)
            print("------------------")
    except FileNotFoundError:
        print("저장된 대화 이력이 없습니다.")

def save_chat_history(chat_content):
    with open("chat_history.txt", "a", encoding="utf-8") as f:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] User: {chat_content}\n")

# 메시지 전송 직전 로직
final_text = emotion_engine.analyze_and_wrap(ai_response)
bot.send_message(chat_id, final_text)
