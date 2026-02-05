import streamlit as st
import boto3
import re
from io import BytesIO

st.set_page_config(page_title="Polly 음성 튜너", page_icon="🎙️", layout="wide")

# Polly 클라이언트
@st.cache_resource
def get_polly_client():
    return boto3.client('polly', region_name='ap-northeast-2')

polly = get_polly_client()

# 세션 상태 초기화
if 'pitch' not in st.session_state:
    st.session_state.pitch = 0
if 'rate' not in st.session_state:
    st.session_state.rate = 100
if 'volume' not in st.session_state:
    st.session_state.volume = 'medium'
if 'engine' not in st.session_state:
    st.session_state.engine = 'neural'
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def generate_speech(text, pitch, rate, volume, engine):
    """Polly로 음성 생성"""
    try:
        if engine == 'neural':
            # Neural 엔진: pitch 지원 안됨, rate와 volume만 사용
            ssml = f'''<speak>
                <prosody rate="{rate}%" volume="{volume}">
                    {text}
                </prosody>
            </speak>'''
        else:
            # Standard 엔진: pitch 사용 가능
            pitch_str = f"+{pitch}%" if pitch >= 0 else f"{pitch}%"
            ssml = f'''<speak>
                <prosody pitch="{pitch_str}" rate="{rate}%" volume="{volume}">
                    {text}
                </prosody>
            </speak>'''

        response = polly.synthesize_speech(
            Text=ssml,
            TextType='ssml',
            OutputFormat='mp3',
            VoiceId='Seoyeon',
            Engine=engine,
            SampleRate='24000'
        )

        audio_data = response['AudioStream'].read()
        return audio_data, None
    except Exception as e:
        return None, str(e)

def parse_chat_command(message):
    """자연어 명령을 파싱하여 설정 변경"""
    message = message.lower()
    changes = []

    # 톤/피치 조절
    if '톤' in message or '피치' in message or 'pitch' in message:
        if '낮' in message or '저' in message or 'low' in message:
            amount = -5
            if '많이' in message or '더' in message:
                amount = -10
            if '아주' in message or '매우' in message:
                amount = -15
            st.session_state.pitch = max(-20, st.session_state.pitch + amount)
            changes.append(f"톤을 낮췄습니다 (현재: {st.session_state.pitch}%)")
        elif '높' in message or '고' in message or 'high' in message:
            amount = 5
            if '많이' in message or '더' in message:
                amount = 10
            if '아주' in message or '매우' in message:
                amount = 15
            st.session_state.pitch = min(20, st.session_state.pitch + amount)
            changes.append(f"톤을 높였습니다 (현재: {st.session_state.pitch}%)")

    # 속도 조절
    if '속도' in message or '빠르' in message or '느리' in message or 'rate' in message or 'speed' in message:
        if '빠르' in message or 'fast' in message:
            amount = 10
            if '많이' in message or '더' in message:
                amount = 20
            if '아주' in message or '매우' in message:
                amount = 30
            st.session_state.rate = min(150, st.session_state.rate + amount)
            changes.append(f"속도를 높였습니다 (현재: {st.session_state.rate}%)")
        elif '느리' in message or '천천' in message or 'slow' in message:
            amount = -10
            if '많이' in message or '더' in message:
                amount = -20
            if '아주' in message or '매우' in message:
                amount = -30
            st.session_state.rate = max(50, st.session_state.rate + amount)
            changes.append(f"속도를 낮췄습니다 (현재: {st.session_state.rate}%)")

    # 볼륨 조절
    if '볼륨' in message or '음량' in message or '소리' in message or 'volume' in message:
        if '크' in message or '높' in message or 'loud' in message:
            if st.session_state.volume == 'soft':
                st.session_state.volume = 'medium'
            elif st.session_state.volume == 'medium':
                st.session_state.volume = 'loud'
            elif st.session_state.volume == 'loud':
                st.session_state.volume = 'x-loud'
            changes.append(f"볼륨을 높였습니다 (현재: {st.session_state.volume})")
        elif '작' in message or '낮' in message or '줄' in message or 'soft' in message:
            if st.session_state.volume == 'x-loud':
                st.session_state.volume = 'loud'
            elif st.session_state.volume == 'loud':
                st.session_state.volume = 'medium'
            elif st.session_state.volume == 'medium':
                st.session_state.volume = 'soft'
            elif st.session_state.volume == 'soft':
                st.session_state.volume = 'x-soft'
            changes.append(f"볼륨을 낮췄습니다 (현재: {st.session_state.volume})")

    # 음질/엔진 조절
    if '음질' in message or '엔진' in message or 'quality' in message or 'engine' in message:
        if '좋' in message or '높' in message or 'neural' in message or '뉴럴' in message:
            st.session_state.engine = 'neural'
            changes.append("Neural 엔진으로 변경했습니다 (고음질, pitch 조절 불가)")
        elif '낮' in message or 'standard' in message or '스탠다드' in message:
            st.session_state.engine = 'standard'
            changes.append("Standard 엔진으로 변경했습니다 (pitch 조절 가능)")

    # 초기화
    if '초기화' in message or '리셋' in message or 'reset' in message:
        st.session_state.pitch = 0
        st.session_state.rate = 100
        st.session_state.volume = 'medium'
        st.session_state.engine = 'neural'
        changes.append("모든 설정을 초기화했습니다")

    return changes

# UI 레이아웃
st.title("🎙️ Amazon Polly 음성 튜너")
st.markdown("실시간으로 음성 설정을 조절하고 바로 들어보세요!")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("⚙️ 수동 설정")

    # 엔진 선택
    engine = st.radio(
        "엔진 선택",
        ['neural', 'standard'],
        index=0 if st.session_state.engine == 'neural' else 1,
        horizontal=True,
        help="Neural: 고음질(pitch 조절 불가) | Standard: pitch 조절 가능"
    )
    st.session_state.engine = engine

    # 톤(pitch) - Standard 엔진에서만 활성화
    pitch_disabled = (engine == 'neural')
    pitch = st.slider(
        f"톤 (Pitch) {'⚠️ Neural에서는 미적용' if pitch_disabled else ''}",
        min_value=-20, max_value=20, value=st.session_state.pitch,
        disabled=pitch_disabled,
        help="낮은 값 = 낮은 톤, 높은 값 = 높은 톤"
    )
    if not pitch_disabled:
        st.session_state.pitch = pitch

    # 속도(rate)
    rate = st.slider(
        "속도 (Rate)",
        min_value=50, max_value=150, value=st.session_state.rate,
        help="낮은 값 = 느리게, 높은 값 = 빠르게"
    )
    st.session_state.rate = rate

    # 볼륨
    volume_options = ['x-soft', 'soft', 'medium', 'loud', 'x-loud']
    volume_idx = volume_options.index(st.session_state.volume) if st.session_state.volume in volume_options else 2
    volume = st.select_slider(
        "볼륨 (Volume)",
        options=volume_options,
        value=st.session_state.volume
    )
    st.session_state.volume = volume

    # 현재 설정 표시
    st.markdown("---")
    st.markdown("**현재 설정:**")
    st.code(f"엔진: {st.session_state.engine}\n톤: {st.session_state.pitch}%\n속도: {st.session_state.rate}%\n볼륨: {st.session_state.volume}")

with col2:
    st.subheader("💬 채팅으로 조절")
    st.markdown("예시: `톤 낮춰줘`, `속도 더 빠르게`, `볼륨 좀 줄여줘`, `음질 좋게 해줘`")

    # 채팅 히스토리 표시
    chat_container = st.container(height=200)
    with chat_container:
        for chat in st.session_state.chat_history[-10:]:  # 최근 10개만 표시
            if chat['role'] == 'user':
                st.markdown(f"🧑 **나:** {chat['content']}")
            else:
                st.markdown(f"🤖 **시스템:** {chat['content']}")

    # 채팅 입력
    chat_input = st.chat_input("명령어를 입력하세요...")
    if chat_input:
        st.session_state.chat_history.append({'role': 'user', 'content': chat_input})
        changes = parse_chat_command(chat_input)
        if changes:
            response = " | ".join(changes)
        else:
            response = "명령을 이해하지 못했습니다. 예: '톤 낮춰줘', '속도 빠르게', '볼륨 줄여줘'"
        st.session_state.chat_history.append({'role': 'assistant', 'content': response})
        st.rerun()

st.markdown("---")

# 텍스트 입력 및 음성 생성
st.subheader("🎤 음성 생성")
text_input = st.text_area(
    "읽을 텍스트 입력",
    value="안녕하세요. 아마존 폴리의 서연 음성으로 톤 비교 테스트를 진행하고 있습니다.",
    height=100
)

col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])

with col_btn1:
    generate_btn = st.button("🔊 음성 생성", type="primary", use_container_width=True)

with col_btn2:
    reset_btn = st.button("🔄 설정 초기화", use_container_width=True)
    if reset_btn:
        st.session_state.pitch = 0
        st.session_state.rate = 100
        st.session_state.volume = 'medium'
        st.session_state.engine = 'neural'
        st.rerun()

if generate_btn:
    with st.spinner("음성 생성 중..."):
        audio_data, error = generate_speech(
            text_input,
            st.session_state.pitch,
            st.session_state.rate,
            st.session_state.volume,
            st.session_state.engine
        )

        if error:
            st.error(f"오류 발생: {error}")
        else:
            st.success("음성 생성 완료!")
            st.audio(audio_data, format='audio/mp3')

            # 다운로드 버튼
            st.download_button(
                label="💾 MP3 다운로드",
                data=audio_data,
                file_name=f"polly_{st.session_state.engine}_p{st.session_state.pitch}_r{st.session_state.rate}.mp3",
                mime="audio/mp3"
            )

# 사용 가이드
with st.expander("📖 사용 가이드"):
    st.markdown("""
    ### 엔진 선택
    - **Neural**: 딥러닝 기반 고음질 음성 (pitch 조절 불가)
    - **Standard**: 기존 TTS, pitch 조절 가능하나 음질이 떨어질 수 있음

    ### 채팅 명령어 예시
    | 명령어 | 효과 |
    |--------|------|
    | `톤 낮춰줘` | pitch -5% |
    | `톤 많이 낮춰줘` | pitch -10% |
    | `톤 아주 많이 낮춰줘` | pitch -15% |
    | `속도 빠르게` | rate +10% |
    | `속도 느리게` | rate -10% |
    | `볼륨 높여줘` | volume 한 단계 증가 |
    | `음질 좋게 해줘` | Neural 엔진으로 변경 |
    | `초기화` | 모든 설정 리셋 |

    ### 팁
    - 낮은 톤 + 좋은 음질을 원하면: Standard 엔진에서 pitch를 -5% ~ -10% 정도로 조절
    - 자연스러운 음성을 원하면: Neural 엔진 + rate/volume 조절
    """)
