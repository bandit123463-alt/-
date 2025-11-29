import os
import subprocess
import sys

print("=== requirements.txt 자동 설치 프로그램 ===")

req_path = os.path.join(os.path.dirname(__file__), "requirements.txt")

if not os.path.exists(req_path):
    print("requirements.txt 파일이 없습니다.")
    input("계속하려면 Enter를 누르세요...")
    sys.exit()

print("pip install -r requirements.txt 실행 중...\n")

subprocess.call([sys.executable, "-m", "pip", "install", "-r", req_path])

print("\n=== 설치 완료! ===")
input("종료하려면 Enter를 누르세요...")
