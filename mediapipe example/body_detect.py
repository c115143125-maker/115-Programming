"""Streamlit app for detecting and drawing a person's pose in an image."""

from __future__ import annotations

import shutil
import urllib.request
from pathlib import Path

import mediapipe as mp
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
)
MODEL_PATH = Path.home() / ".cache" / "mediapipe" / "pose_landmarker_lite.task"
VISIBILITY_THRESHOLD = 0.5

# Connections between the 33 landmarks returned by Pose Landmarker.
POSE_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20), (11, 23),
    (12, 24), (23, 24), (23, 25), (25, 27), (27, 29), (29, 31), (27, 31),
    (24, 26), (26, 28), (28, 30), (30, 32), (28, 32),
)


def ensure_model_file() -> Path:
    """Download the lightweight Pose Landmarker model once, if necessary."""
    if MODEL_PATH.is_file() and MODEL_PATH.stat().st_size > 0:
        return MODEL_PATH

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = MODEL_PATH.with_suffix(".task.download")
    try:
        request = urllib.request.Request(
            MODEL_URL, headers={"User-Agent": "Streamlit-Pose-Landmarker"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            with temporary_path.open("wb") as model_file:
                shutil.copyfileobj(response, model_file)
        if temporary_path.stat().st_size == 0:
            raise RuntimeError("下載的 MediaPipe 模型是空的。")
        temporary_path.replace(MODEL_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return MODEL_PATH


@st.cache_resource
def get_pose_landmarker(model_path: str) -> vision.PoseLandmarker:
    """Create and cache the MediaPipe Tasks Pose Landmarker."""
    options = vision.PoseLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=model_path),
        running_mode=vision.RunningMode.IMAGE,
        num_poses=5,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return vision.PoseLandmarker.create_from_options(options)


def draw_pose(image: Image.Image, pose_landmarks: list) -> Image.Image:
    """Draw visible pose landmarks and their connections on a copy of an image."""
    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    width, height = annotated.size

    for landmarks in pose_landmarks:
        points = []
        visible = []
        for landmark in landmarks:
            x = min(max(round(landmark.x * width), 0), width - 1)
            y = min(max(round(landmark.y * height), 0), height - 1)
            points.append((x, y))
            visibility = getattr(landmark, "visibility", 1.0)
            visible.append(visibility is None or visibility >= VISIBILITY_THRESHOLD)

        for start, end in POSE_CONNECTIONS:
            if visible[start] and visible[end]:
                draw.line((points[start], points[end]), fill="#00E5FF", width=4)

        for point, is_visible in zip(points, visible):
            if is_visible:
                x, y = point
                radius = 5
                draw.ellipse(
                    (x - radius, y - radius, x + radius, y + radius),
                    fill="#FF3D71",
                    outline="white",
                    width=2,
                )

    return annotated


def main() -> None:
    st.set_page_config(page_title="人體骨架偵測", page_icon="🧍", layout="wide")
    st.title("人體骨架偵測")
    st.write("載入一張圖片，使用 MediaPipe Pose Landmarker 偵測並顯示人體骨架。")

    uploaded_file = st.file_uploader(
        "載入圖片",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=False,
        help="按下選擇按鈕，從裝置中挑選一張圖片。",
    )

    st.divider()
    left_column, right_column = st.columns(2)
    left_column.subheader("原始圖片")
    right_column.subheader("人體骨架偵測結果")

    if uploaded_file is None:
        left_column.info("請先載入圖片。")
        right_column.info("偵測結果會顯示在這裡。")
        return

    try:
        original_image = Image.open(uploaded_file).convert("RGB")
    except Exception as error:
        st.error(f"無法讀取這張圖片：{error}")
        return

    left_column.image(original_image, use_container_width=True)

    try:
        with st.spinner("正在載入模型並偵測人體骨架…"):
            model_path = ensure_model_file()
            landmarker = get_pose_landmarker(str(model_path))
            image_data = np.array(original_image, dtype=np.uint8, copy=True)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_data)
            result = landmarker.detect(mp_image)
            annotated_image = draw_pose(original_image, result.pose_landmarks)

        right_column.image(annotated_image, use_container_width=True)
        if not result.pose_landmarks:
            right_column.warning("沒有偵測到人體，請嘗試更清晰或包含全身的圖片。")
    except Exception as error:
        right_column.error(f"人體骨架偵測失敗：{error}")


if __name__ == "__main__":
    main()
