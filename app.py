import streamlit as st

# 페이지 기본 설정
st.set_page_config(
    page_title="통합 허용소비량 판정 대시보드",
    page_icon="🧪",
    layout="wide"
)

# 커스텀 CSS 적용 (HWP 굴림체 폰트 시뮬레이션 및 디자인 개선)
st.markdown("""
<style>
    .main { background-color: #eef2f5; }
    h1 { color: #0d47a1; font-size: 26px !important; border-bottom: 3px solid #1976d2; padding-bottom: 10px; }
    .stCard { background: #f8f9fa; padding: 20px; border-radius: 8px; border: 1px solid #e0e0e0; margin-bottom: 20px; }
    .hwp-output {
        background: #ffffff;
        border: 1px solid #333333;
        padding: 20px;
        font-family: 'Gulim', 'Malgun Gothic', monospace;
        font-size: 13px;
        line-height: 1.6;
        color: #000000;
        white-space: pre;
        overflow-x: auto;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# 세션 상태 초기화 (데이터 리스트 보존)
if 'data_list' not in st.session_state:
    st.session_state.data_list = []

# 한글(2Byte)과 영문/숫자(1Byte) 폭 계산 함수
def get_byte_len(text):
    length = 0
    for char in str(text):
        length += 2 if ord(char) > 128 else 1
    return length

# 목표 폭(target byte) 기준 가운데 정렬 함수
def pad_c(text, target):
    text_str = str(text)
    pad = target - get_byte_len(text_str)
    if pad > 0:
        pad_left = pad // 2
        pad_right = pad - pad_left
        return ' ' * pad_left + text_str + ' ' * pad_right
    return text_str

st.title("🧪 통합 허용소비량 판정 대시보드")

# 레이아웃 분할 (2단 그리드)
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 1. 대상물질 및 취급 정보")
    with st.container():
        prod_name = st.text_input("제품명", value="", placeholder="예: 6가크롬발색시약")
        name = st.text_input("대상물질명", value="", placeholder="예: 황산")
        
        col_sub1, col_sub2 = st.columns(2)
        with col_sub1:
            content_pct = st.number_input("함유량 (%)", min_value=0.0, max_value=100.0, value=100.0, step=0.1)
        with col_sub2:
            grav = st.number_input("비중", min_value=0.0, value=1.000, step=0.001)
            
        col_sub3, col_sub4 = st.columns(2)
        with col_sub3:
            qty = st.number_input("월 취급량 (입력란)", min_value=0.0, value=0.0, step=0.1)
        with col_sub4:
            unit = st.selectbox("단위", ["L", "kg"])
            
        qty_type_options = {
            "월 (전체 취급)": "month",
            "1회/월": "1", "2회/월": "2", "3회/월": "3", "4회/월": "4", "5회/월": "5",
            "6회/월": "6", "7회/월": "7", "8회/월": "8", "9회/월": "9", "10회/월": "10"
        }
        selected_qty_label = st.selectbox("취급 빈도 (입력방식)", list(qty_type_options.keys()))
        qty_type = qty_type_options[selected_qty_label]

with col2:
    st.markdown("### 2. 작업 환경 및 특수 조건")
    with st.container():
        # 월 취급일 경우에만 작업일수/시간 표시
        if qty_type == "month":
            col_w1, col_w2 = st.columns(2)
            with col_w1:
                work_days = st.number_input("월 작업일수 (일)", min_value=1, value=20)
            with col_w2:
                work_hours = st.number_input("일 작업시간 (시간)", min_value=1, value=8)
        else:
            work_days = 20
            work_hours = 8
            st.info("ℹ️ 횟수별 분할 취급 시 작업일수/시간 계산이 적용되지 않습니다.")

        st.markdown("##### 작업장 체적 계산 (가로 x 세로 x 높이)")
        col_d1, col_d2, col_d3 = st.columns(3)
        with col_d1:
            dim_w = st.number_input("가로(m)", value=10.0, step=0.5)
        with col_d2:
            dim_l = st.number_input("세로(m)", value=5.0, step=0.5)
        with col_d3:
            dim_h = st.number_input("높이(m)", value=4.0, step=0.5)
            
        calc_vol = dim_w * dim_l * dim_h
        if calc_vol > 150:
            room = 150.0
            st.warning(f"⚠️ 계산된 체적({calc_vol}㎥)이 150㎥을 초과하여 최대 한도인 150.0㎥으로 적용됩니다.")
        else:
            room = calc_vol
            st.success(f"적용 체적: {room} ㎥")

# 버튼 액션
btn_col1, btn_col2 = st.columns([4, 1])
with btn_col1:
    if st.button("➕ 데이터 추가 및 HWP 양식 생성", use_container_width=True):
        if not prod_name or not name:
            st.error("제품명과 대상물질명을 모두 입력해주세요.")
        else:
            multiplier = content_pct / 100.0
            
            # 총 중량(g) 계산
            total_grams = (qty * 1000 * grav) if unit == "L" else (qty * 1000)
            actual_grams = total_grams * multiplier
            
            # 시간당 소비량 계산
            if qty_type == "month":
                hourly_usage = actual_grams / (work_days * work_hours)
                display_qty = f"월 {qty}{unit}"
            else:
                n = int(qty_type)
                hourly_usage = actual_grams / n
                # 소수점 정리
                session_qty_val = round(qty / n, 2)
                session_qty_str = str(int(session_qty_val)) if session_qty_val.is_integer() else str(session_qty_val)
                display_qty = f"{n}회/월 {session_qty_str}{unit}"
                
            allowance = room / 15.0
            verdict = "측정대상" if hourly_usage > allowance else "측정비대상"
            
            # 소수점 포맷팅
            pct_str = f"{content_pct:g}" if isinstance(content_pct, float) else str(content_pct)
            
            st.session_state.data_list.append({
                "prodName": prod_name,
                "name": name,
                "qtyType": qty_type,
                "contentPct": pct_str,
                "displayGrav": f"{grav:.3f}",
                "displayQty": display_qty,
                "hourly": f"{hourly_usage:.2f}",
                "room": int(room) if room.is_integer() else room,
                "allow": f"{allowance:.1f}",
                "verdict": verdict
            })
            st.success("데이터가 성공적으로 추가되었습니다!")

with btn_col2:
    if st.button("🔄 초기화", use_container_width=True):
        st.session_state.data_list = []
        st.rerun()

# 텍스트 출력 생성 로직
evidence_header = (
    "---------------------------------------------------------------------------------------------------\n"
    "         제품명          대상물질   함유량(%)   비중        취급량(L,kg)      시간당 소비량(g/hr)  \n"
    "===================================================================================================\n"
)

result_header = (
    "---------------------------------------------------------------------------------------------------\n"
    "        제품명       대상물질  시간당 소비량(g/hr)  작업장 체적(㎥) 허용소비량(g/hr)      판정      \n"
    "===================================================================================================\n"
)

if not st.session_state.data_list:
    evidence_text = evidence_header + "(데이터를 입력하세요)\n" + "---------------------------------------------------------------------------------------------------"
    result_text = result_header + "(데이터를 입력하세요)\n" + "---------------------------------------------------------------------------------------------------"
else:
    ev_body = ""
    rs_body = ""
    for d in st.session_state.data_list:
        eProd = pad_c(d["prodName"], 19)
        eName = pad_c(d["name"], 14)
        ePct  = pad_c(d["contentPct"], 10)
        eGrav = pad_c(d["displayGrav"], 9)
        eQty  = pad_c(d["displayQty"], 22)
        eHour = pad_c(d["hourly"], 22)
        ev_body += f"   {eProd}{eName}{ePct}{eGrav}{eQty}{eHour}\n"

        rProd = pad_c(d["prodName"], 16)
        rName = pad_c(d["name"], 12)
        rHour = pad_c(d["hourly"], 20)
        rRoom = pad_c(str(d["room"]), 16)
        rAllow = pad_c(d["allow"], 17)
        rVerd = pad_c(d["verdict"], 15)
        rs_body += f"   {rProd}{rName}{rHour}{rRoom}{rAllow}{rVerd}\n"

    footer = "---------------------------------------------------------------------------------------------------"
    
    # 하단 증빙 주석 추가
    has_month = any(d["qtyType"] == "month" for d in st.session_state.data_list)
    has_once = any(d["qtyType"] != "month" for d in st.session_state.data_list)
    
    footer_notes = ""
    if has_month:
        footer_notes += f"\n* 소비량이 가장 많은 월 기준으로 산출함. ({work_days}일/월, {work_hours}시간/1일 작업 기준)"
    if has_once:
        footer_notes += f"\n* 소비량이 가장 많은 1시간 기준으로 산출함."
        
    footer_notes += f"\n* 작업장 체적 : 가로 {dim_w}m, 세로 {dim_l}m, 높이 {dim_h}m = {calc_vol}㎥ "
    if calc_vol > 150:
        footer_notes += "이나 150㎥을 초과하여 공기 부피를 150㎥을 적용함."
    else:
        footer_notes += "적용함."

    evidence_text = evidence_header + ev_body + footer + footer_notes
    result_text = result_header + rs_body + footer

# 결과 출력 화면
st.markdown("---")
st.markdown("### 📄 [산출 근거] HWP 복사용")
st.caption("※ 아래 박스 안의 내용을 드래그하여 복사 후 한글(HWP)에 붙여넣고 '굴림체'로 설정하세요.")
st.markdown(f'<div class="hwp-output">{evidence_text}</div>', unsafe_allow_html=True)

st.markdown("### 📋 [판정 결과] HWP 복사용")
st.caption("※ 동일하게 복사 후 HWP에서 '굴림체' 적용 시 줄이 완벽하게 맞습니다.")
st.markdown(f'<div class="hwp-output">{result_text}</div>', unsafe_allow_html=True)
