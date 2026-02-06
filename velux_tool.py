import streamlit as st
import pandas as pd
import math

# --- 页面配置 ---
st.set_page_config(page_title="VELUX 吊装工程安全核算系统", layout="wide")

# --- 视觉风格定制 ---
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(rgba(255, 255, 255, 0.92), rgba(255, 255, 255, 0.92)), 
                    url("https://images.unsplash.com/photo-1541888946425-d81bb19240f5?q=80&w=2000");
        background-size: cover;
    }
    .report-card {
        background-color: white;
        padding: 30px;
        border-radius: 15px;
        border-left: 10px solid #ec1c24;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    h1, h2, h3 { color: #ec1c24; }
    </style>
    """, unsafe_allow_html=True)

# --- 模拟大型吊车数据库 (含臂长限制) ---
CRANE_MASTER_DB = [
    {"name": "25t 汽车吊", "caps": {3:25.0, 10:6.5, 15:3.2, 20:1.5}, "hook_w": 0.3, "max_height": 32},
    {"name": "50t 汽车吊", "caps": {4:50.0, 10:18.5, 20:5.5, 30:2.1}, "hook_w": 0.5, "max_height": 45},
    {"name": "100t 全地面", "caps": {5:85.0, 15:25.0, 30:8.5, 45:3.2}, "hook_w": 0.9, "max_height": 60},
    {"name": "220t 全地面", "caps": {10:65.0, 25:28.0, 40:12.5, 60:4.5}, "hook_w": 1.5, "max_height": 85},
    {"name": "500t 全地面", "caps": {15:120.0, 35:48.0, 60:22.0, 80:10.5}, "hook_w": 3.2, "max_height": 120}
]

# --- 侧边栏：详尽参数录入 ---
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Velux_logo.svg/512px-Velux_logo.svg.png", width=180)
    st.header("📋 现场实测数据")
    
    with st.expander("1. 载荷参数", expanded=True):
        obj_w = st.number_input("物件净重 (t)", value=2.0)
        obj_area = st.number_input("迎风面积 (㎡)", value=5.0)
        rigging_w = st.number_input("索具/扁担梁重量 (t)", value=0.2)
        
    with st.expander("2. 空间参数", expanded=True):
        radius = st.number_input("工作半径 (m)", value=15.0)
        target_height = st.number_input("吊装高度 (m)", value=10.0)
        
    with st.expander("3. 环境与安全", expanded=True):
        wind_speed = st.slider("实时风速 (m/s)", 0, 20, 5)
        ground_type = st.selectbox("地面情况", ["混凝土/坚石", "压实填土", "普通土壤", "松软草地"])
        safety_k = st.slider("安全系数 (K)", 1.1, 1.5, 1.2)

# --- 核心计算逻辑 ---
# A. 风荷载计算 (简化公式: F = 0.613 * v^2 * A * Cd / 1000)
wind_load = (0.613 * (wind_speed**2) * obj_area * 1.2) / 1000 if wind_speed > 0 else 0

# B. 总计算载荷
def calculate_total(crane_hook_w):
    return (obj_w + rigging_w + crane_hook_w + wind_load) * safety_k

# C. 地面压力评估 (估算值)
ground_map = {"混凝土/坚石": 500, "压实填土": 250, "普通土壤": 150, "松软草地": 80}
required_pressure = 0 # 待定

# D. 自动选型
best_crane = None
final_load = 0
status_msg = ""

for crane in CRANE_MASTER_DB:
    temp_load = calculate_total(crane["hook_w"])
    # 查找性能表中对应半径的能力
    r_list = sorted(crane["caps"].keys())
    matched_r = next((r for r in r_list if r >= radius), None)
    
    if matched_r and crane["max_height"] >= target_height:
        if crane["caps"][matched_r] >= temp_load:
            best_crane = crane
            final_load = temp_load
            break

# --- 主界面展示 ---
st.title("🏗️ VELUX 吊装工程方案核算书")
st.markdown(f"**生成日期:** {pd.Timestamp.now().strftime('%Y-%m-%d')}")

if best_crane:
    st.markdown('<div class="report-card">', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("✅ 推荐设备型号")
        st.header(best_crane["name"])
        st.write(f"该机型在 {radius}m 处的额定能力为: **{best_crane['caps'][matched_r]} t**")
        
        load_ratio = (final_load / best_crane["caps"][matched_r]) * 100
        st.metric("载荷利用率", f"{load_ratio:.1f}%")
        st.progress(load_ratio / 100)
        
    with c2:
        st.subheader("⚖️ 详细计算明细")
        data = {
            "参数项": ["物件净重", "索具自重", "吊钩自重", "动态风载荷", "计算总载荷 (Qj)"],
            "数值 (t)": [obj_w, rigging_w, best_crane["hook_w"], round(wind_load, 3), round(final_load, 2)]
        }
        st.table(pd.DataFrame(data))
    
    # 地面安全警示
    est_pressure = (final_load * 1.5) / 1.0 # 假设支腿垫板1平米
    if est_pressure > ground_map[ground_type]:
        st.warning(f"⚠️ **地面承压警告**: 当前地基承载力约为 {ground_map[ground_type]} kPa，计算支腿压力约为 {int(est_pressure)} kPa。需加铺 20mm 以上钢板。")
    
    st.markdown('</div>', unsafe_allow_html=True)
else:
    st.error("### ❌ 匹配失败：当前参数超出通用吊车作业能力")
    st.info("💡 **改进建议:** \n1. 缩短幅度（半径）；\n2. 减小风载（等风速降低再施工）；\n3. 考虑模块化拆解起吊。")

# --- 视觉补充 ---
st.markdown("---")
col_img1, col_img2 = st.columns(2)
with col_img1:
    st.write("**吊装受力示意参考**")
    
with col_img2:
    st.write("**VELUX 标准化施工现场**")
    st.image("https://images.unsplash.com/photo-1581094288338-2314dddb7ecc?q=80&w=600")

# --- 导出提示 ---
st.sidebar.markdown("---")
st.sidebar.download_button("下载本计算结果 (TXT)", f"VELUX Calculation\nCrane: {best_crane['name'] if best_crane else 'None'}\nLoad: {final_load}t", "report.txt")