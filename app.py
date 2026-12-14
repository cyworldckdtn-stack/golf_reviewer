import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
import streamlit as st

# 웹 배포 시 메모리·처리 시간을 줄이기 위해 긴 변을 이 크기로 줄여서 처리
MAX_SIDE = 1280

st.set_page_config(layout="wide", page_title="골프 스윙 오버레이")
st.title("골프 스윙 오버레이 비교")


def save_upload(uploaded, key):
    """업로드 파일을 세션당 한 번만 임시 파일로 저장한다.

    슬라이더를 움직일 때마다 스크립트가 다시 실행되므로, 매번 새 임시 파일을
    만들면 서버 디스크가 금방 찬다. 같은 파일이면 이전 경로를 재사용한다.
    """
    state_key = f"upload_{key}"
    prev = st.session_state.get(state_key)
    if prev and prev["file_id"] == uploaded.file_id and os.path.exists(prev["path"]):
        return prev["path"]
    if prev and os.path.exists(prev["path"]):
        os.remove(prev["path"])
    suffix = os.path.splitext(uploaded.name)[1].lower() or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        f.write(uploaded.getbuffer())
        path = f.name
    st.session_state[state_key] = {"file_id": uploaded.file_id, "path": path}
    st.session_state.pop("result", None)  # 영상이 바뀌면 이전 결과는 버린다
    return path


def target_size(cap):
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, MAX_SIDE / max(w, h, 1))
    # H.264(yuv420p)는 가로·세로가 짝수여야 한다
    return int(w * scale) // 2 * 2, int(h * scale) // 2 * 2


def read_frame(cap, index):
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    return frame if ok else None


def blend(frame_a, frame_b, size, M):
    a = cv2.resize(frame_a, size)
    b = cv2.warpAffine(cv2.resize(frame_b, size), M, size)
    return cv2.addWeighted(a, 0.5, b, 0.5, 0)


def to_h264(src, dst):
    """브라우저에서 재생되도록 H.264로 변환. 성공하면 True."""
    if not shutil.which("ffmpeg"):
        return False
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-i", src,
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", dst,
    ]
    result = subprocess.run(cmd, capture_output=True)
    return result.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 0


# 1. 파일 업로드
col_a, col_b = st.columns(2)
with col_a:
    video_a_file = st.file_uploader("Video A 업로드 (기준 영상)", type=["mp4", "mov"])
with col_b:
    video_b_file = st.file_uploader("Video B 업로드 (이동시킬 영상)", type=["mp4", "mov"])

if not (video_a_file and video_b_file):
    st.info("비교할 스윙 영상 두 개를 올려 주세요. (mp4 또는 mov)")
    st.stop()

path_a = save_upload(video_a_file, "a")
path_b = save_upload(video_b_file, "b")

cap_a = cv2.VideoCapture(path_a)
cap_b = cv2.VideoCapture(path_b)
frames_a = int(cap_a.get(cv2.CAP_PROP_FRAME_COUNT))
frames_b = int(cap_b.get(cv2.CAP_PROP_FRAME_COUNT))

if not cap_a.isOpened() or not cap_b.isOpened() or frames_a < 2 or frames_b < 2:
    st.error("영상을 읽을 수 없습니다. 다른 파일로 시도해 주세요.")
    st.stop()

size = target_size(cap_a)
w, h = size

st.markdown("---")
st.subheader("1. 시간 및 공간 동기화 (미리보기 화면)")
st.write("슬라이더를 움직여 임팩트 순간과 공의 위치를 맞추세요.")

col1, col2 = st.columns(2)
with col1:
    impact_a = st.slider("Video A 임팩트 프레임", 0, frames_a - 1, frames_a // 2)
with col2:
    impact_b = st.slider("Video B 임팩트 프레임", 0, frames_b - 1, frames_b // 2)

x_offset = st.slider("Video B 좌우 이동 (X축)", -w // 2, w // 2, 0)
y_offset = st.slider("Video B 상하 이동 (Y축)", -h // 2, h // 2, 0)
M = np.float32([[1, 0, x_offset], [0, 1, y_offset]])

frame_a = read_frame(cap_a, impact_a)
frame_b = read_frame(cap_b, impact_b)
if frame_a is not None and frame_b is not None:
    overlay = blend(frame_a, frame_b, size, M)
    st.image(
        cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB),
        caption="임팩트 시점 오버레이 미리보기",
        width="stretch",
    )
else:
    st.warning("해당 프레임을 읽지 못했습니다. 슬라이더를 조금 옮겨 보세요.")

st.markdown("---")
if st.button("오버레이 영상 렌더링 시작"):
    fps = cap_a.get(cv2.CAP_PROP_FPS)
    if not fps or np.isnan(fps):
        fps = 30

    # 임팩트 시점을 기준으로 두 영상의 시작점을 맞춘다
    start_a = max(0, impact_a - impact_b)
    start_b = max(0, impact_b - impact_a)
    total = min(frames_a - start_a, frames_b - start_b)
    cap_a.set(cv2.CAP_PROP_POS_FRAMES, start_a)
    cap_b.set(cv2.CAP_PROP_POS_FRAMES, start_b)

    workdir = tempfile.mkdtemp()
    raw_path = os.path.join(workdir, "raw.mp4")
    out = cv2.VideoWriter(raw_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    progress = st.progress(0.0, text="스윙 궤적을 렌더링 중입니다...")
    done = 0
    while True:
        ok_a, f_a = cap_a.read()
        ok_b, f_b = cap_b.read()
        if not ok_a or not ok_b:
            break
        out.write(blend(f_a, f_b, size, M))
        done += 1
        if done % 10 == 0:
            progress.progress(min(done / max(total, 1), 1.0), text=f"렌더링 중... {done}/{total} 프레임")
    out.release()

    progress.progress(1.0, text="브라우저용으로 변환 중...")
    final_path = os.path.join(workdir, "final.mp4")
    if to_h264(raw_path, final_path):
        result_path, h264 = final_path, True
    else:
        result_path, h264 = raw_path, False
    with open(result_path, "rb") as f:
        st.session_state["result"] = {"bytes": f.read(), "h264": h264}
    shutil.rmtree(workdir, ignore_errors=True)
    progress.empty()

cap_a.release()
cap_b.release()

# 다운로드 버튼을 눌러 화면이 다시 그려져도 결과가 남도록 세션에 보관한다
result = st.session_state.get("result")
if result:
    st.success("렌더링 완료!")
    if not result["h264"]:
        st.warning("ffmpeg 인코딩에 실패하여 원본 코덱으로 출력합니다. 기기에 따라 재생이 안 될 수 있습니다.")
    st.video(result["bytes"], format="video/mp4")
    st.download_button(
        "결과 영상 다운로드",
        result["bytes"],
        file_name="swing_overlay_result.mp4",
        mime="video/mp4",
    )
