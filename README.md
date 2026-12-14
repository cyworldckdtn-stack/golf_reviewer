# 골프 스윙 오버레이 비교

스윙 영상 두 개를 올리고 임팩트 프레임과 위치를 맞추면, 두 영상을 반투명하게 겹친 비교 영상을 만들어 주는 Streamlit 웹앱입니다.

## 로컬 실행

```bash
pip install -r requirements.txt
# ffmpeg 필요 (브라우저 재생용 H.264 변환). Windows: winget install ffmpeg
streamlit run app.py
```

## 배포 파일

| 파일 | 용도 |
|---|---|
| `requirements.txt` | 파이썬 패키지 (버전 고정) |
| `packages.txt` | 리눅스 패키지 `ffmpeg` (Streamlit Community Cloud가 자동 설치) |
| `.streamlit/config.toml` | 업로드 한도 100MB, 사용 통계 끔 |

## Streamlit Community Cloud 배포 (무료)

1. https://share.streamlit.io 에서 GitHub 계정으로 로그인
2. **Create app** → *Deploy a public app from GitHub*
3. Repository: `cyworldckdtn-stack/golf_reviewer`, Branch: `main`, Main file path: `app.py`
4. (선택) App URL에 원하는 주소 입력 (예: `golf-swing-overlay`)
5. **Advanced settings**에서 Python 버전 3.12 선택 → **Deploy**

`main`에 push하면 자동으로 다시 배포됩니다.

### 알아둘 점
- 무료 앱은 일정 기간 방문이 없으면 잠들고, 다음 방문 때 깨우는 데 수십 초 걸립니다.
- 메모리가 1~2.7GB 수준이라, 앱은 긴 변 1280px로 줄여서 처리하고 업로드는 100MB로 제한합니다.
- 업로드 영상은 서버 임시 폴더에만 잠시 저장되고 결과는 내 세션에만 보입니다.
