import streamlit as st
import json, os
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from cue_profiles import ocr_cue_stats, force_multiplier, spin_multiplier, aim_tolerance_deg
from core import (TABLE_W, TABLE_H, BALL_R, POCKETS, analyze_shot,
                  simulate_cue_path, bank_aim_point, ghost_ball, simulate_shot)

st.set_page_config(page_title="8 Ball Pool Ultimate Analyzer", page_icon="🎱", layout="wide")

with st.sidebar:
    language = st.selectbox("Ngôn ngữ / Language", ["Tiếng Việt", "English"], index=0)
EN = language == "English"
def tr(vi, en):
    return en if EN else vi

st.title("🎱 8 BALL POOL – ULTIMATE ANALYZER")
st.caption(tr("Bộ phân tích hình học và mô phỏng quỹ đạo 2D", "2D geometry and trajectory analysis") + (" | Vietnamese" if EN else " | Tiếng Việt"))

@st.cache_data
def load_cue_catalog():
    path = os.path.join(os.path.dirname(__file__), "cue_catalog.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

cue_db = load_cue_catalog()
cue_names = [item["name"] for item in cue_db["cues"]]
st.caption(tr(f"Danh mục cơ tham khảo: {len(cue_names)} tên cơ thu thập từ nguồn Miniclip; chưa có chỉ số xác minh cho từng cơ.",
               f"Reference cue catalogue: {len(cue_names)} names collected from Miniclip sources; individual stats are not verified."))
selected_catalog_cue = st.selectbox("Tra cứu tên cơ trong danh mục", [tr("— Chọn cơ —", "— Select a cue —")] + cue_names)
if selected_catalog_cue != tr("— Chọn cơ —", "— Select a cue —"):
    st.info(tr(f"{selected_catalog_cue}: đã có tên trong danh mục. Hãy nhập/đọc Force, Aim, Spin, Time và cấp nâng cấp từ tài khoản của bạn; danh mục không tự gán chỉ số chưa xác minh.",
               f"{selected_catalog_cue}: found in the catalogue. Enter/read Force, Aim, Spin, Time and upgrade level from your game account; unverified stats are not auto-filled."))


st.subheader(tr("🪄 Nhận diện cơ và hiệu chỉnh thông số", "🪄 Cue recognition and stat calibration"))
st.caption(tr("Ảnh bảng thông số cơ có thể được OCR để gợi ý Force / Aim / Spin / Time. Luôn kiểm tra lại kết quả OCR.", "A cue-stats screenshot can be OCR-scanned to suggest Force / Aim / Spin / Time. Always verify OCR results."))
cue_image = st.file_uploader(tr("Tải ảnh màn hình chọn cơ / thông số cơ", "Upload cue selection / stats screenshot"), type=["png","jpg","jpeg"], key="cue_image")
detected = {"stats": {}, "name": ""}
if cue_image:
    cue_img = Image.open(cue_image)
    st.image(cue_img, caption=tr("Ảnh cơ đã tải lên", "Uploaded cue image"), width=360)
    ocr_result = ocr_cue_stats(cue_img)
    if ocr_result["ok"]:
        detected = ocr_result
        if ocr_result.get("name"):
            st.write(tr("Tên cơ OCR gợi ý:", "OCR-suggested cue name:"), ocr_result["name"])
        st.write(tr("Văn bản OCR đọc được:", "OCR text:"))
        st.code(ocr_result["text"] or tr("(Không đọc được chữ)", "(No text detected)"))
        if ocr_result["stats"]:
            st.success(tr("Đã tìm thấy chỉ số gợi ý: ", "Suggested stats found: ") + ", ".join(f"{k}={v}" for k,v in ocr_result["stats"].items()))
        else:
            st.warning(tr("Chưa đọc chắc được các chỉ số. Hãy nhập tay bên dưới.", "Stats could not be read reliably. Enter them manually below."))
    else:
        st.warning(tr(ocr_result["error"], "OCR dependency missing. Install pytesseract and the Tesseract OCR engine, then retry."))
        st.info(tr("Bạn vẫn có thể nhập chỉ số cơ thủ công.", "You can still enter cue stats manually."))
with st.expander(tr("Nhập / xác nhận chỉ số cơ", "Enter / confirm cue stats"), expanded=True):
    cue_name = st.text_input(tr("Tên cơ", "Cue name"), value=detected.get("name","") or tr("Cơ đang sử dụng", "Current cue"))
    cc1,cc2,cc3,cc4 = st.columns(4)
    ds = detected.get("stats", {})
    with cc1: cue_force = st.slider("Force",1,10,int(ds.get("force",7)))
    with cc2: cue_aim = st.slider("Aim",1,10,int(ds.get("aim",7)))
    with cc3: cue_spin = st.slider("Spin",1,10,int(ds.get("spin",7)))
    with cc4: cue_time = st.slider("Time",1,10,int(ds.get("time",7)))
    st.caption(tr(f"Cơ: {cue_name} · Hệ số lực mô phỏng: {force_multiplier(cue_force):.2f}× · Độ lệch ngắm tham chiếu: ±{aim_tolerance_deg(cue_aim):.1f}°",
                  f"Cue: {cue_name} · Simulated force multiplier: {force_multiplier(cue_force):.2f}× · Reference aiming tolerance: ±{aim_tolerance_deg(cue_aim):.1f}°"))

with st.sidebar:
    st.header(tr("Thiết lập bàn", "Table setup"))
    st.write(tr("Tọa độ bàn chuẩn hóa: X = 0–2, Y = 0–1.", "Normalized table coordinates: X = 0–2, Y = 0–1."))
    st.info(tr("Bản mẫu dùng nhập tọa độ thủ công. Nhận diện bi tự động từ ảnh chưa được bật.", "This prototype uses manual coordinates. Automatic ball detection from images is not enabled yet."))
    st.markdown("---")
    st.subheader(tr("Thông số cú đánh", "Shot settings"))
    power = st.slider(tr("Lực đánh", "Shot power"), 0.05, 1.0, 0.70, 0.01)
    spin_x = st.slider(tr("Xoáy ngang (trái ↔ phải)", "Side spin (left ↔ right)"), -1.0, 1.0, 0.0, 0.05)
    spin_y = st.slider(tr("Xoáy dọc (lùi ↔ tiến)", "Vertical spin (draw ↔ follow)"), -1.0, 1.0, 0.0, 0.05)
    show_cue_path = st.checkbox(tr("Hiện đường đi bi cái", "Show cue-ball path"), True)
    st.markdown("---")
    st.subheader(tr("Hướng bắn", "Shot direction"))
    shot_angle = st.slider(tr("Góc bắn (độ)", "Shot angle (degrees)"), -180.0, 180.0, 0.0, 1.0)
    st.caption(tr("0° = sang phải · 90° = lên trên · 180° = sang trái", "0° = right · 90° = up · 180° = left"))

c1,c2,c3 = st.columns(3)
with c1:
    st.subheader(tr("Bi cái", "Cue ball"))
    cue_x = st.number_input(tr("X bi cái", "Cue ball X"), 0.05, 1.95, 0.55, 0.01, key="cx")
    cue_y = st.number_input(tr("Y bi cái", "Cue ball Y"), 0.05, 0.95, 0.48, 0.01, key="cy")
with c2:
    st.subheader(tr("Bi mục tiêu", "Object ball"))
    obj_x = st.number_input(tr("X bi mục tiêu", "Object ball X"), 0.05, 1.95, 1.10, 0.01, key="ox")
    obj_y = st.number_input(tr("Y bi mục tiêu", "Object ball Y"), 0.05, 0.95, 0.52, 0.01, key="oy")
with c3:
    st.subheader(tr("Lỗ muốn đánh", "Target pocket"))
    pocket_index = st.selectbox(tr("Chọn lỗ", "Select pocket"), options=list(range(6)),
        format_func=lambda i: ([tr("Dưới trái","Bottom-left"),tr("Dưới giữa","Bottom-middle"),tr("Dưới phải","Bottom-right"),tr("Trên trái","Top-left"),tr("Trên giữa","Top-middle"),tr("Trên phải","Top-right")])[i], index=2)

cue = np.array([cue_x,cue_y]); obj = np.array([obj_x,obj_y]); pocket = POCKETS[pocket_index]
try:
    result = analyze_shot(cue,obj,pocket)
    incoming = result.ghost-cue
    cue_path = simulate_cue_path(cue,incoming,power,spin_x,spin_y) if show_cue_path else None

    fig, ax = plt.subplots(figsize=(12,6))
    ax.set_xlim(-0.08,2.08); ax.set_ylim(-0.08,1.08); ax.set_aspect("equal")
    ax.set_facecolor("#176b43")
    ax.add_patch(plt.Rectangle((0,0),2,1,fill=False,linewidth=5,edgecolor="#7b4a25"))
    for p in POCKETS:
        ax.add_patch(plt.Circle(p,0.045,color="#101010",zorder=5))
    # Lỗ được chọn
    ax.add_patch(plt.Circle(pocket,0.052,fill=False,color="yellow",linewidth=2,zorder=6))
    ax.add_patch(plt.Circle(cue,BALL_R,color="white",ec="black",zorder=8))
    ax.add_patch(plt.Circle(obj,BALL_R,color="#f2c230",ec="black",zorder=8))
    ax.add_patch(plt.Circle(result.ghost,BALL_R,fill=False,ls="--",lw=2,color="#d8e8ff",zorder=7))
    ax.plot([cue[0],result.ghost[0]],[cue[1],result.ghost[1]],"--",color="white",lw=2,label=tr("Đường ngắm bi cái","Cue-ball aiming line"))
    ax.plot([obj[0],pocket[0]],[obj[1],pocket[1]],color="#ffe45c",lw=2.5,label=tr("Đường bi mục tiêu","Object-ball path"))
    if cue_path is not None:
        ax.plot(cue_path[:,0],cue_path[:,1],color="#55d7ff",lw=1.8,label=tr("Quỹ đạo bi cái (mô phỏng)","Cue-ball trajectory (simulation)"))
    ax.text(cue[0],cue[1]+0.07,tr("Bi cái","Cue ball"),ha="center",color="white",weight="bold")
    ax.text(obj[0],obj[1]+0.07,tr("Bi mục tiêu","Object ball"),ha="center",color="white",weight="bold")
    ax.text(result.ghost[0],result.ghost[1]-0.075,tr("Bi ảo","Ghost ball"),ha="center",color="white")
    ax.set_xticks(np.arange(0,2.01,0.25)); ax.set_yticks(np.arange(0,1.01,0.25))
    ax.grid(alpha=.18); ax.legend(loc="upper right")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    st.subheader(tr("Kết quả phân tích", "Analysis results"))
    a,b,c = st.columns(3)
    a.metric(tr("Góc cắt","Cut angle"),f"{result.cut_angle_deg:.1f}°")
    b.metric(tr("Điểm bi ảo X","Ghost-ball X"),f"{result.ghost[0]:.3f}")
    c.metric(tr("Điểm bi ảo Y","Ghost-ball Y"),f"{result.ghost[1]:.3f}")
    st.subheader(tr("Quỹ đạo dự đoán theo hướng và lực", "Predicted trajectory by direction and power"))
    effective_power = min(1.0, power * force_multiplier(cue_force))
    effective_spin_x = spin_x * spin_multiplier(cue_spin)
    effective_spin_y = spin_y * spin_multiplier(cue_spin)
    predicted_paths = simulate_shot(cue, [obj], shot_angle, effective_power, effective_spin_x, effective_spin_y)
    fig2, ax2 = plt.subplots(figsize=(12,6))
    ax2.set_xlim(-0.08,2.08); ax2.set_ylim(-0.08,1.08); ax2.set_aspect("equal")
    ax2.set_facecolor("#176b43")
    ax2.add_patch(plt.Rectangle((0,0),2,1,fill=False,linewidth=5,edgecolor="#7b4a25"))
    for pp in POCKETS:
        ax2.add_patch(plt.Circle(pp,0.045,color="#101010",zorder=5))
    ax2.plot(cue[0],cue[1],"o",color="white",markersize=10,label="Bi cái")
    ax2.plot(obj[0],obj[1],"o",color="#f2c230",markersize=10,label="Bi mục tiêu")
    if len(predicted_paths)>0 and len(predicted_paths[0])>1:
        ax2.plot(predicted_paths[0][:,0],predicted_paths[0][:,1],color="#5de0ff",lw=2.4,label=tr("Đường bi cái","Cue-ball path"))
    if len(predicted_paths)>1 and len(predicted_paths[1])>1:
        ax2.plot(predicted_paths[1][:,0],predicted_paths[1][:,1],color="#ffdf55",lw=2.4,label=tr("Đường bi mục tiêu","Object-ball path"))
    ax2.grid(alpha=.18); ax2.legend(loc="upper right")
    ax2.set_title(f"{cue_name} · Hướng {shot_angle:.0f}° · Lực kéo {power:.2f} · Lực mô phỏng {effective_power:.2f} · Spin {cue_spin}/10")
    st.pyplot(fig2, use_container_width=True)
    plt.close(fig2)
    st.caption("Đường dự đoán dùng Force/Spin của cơ làm hệ số hiệu chỉnh. Aim và Time hiện dùng để mô tả hỗ trợ ngắm/thời gian, không tự thay đổi động lực học. Các hệ số cần hiệu chuẩn bằng thử nghiệm trong game.")

    st.write("**Nhận xét:**")
    for note in result.notes: st.write("- "+note)
    st.write(f"**Hướng bi mục tiêu:** ({result.object_direction[0]:.3f}, {result.object_direction[1]:.3f})")
    st.write(f"**Hướng tiếp tuyến bi cái sau va chạm:** ({result.cue_after[0]:.3f}, {result.cue_after[1]:.3f})")
except Exception as e:
    st.error(f"Không thể tính cú đánh: {e}")

st.divider()
st.subheader(tr("Công cụ tính đường băng một lần", "One-cushion bank calculator"))
wall = st.selectbox(tr("Chọn băng phản xạ", "Choose cushion"),["left","right","top","bottom"],
    format_func=lambda x: {"left":tr("Băng trái","Left cushion"),"right":tr("Băng phải","Right cushion"),"top":tr("Băng trên","Top cushion"),"bottom":tr("Băng dưới","Bottom cushion")}[x])
bank_point = bank_aim_point(cue,obj,wall)
if bank_point is None:
    st.warning(tr("Không tìm được giao điểm hợp lệ cho cấu hình hiện tại.", "No valid cushion intersection found for the current setup."))
else:
    st.success(tr(f"Điểm chạm băng dự kiến: X = {bank_point[0]:.3f}, Y = {bank_point[1]:.3f}", f"Estimated cushion contact point: X = {bank_point[0]:.3f}, Y = {bank_point[1]:.3f}"))
    st.caption(tr("Phương pháp ảnh gương: chính xác cho hình học phản xạ lý tưởng; chưa tính độ bật, ma sát, xoáy và miệng lỗ.", "Mirror-image method: exact for ideal reflection geometry; cushion response, friction, spin and pocket jaws are not included."))

st.divider()
st.subheader(tr("Thử tải ảnh bàn đấu", "Upload a table screenshot"))
uploaded = st.file_uploader(tr("Chọn ảnh chụp màn hình bàn 8 Ball Pool", "Choose an 8 Ball Pool table screenshot"), type=["png","jpg","jpeg"])
if uploaded:
    image = Image.open(uploaded)
    st.image(image, caption=tr("Ảnh tham chiếu – bản hiện tại chưa tự nhận diện tọa độ bi.", "Reference image – ball coordinates are not automatically detected in this version."), use_container_width=True)
    st.info(tr("Có thể bổ sung mô-đun OpenCV để phát hiện bàn, lỗ và bi; cần hiệu chỉnh theo giao diện, góc chụp và chất lượng ảnh.", "An OpenCV module can be added to detect the table, pockets and balls; calibration depends on the UI, camera angle and image quality."))

with st.expander(tr("Giới hạn và giả định của mô hình", "Model limitations and assumptions")):
    st.markdown("""
    - """ + tr("Bàn được chuẩn hóa thành hình chữ nhật 2:1; tọa độ được nhập thủ công.", "The table is normalized to a 2:1 rectangle; coordinates are entered manually.") + """
    - """ + tr("Bi được coi là hình tròn đồng nhất; va chạm và đường tiếp tuyến là mô hình lý tưởng.", "Balls are modeled as identical circles; collisions and tangent paths are idealized.") + """
    - """ + tr("Xoáy và lực là hiệu ứng gần đúng, không phải thông số nội bộ đã xác nhận của game.", "Spin and power effects are approximations, not confirmed internal game parameters.") + """
    - """ + tr("Chưa mô phỏng đầy đủ ma sát, độ nảy từng băng, miệng lỗ và thuật toán vật lý riêng của 8 Ball Pool.", "Full friction, cushion response, pocket jaws and the proprietary 8 Ball Pool physics are not yet modeled.") + """
    """)
