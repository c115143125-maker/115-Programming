# 115-Programming
程式碼與練習專案。

## MediaPipe 人體骨架偵測

`mediapipe example/body_detect.py` 是使用 Streamlit 和 MediaPipe Tasks Pose Landmarker 的圖片人體骨架偵測應用程式。啟動後載入一張圖片，畫面會並排顯示原圖與骨架偵測結果；首次執行時會自動下載並快取 Lite 模型。

請在 `iem_python` conda 環境中安裝 `streamlit`、`mediapipe`、`numpy` 和 `pillow`，然後執行：

```bash
streamlit run "mediapipe example/body_detect.py"
```
