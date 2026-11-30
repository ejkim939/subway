import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

인증키 = st.secrets["seoulkey"]

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="서울시 지하철 승하차 분석", layout="wide")

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.2rem;
        }
        .centered-title {
            text-align: center;
        }
        .section-card {
            background: linear-gradient(135deg, #f8fafc 0%, #eff6ff 100%);
            border: 1px solid #dbeafe;
            border-radius: 14px;
            padding: 18px 22px;
            margin-bottom: 16px;
        }
        .section-title {
            font-size: 1.15rem;
            font-weight: 700;
            color: #1e3a8a;
            margin-bottom: 12px;
        }
        .top3-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-left: 5px solid #2563eb;
            border-radius: 12px;
            padding: 14px 18px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
        .top3-rank {
            font-size: 0.9rem;
            font-weight: 700;
            color: #2563eb;
            margin-bottom: 4px;
        }
        .top3-station {
            font-size: 1.25rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 4px;
        }
        .top3-value {
            font-size: 1rem;
            font-weight: 600;
            color: #334155;
        }
        div[data-testid="stMetric"] {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 18px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    menu = st.radio(
        "분석 메뉴 선택",
        ("(1) 역명 호선명 승하차", "(2) 시간대별 총승객수"),
    )
    if menu == "(1) 역명 호선명 승하차":
        selected_date = st.date_input("사용일자", value=None)
        selected_ym_str = ""
    else:
        selected_date = None
        selected_ym_str = st.text_input("사용년월 (예: 202611)", value="").strip()

st.markdown(
    '<h1 class="centered-title">서울시 지하철 승하차 인원 분석 대시보드</h1>',
    unsafe_allow_html=True,
)

with st.expander("프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown(
        """
- 본 프로젝트는 서울 열린데이터광장 Open API를 활용하여 서울시 지하철 이용 현황을 분석하고 시각화하는 웹 애플리케이션입니다.
- **(1) 역명 호선명 승하차**: 선택한 사용일자(`CardSubwayStatsNew`) 기준으로 역·노선별 승차 및 하차 인원 데이터를 수집합니다.
- 수집된 데이터의 행 수, 결측치, 중복 행 여부를 점검하고, 총승객수(승차 + 하차)의 최대·최소·평균 통계를 산출합니다.
- 역명 기준 총승객수 상위 3개 역 순위를 정리하며, 역명(호선명) 기준 상위 10개 항목의 총승객수 막대그래프와 승·하차 추이 선그래프를 함께 제공합니다.
- **(2) 시간대별 총승객수**: 입력한 사용년월(`CardSubwayTime`) 데이터를 조회한 뒤, 해당 월에 존재하는 역명을 선택하여 시간대별 이용 패턴을 분석합니다.
- 오전 5시부터 오후 11시(05시~23시)까지 각 시간대의 승차 및 하차 인원을 합산해 시간대별 총승객수를 계산합니다.
- 막대그래프 위에 시간대별 승객 수를 표기하여 출퇴근 및 특정 시간대 혼잡도를 직관적으로 비교할 수 있도록 구성했습니다.
- 사이드바에서 분석 유형과 조회 조건을 선택하면 메인 화면에 선택 정보와 분석 결과가 즉시 반영됩니다.
- API 응답에 해당 일자·년월의 데이터가 없거나 인증키가 누락된 경우 안내 메시지를 통해 안전한 재입력을 지원합니다.
"""
    )
    st.error('README.md 파일에서 더 자세한 설명서를 볼 수 있습니다. (우측 상단의 깃허브 아이콘 클릭)')

if menu == "(1) 역명 호선명 승하차":
    if selected_date is not None:
        use_ymd = selected_date.strftime("%Y%m%d")
        formatted_date = f"{selected_date.year}년 {selected_date.month:02d}월 {selected_date.day:02d}일"
        st.subheader(f"사용 일자 : {formatted_date}")
    else:
        st.subheader("사용 일자 : 미선택")
else:
    formatted_ym = (
        f"{selected_ym_str[:4]}년 {selected_ym_str[4:6]}월"
        if len(selected_ym_str) == 6 and selected_ym_str.isdigit()
        else (selected_ym_str if selected_ym_str else "미입력")
    )
    st.subheader(f"사용 년월: {formatted_ym}")

st.divider()

if not 인증키:
    st.error("환경변수 `seoulkey`가 설정되어 있지 않습니다. `.env` 파일을 확인해주세요.")
    st.stop()

if menu == "(1) 역명 호선명 승하차":
    if selected_date is None:
        st.info("사이드바에서 사용일자를 선택해주세요.")
        st.stop()

    use_ymd = selected_date.strftime("%Y%m%d")
    url = f"http://openapi.seoul.go.kr:8088/{인증키}/json/CardSubwayStatsNew/1/1000/{use_ymd}"

    try:
        response = requests.get(url, timeout=15)
        data = response.json()
    except Exception:
        st.warning("데이터를 불러오는 중 오류가 발생했습니다. 다시 시도해주세요.")
        st.stop()

    if (
        "CardSubwayStatsNew" not in data
        or "row" not in data["CardSubwayStatsNew"]
        or len(data["CardSubwayStatsNew"]["row"]) == 0
    ):
        st.warning("해당 사용일자의 데이터가 없습니다. 다른 날짜를 선택해주세요.")
        st.stop()

    rows = data["CardSubwayStatsNew"]["row"]
    df = pd.DataFrame(rows)
    df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
    df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")

    st.markdown('<div class="section-title">📊 데이터 기본 정보</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
    c2.metric("결측치", f"{int(df.isnull().sum().sum()):,} 개")
    c3.metric("중복 행", f"{int(df.duplicated().sum()):,} 개")

    st.markdown("")

    df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

    st.markdown('<div class="section-title">📈 총승객수 통계 요약</div>', unsafe_allow_html=True)
    s1, s2, s3 = st.columns(3)
    s1.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
    s2.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
    s3.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

    st.markdown("")

    st.markdown('<div class="section-title">🏆 역명별 총승객수 상위 3개 역</div>', unsafe_allow_html=True)
    top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
    medals = ["🥇 1위", "🥈 2위", "🥉 3위"]
    t_cols = st.columns(3)
    for idx, (station, total) in enumerate(top3.items()):
        with t_cols[idx]:
            st.markdown(
                f"""
                <div class="top3-card">
                    <div class="top3-rank">{medals[idx]}</div>
                    <div class="top3-station">{station}</div>
                    <div class="top3-value">{total:,.0f}명</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("")

    df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
    grouped = df.groupby("역명(호선명)", as_index=False)[
        ["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]
    ].sum()
    top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

    st.write("")
    st.write("")

    st.markdown('<div class="section-title">📉 역명(호선명) 승하차 인원 상위 10개 시각화</div>', unsafe_allow_html=True)

    fig, ax1 = plt.subplots(figsize=(14, 7))
    x = np.arange(len(top10))
    ax1.bar(x, top10["총승객수"], width=0.8, color="skyblue", label="총승객수")
    ax1.set_ylabel("총승객수")
    ax1.yaxis.grid(True)

    ax2 = ax1.twinx()
    ax2.plot(x, top10["GTON_TNOPE"], marker="o", color="darkorange", label="승차총승객수")
    ax2.plot(x, top10["GTOFF_TNOPE"], marker="s", color="blue", label="하차총승객수")
    ax2.set_ylabel("승하차 승객수")
    ax2.set_yticks(np.arange(0, 140001, 20000))
    ax2.set_ylim(0, 140000)

    ax1.set_xticks(x)
    ax1.set_xticklabels(top10["역명(호선명)"], rotation=45, ha="right")

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper right")

    plt.title(f"[{formatted_date}] 지하철 역명(호선명) 기준 승하차 인원 상위 10개 항목")
    plt.tight_layout()
    st.pyplot(fig)

else:
    if not selected_ym_str:
        st.info("사이드바에 사용년월(예: 202611)을 입력해주세요.")
        st.stop()

    url = f"http://openapi.seoul.go.kr:8088/{인증키}/json/CardSubwayTime/1/1000/{selected_ym_str}"
    try:
        response = requests.get(url, timeout=15)
        data = response.json()
        if "CardSubwayTime" not in data or "row" not in data["CardSubwayTime"]:
            st.warning("자료가 없습니다. 다시 입력해주세요.")
            st.stop()
        rows = data["CardSubwayTime"]["row"]
        if not rows:
            st.warning("자료가 없습니다. 다시 입력해주세요.")
            st.stop()
    except Exception:
        st.warning("자료가 없습니다. 다시 입력해주세요.")
        st.stop()

    station_list = sorted({row["STTN"] for row in rows if "STTN" in row and row["STTN"]})
    if not station_list:
        st.warning("역명 정보를 찾을 수 없습니다.")
        st.stop()

    placeholder = " 분석할 역명을 선택"
    station_options = [placeholder] + station_list

    with st.sidebar:
        station_name = st.selectbox("분석할 역명 선택", station_options, index=0)

    if station_name == placeholder:
        st.info("사이드바에서 분석할 역명을 선택해주세요.")
        st.stop()

    station_data = [row for row in rows if row.get("STTN") == station_name]
    hours = [f"{i:02d}시" for i in range(5, 24)]
    passengers = [0] * 19

    for row in station_data:
        for idx, hour in enumerate(range(5, 24)):
            on_key = f"HR_{hour}_GET_ON_NOPE"
            off_key = f"HR_{hour}_GET_OFF_NOPE"
            passengers[idx] += int(row.get(on_key, 0)) + int(row.get(off_key, 0))

    st.subheader(f"역명 : {station_name}")

    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(hours, passengers, width=0.8)

    ax.set_title(f"[{selected_ym_str[:4]}년 {selected_ym_str[4:6]}월] [{station_name}]역 시간대별 총승객수")
    ax.set_xlabel("시간대")
    ax.set_ylabel("총승객수(명)")

    for bar in bars:
        yval = bar.get_height()
        if yval > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                yval,
                f"{int(yval):,}",
                ha="center",
                va="bottom",
                rotation=45,
            )

    plt.tight_layout()
    st.pyplot(fig)