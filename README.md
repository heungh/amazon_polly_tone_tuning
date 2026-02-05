# Amazon Polly 음성 톤 튜너

AWS Polly를 사용하여 한국어 음성(Seoyeon)의 톤, 속도, 볼륨을 실시간으로 조정하는 프로젝트입니다.

## 데모

![Demo Screen](demo_screen.png)

**주요 기능:**
- 슬라이더로 톤(pitch), 속도(rate), 볼륨(volume) 실시간 조절
- 채팅 인터페이스로 자연어 명령 지원 (예: "톤 낮춰줘", "속도 빠르게")
- Neural / Standard 엔진 선택
- 즉시 재생 및 MP3 다운로드

## 파일 구조

```
├── polly_tuner_app.py    # Streamlit 웹 앱 (메인)
├── polly_tune_test.py    # CLI 테스트 스크립트
├── polly_neural_test.py  # Neural 엔진 테스트 스크립트
├── demo_screen.png       # 데모 스크린샷
└── *.mp3                 # 생성된 음성 파일들
```

## 사전 요구사항

```bash
pip install boto3 streamlit
```

AWS 자격 증명이 설정되어 있어야 합니다 (`~/.aws/credentials` 또는 환경변수).

## 사용법

### 웹 앱 실행 (권장)

```bash
streamlit run polly_tuner_app.py
```

브라우저에서 `http://localhost:8501` 접속

### CLI 테스트

```bash
python polly_tune_test.py      # Standard 엔진 테스트
python polly_neural_test.py    # Neural 엔진 테스트
```

---

## 음질 개선 방안

### 문제점
현재 `standard` 엔진에서 `pitch` 조정 시 음성이 인위적으로 변형되어 음질 저하가 발생합니다.

### 해결책 1: Neural 엔진 사용 (권장)

Neural 엔진은 딥러닝 기반으로 더 자연스러운 음성을 생성합니다.

```python
response = polly.synthesize_speech(
    Text=ssml_text,
    TextType='ssml',
    OutputFormat='mp3',
    VoiceId='Seoyeon',
    Engine='neural'  # standard → neural 변경
)
```

> ⚠️ **주의**: Neural 엔진에서는 `<prosody pitch>` 태그가 제한적으로 작동합니다.

### 해결책 2: SSML 고급 태그 활용

```xml
<!-- 부드러운 말투 (breathing 효과) -->
<speak>
    <amazon:auto-breaths>
        안녕하세요. 자연스러운 호흡이 포함된 음성입니다.
    </amazon:auto-breaths>
</speak>

<!-- 속삭이는 효과 -->
<speak>
    <amazon:effect name="whispered">
        이것은 속삭이는 음성입니다.
    </amazon:effect>
</speak>

<!-- 강조 효과 -->
<speak>
    이것은 <emphasis level="strong">매우 중요한</emphasis> 내용입니다.
</speak>

<!-- 말하기 스타일 (Neural 전용) -->
<speak>
    <amazon:domain name="conversational">
        일상 대화처럼 자연스럽게 말합니다.
    </amazon:domain>
</speak>

<!-- 뉴스 스타일 (일부 영어 음성 전용) -->
<speak>
    <amazon:domain name="news">
        뉴스 앵커처럼 말합니다.
    </amazon:domain>
</speak>
```

### 해결책 3: 다양한 음성 ID 사용

한국어 지원 음성:
| Voice ID | Engine | 특징 |
|----------|--------|------|
| Seoyeon | standard, neural | 여성, 표준 |

영어 등 다른 언어에서는 더 다양한 음성 선택 가능합니다.

### 해결책 4: Generative 엔진 (최신)

가장 자연스러운 음성을 생성하지만, 현재 영어 등 일부 언어만 지원합니다.

```python
Engine='generative'  # 지원 언어 확인 필요
```

---

## 개선된 코드 예시

```python
import boto3

polly = boto3.client('polly', region_name='ap-northeast-2')

text = "안녕하세요. 아마존 폴리의 서연 음성으로 톤 비교 테스트를 진행하고 있습니다."

# Neural 엔진용 SSML (pitch 대신 rate와 volume 조정)
voices = {
    "calm_slow": f"""
        <speak>
            <prosody rate="85%" volume="soft">
                {text}
            </prosody>
        </speak>
    """,
    "normal": f"""
        <speak>
            {text}
        </speak>
    """,
    "energetic_fast": f"""
        <speak>
            <prosody rate="115%" volume="loud">
                {text}
            </prosody>
        </speak>
    """,
    "whispered": f"""
        <speak>
            <amazon:effect name="whispered">
                {text}
            </amazon:effect>
        </speak>
    """,
}

for name, ssml_text in voices.items():
    response = polly.synthesize_speech(
        Text=ssml_text,
        TextType='ssml',
        OutputFormat='mp3',
        VoiceId='Seoyeon',
        Engine='neural',  # Neural 엔진 사용
        SampleRate='24000'  # 고품질 샘플레이트
    )

    filename = f'{name}.mp3'
    with open(filename, 'wb') as f:
        f.write(response['AudioStream'].read())
    print(f'✅ {filename} 생성 완료')
```

---

## 음성 다양화 팁 요약

| 방법 | 효과 | 음질 영향 |
|------|------|----------|
| `Engine='neural'` | 자연스러운 음성 | ✅ 향상 |
| `prosody rate` | 말하기 속도 조절 | ✅ 유지 |
| `prosody volume` | 음량 조절 | ✅ 유지 |
| `prosody pitch` (standard) | 톤 변경 | ⚠️ 저하 |
| `amazon:effect whispered` | 속삭임 효과 | ✅ 유지 |
| `amazon:auto-breaths` | 자연스러운 호흡 | ✅ 향상 |
| `emphasis` | 단어 강조 | ✅ 유지 |
| `break` | 쉼표/멈춤 추가 | ✅ 유지 |

---

## 참고 자료

- [Amazon Polly SSML 태그 레퍼런스](https://docs.aws.amazon.com/polly/latest/dg/supportedtags.html)
- [Amazon Polly 지원 음성 목록](https://docs.aws.amazon.com/polly/latest/dg/voicelist.html)
- [Neural 음성 사용 가이드](https://docs.aws.amazon.com/polly/latest/dg/neural-voices.html)
