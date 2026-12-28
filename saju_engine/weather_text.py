# -*- coding: utf-8 -*-
"""사주날씨 v0.5.1 — 현대적 풀이방 문구 표 (고정 코드 · LLM 없음).

이 파일이 현대방 문구의 **단일 원본**이다.
- `web/index.html` 안의 `<script type="application/json" id="saju-weather-data">` 블록은
  이 표를 JSON 으로 그대로 직렬화한 것이며, 테스트(`tests_public/test_modern_copy_v051.py`)가
  둘이 완전히 같은지 검사한다(문구 드리프트 방지).
- 현대방 본문 원칙: 한자 0개 · 명리 용어 0개 · 한 문장 40자 이내 · 단정 금지("~하기 쉬워요").
- 10종 별명 매트릭스(온도 3단계 × 습도 3단계, 중립은 두 축 모두 균형 범위일 때만):
    * 열대 사막형   tropical_desert     한여름 · 건조
    * 찜통 스콜형   sauna_squall        한여름 · 습함
    * 한낮 햇살형   noon_sun            한여름 · 균형
    * 가을 벼랑형   autumn_cliff        환절기(서늘한 쪽) · 건조
    * 설원 빙하형   snowfield_glacier   한겨울 · 건조
    * 겨울 안개형   winter_fog          한겨울 · 습함
    * 새벽 성에형   dawn_frost          한겨울 · 균형
    * 봄바람 황사형 spring_dust         환절기(따뜻한 쪽) · 건조
    * 이슬 머금은 새싹형 dew_sprout     환절기 · 습함
    * 온실 미풍형   greenhouse_breeze   환절기 · 균형 (중립 — 두 축 모두 中和일 때만)
"""

CLASSIFICATION_VERSION = "0.5.1"

# ---- 축 문턱(엔진 johu.temp_label / hum_label 문턱과 동일) ------------------------------
#  온도:  <=-4 極寒, <=-2.2 寒, <=-0.8 偏寒, <0.8 中和, <2.2 偏暖, <4 暖, >=4 燥熱
#  습도:  <=-4 過燥, <=-2.0 燥, <=-0.6 偏燥, <0.6 中和, <2.0 偏濕, <4 濕, >=4 過濕
TEMP_EDGE = 0.8      # |t| < 0.8  -> 온도 中和(환절기 3단계의 가운데)
HUM_EDGE = 0.6       # |h| < 0.6  -> 습도 中和(균형)
TEMP_BOUNDARIES = (-4.2, -4.0, -2.2, -0.8, 0.8, 2.2, 4.0)   # -4.2 는 월지 기준선(참고)
HUM_BOUNDARIES = (-4.0, -2.0, -0.6, 0.6, 2.0, 4.0)
# 경계 근처라 "계산법마다 의견이 갈려요" 를 붙이는 폭
DISPUTE_TEMP_MARGIN = 0.25
DISPUTE_HUM_MARGIN = 0.2

TEMP_LEVEL_LABEL = {"hot": "한여름", "mid": "환절기", "cold": "한겨울"}
HUM_LEVEL_LABEL = {"dry": "건조", "balanced": "균형", "wet": "습함"}

# ---- 10종 별명 표 ---------------------------------------------------------------
#  theme.grad: 카드 그라데이션 [시작색, 끝색] / theme.accent: 배지·점 색 / theme.ink: 그라데이션 위 글자색
#  icon: 날씨 일러스트 종류
ALIASES = {
    "tropical_desert": {
        "id": "tropical_desert", "name": "열대 사막형", "short": "사막",
        "subtitle": "번뜩임은 독보적이지만 숨 고를 그늘이 필요한 결",
        "strengths": ["번뜩이는 직감", "망설임 없는 밀고 나감"],
        "caution": "체력·인내 방전",
        "core": ["한낮 모래처럼 순식간에 달아오르는 기운", "머리 회전이 빠르고 결정도 과감해요", "열이 식기 전에 쉬는 틈이 필요해요"],
        "mood": "기운이 뜨겁고 건조하게 솟는 흐름",
        "icon": "sun",
        "theme": {"grad": ["#c2410c", "#991b1b"], "accent": "#c2410c", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "번뜩이는 아이디어가 결과를 크게 키우기 쉬워요", "scene": "마감 직전에 몰아서 해내는 편이에요", "try": "가장 중요한 일을 몰아칠 때 먼저 끝내 보세요"},
            "money": {"conclusion": "벌 때 확 몰아치고 쓸 때도 과감하기 쉬워요", "scene": "세일이나 충동 지출이 커지는 순간이 있어요", "try": "큰 지출은 하루 지나서 결정해 보세요"},
            "love": {"conclusion": "처음엔 뜨겁게 다가가기 쉬운 편이에요", "scene": "상대 속도보다 내 속도가 앞서 나갈 때가 있어요", "try": "상대의 표정과 말을 한 박자 천천히 들어 보세요"},
            "body": {"conclusion": "열이 오르면 쉬지 않고 몰아붙이기 쉬워요", "scene": "바쁜 날 물을 자주 잊고 휴식도 밀려요", "try": "한 시간마다 물 한 잔과 5분 휴식을 챙겨 보세요"},
        },
        "pair": {"give": "뜨거운 추진력", "need": "서늘한 그늘", "react": "답부터 정하", "calm_do": "한 박자 쉬어 가며 말하고", "calm_hold": "불같은 결정"},
    },
    "sauna_squall": {
        "id": "sauna_squall", "name": "찜통 스콜형", "short": "스콜",
        "subtitle": "에너지가 폭발하다 한 번에 쏟아붓고 맑아지는 판",
        "strengths": ["몰아치는 실행력", "속 시원한 표현"],
        "caution": "감정 소나기",
        "core": ["한바탕 쏟아붓고 곧 맑아지는 날씨", "에너지가 클수록 주변도 크게 움직여요", "터뜨린 뒤 쉬는 시간이 다음 힘이 돼요"],
        "mood": "에너지가 몰아쳤다가 단번에 쏟아지는 흐름",
        "icon": "rain",
        "theme": {"grad": ["#0369a1", "#6d28d9"], "accent": "#0369a1", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "몰아치는 힘으로 큰 일을 한 번에 해내기 쉬워요", "scene": "집중이 터지면 밤새서라도 끝내는 편이에요", "try": "폭발 전에 할 일을 세 줄로 적어 두세요"},
            "money": {"conclusion": "벌고 쓰는 폭이 클 때가 있기 쉬워요", "scene": "기분이 좋으면 지갑도 활짝 열리는 편이에요", "try": "월급날 자동 저축 한도부터 정해 두세요"},
            "love": {"conclusion": "감정을 크게 표현해 관계가 달아오르기 쉬워요", "scene": "화가 났다가도 한바탕 비우면 금세 맑아져요", "try": "쏟아붓기 전에 숨을 세 번 쉬어 보세요"},
            "body": {"conclusion": "기운이 한번에 터진 뒤 쉽게 지치기 쉬워요", "scene": "장마처럼 습한 날 몸이 무겁게 느껴질 때가 있어요", "try": "폭발한 다음 날은 일정을 일부러 비워 두세요"},
        },
        "pair": {"give": "몰아치는 에너지", "need": "차분한 정리", "react": "말부터 앞서 나가", "calm_do": "깊게 숨을 쉬고", "calm_hold": "쏟아붓는 말"},
    },
    "noon_sun": {
        "id": "noon_sun", "name": "한낮 햇살형", "short": "햇살",
        "subtitle": "존재감 하나로 방 안 공기를 바꾸는 직진형",
        "strengths": ["분위기를 이끄는 힘", "분명한 방향"],
        "caution": "지나친 직진",
        "core": ["방 안 공기를 단번에 바꾸는 한낮 햇살", "존재감과 추진력이 주변을 밝혀요", "쉬어 가는 그늘 한 칸이 오래 가게 해요"],
        "mood": "기운이 환하고 곧게 뻗는 흐름",
        "icon": "sun",
        "theme": {"grad": ["#fbbf24", "#f97316"], "accent": "#b45309", "ink": "#3b1d05"},
        "life": {
            "work": {"conclusion": "앞장서는 모습이 팀에 방향을 주기 쉬워요", "scene": "회의에서 먼저 의견을 꺼내는 편이에요", "try": "다른 의견도 끝까지 듣고 정해 보세요"},
            "money": {"conclusion": "목표가 보이면 과감하게 쓰기 쉬워요", "scene": "분위기에 이끌려 큰 지출을 결정할 때가 있어요", "try": "충동이 오르면 하루 묻어 두고 다시 보세요"},
            "love": {"conclusion": "표현이 분명해 상대가 속을 알기 쉬워요", "scene": "먼저 연락하고 먼저 화해하는 편이에요", "try": "상대가 쉬고 싶을 때는 한 걸음 물러나 보세요"},
            "body": {"conclusion": "볕을 많이 받으면 지치기 쉬운 몸이에요", "scene": "기운이 좋은 날은 무리하기 쉬워요", "try": "낮에는 그늘에서 쉬고 밤잠을 채워 보세요"},
        },
        "pair": {"give": "밝히는 존재감", "need": "쉴 그늘", "react": "먼저 나서", "calm_do": "상대 눈을 보고", "calm_hold": "앞서 가는 결정"},
    },
    "autumn_cliff": {
        "id": "autumn_cliff", "name": "가을 벼랑형", "short": "벼랑",
        "subtitle": "냉철한 판단력이 무기라 사람 온도 조절이 숙제",
        "strengths": ["냉철한 판단", "핵심 파고들기"],
        "caution": "서늘한 말투",
        "core": ["서늘한 바람처럼 맑고 또렷한 판단", "군더더기 없는 말과 결정이 무기예요", "말에 온도를 조금만 더해 보세요"],
        "mood": "기운이 서늘하고 또렷하게 다져지는 흐름",
        "icon": "cliff",
        "theme": {"grad": ["#64748b", "#b45309"], "accent": "#92400e", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "핵심을 곧바로 꿰뚫어 결정이 빠르기 쉬워요", "scene": "틀린 부분을 바로 짚어 주는 편이에요", "try": "지적하기 전에 칭찬 한 줄을 먼저 붙여 보세요"},
            "money": {"conclusion": "숫자를 냉정하게 따져 새는 돈을 잘 막기 쉬워요", "scene": "계산이 빠르고 지출을 참는 편이에요", "try": "아끼는 만큼 한 달에 한 번은 써 보세요"},
            "love": {"conclusion": "솔직한 말이 고마움으로 느껴지기 쉬워요", "scene": "말투가 차가워 보여 오해받을 때가 있어요", "try": "결론 전에 마음을 먼저 한 줄 말해 보세요"},
            "body": {"conclusion": "머리로 긴장을 오래 붙들고 있기 쉬워요", "scene": "날이 건조하면 목과 피부가 맑지 않아요", "try": "저녁에 따뜻한 차와 목 스트레칭을 해 보세요"},
        },
        "pair": {"give": "냉철한 판단", "need": "말의 온기", "react": "기준부터 따지", "calm_do": "표정을 풀고", "calm_hold": "냉정한 한마디"},
    },
    "snowfield_glacier": {
        "id": "snowfield_glacier", "name": "설원 빙하형", "short": "빙하",
        "subtitle": "속은 단단한데 겉이 차가워 오해를 부르는 구조",
        "strengths": ["단단한 중심", "끝까지 버티기"],
        "caution": "차가운 첫인상",
        "core": ["설원처럼 고요하고 단단한 중심", "끝까지 버티는 힘이 어디서든 통해요", "겉의 냉기 대신 작은 말 한마디를 건네요"],
        "mood": "기운이 차갑게 가라앉아 단단해지는 흐름",
        "icon": "snow",
        "theme": {"grad": ["#2563eb", "#1e3a8a"], "accent": "#1d4ed8", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "한번 정한 목표를 끝까지 밀고 가기 쉬워요", "scene": "묵묵히 맡은 일을 혼자서 끝내는 편이에요", "try": "진행 상황을 중간에 한 번 알려 주세요"},
            "money": {"conclusion": "쓸 곳에만 쓰고 남기는 힘이 있기 쉬워요", "scene": "큰 돈을 오래 모아 두는 편이에요", "try": "가끔은 나를 위한 작은 지출도 해 보세요"},
            "love": {"conclusion": "속마음을 천천히 보여 주기 쉬워요", "scene": "마음을 다스리느라 표현이 늦을 때가 있어요", "try": "고맙고 서운한 감정을 말로 꺼내 보세요"},
            "body": {"conclusion": "찬 기운에 몸이 굳기 쉬운 체질이에요", "scene": "손발이 차갑고 어깨가 뻣뻣할 때가 있어요", "try": "자주 따뜻한 물로 손발을 녹여 보세요"},
        },
        "pair": {"give": "흔들리지 않는 단단함", "need": "따뜻한 손길", "react": "입을 닫아 버리", "calm_do": "작은 온기를 건네고", "calm_hold": "결론부터 말하기"},
    },
    "winter_fog": {
        "id": "winter_fog", "name": "겨울 안개형", "short": "안개",
        "subtitle": "감수성이 깊어 가야 할 방향만 잡히면 분위기를 잘 읽는 타입",
        "strengths": ["깊은 감수성", "판 읽는 눈"],
        "caution": "방향 잃은 고민",
        "core": ["안개처럼 깊고 조용히 주변을 물들이는 결", "분위기를 읽는 눈이 어려운 순간에 힘을 줘요", "가야 할 방향만 잡히면 그 안에서 가장 빨리 자라요"],
        "mood": "기운이 가라앉고 안개처럼 깊어지는 흐름",
        "icon": "fog",
        "theme": {"grad": ["#64748b", "#334155"], "accent": "#475569", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "사람 마음과 분위기를 읽어 일을 풀기 쉬워요", "scene": "눈치가 빨라 분위기가 바뀌면 바로 알아채요", "try": "방향이 흐릴 땐 세 줄 메모로 정리해 보세요"},
            "money": {"conclusion": "감으로 쓰기보다 필요할 때 정확히 쓰기 쉬워요", "scene": "싼 것에 끌렸다가 뒤에 아쉬울 때가 있어요", "try": "사기 전에 꼭 필요한지 한 번만 더 물어보세요"},
            "love": {"conclusion": "상대의 기분을 먼저 알아채기 쉬워요", "scene": "혼자 상상하며 마음이 무거워질 때가 있어요", "try": "궁금한 건 추측 대신 직접 물어보세요"},
            "body": {"conclusion": "공기가 흐리고 축축하면 몸이 무겁기 쉬워요", "scene": "비 오는 날 머리가 무겁고 꾸물거려요", "try": "환기를 자주 하고 따뜻한 국물을 챙겨 보세요"},
        },
        "pair": {"give": "깊은 감수성", "need": "방향을 잡아 줄 등불", "react": "한 번 더 살피", "calm_do": "힘든 마음을 천천히 말하고", "calm_hold": "혼자 결론 내리기"},
    },
    "dawn_frost": {
        "id": "dawn_frost", "name": "새벽 성에형", "short": "성에",
        "subtitle": "조용히 판을 깎아 결국 자기 영역을 만드는 결",
        "strengths": ["조용한 집념", "자기만의 자리 만들기"],
        "caution": "혼자만의 과몰입",
        "core": ["새벽 성에처럼 조용히 깊어지는 결", "혼자만의 리듬으로 오래 쌓아 올려요", "표현을 한 스푼 더하면 재능이 보여요"],
        "mood": "기운이 차분히 가라앉아 깊어지는 흐름",
        "icon": "frost",
        "theme": {"grad": ["#4f46e5", "#0e7490"], "accent": "#4338ca", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "꾸준히 쌓으며 자기 분야를 만들기 쉬워요", "scene": "남들보다 한 템포 느려도 끝까지 해내요", "try": "작은 성취를 매주 한 번 기록해 보세요"},
            "money": {"conclusion": "계획한 지출을 꼼꼼히 지키기 쉬워요", "scene": "작은 금액도 아껴 두려는 편이에요", "try": "아낀 돈의 목적을 종이에 적어 보세요"},
            "love": {"conclusion": "천천히 가까워지기 쉬운 편이에요", "scene": "혼자 정리하며 시간이 걸릴 때가 있어요", "try": "보고 싶다 고맙다 말을 조금 더 해 보세요"},
            "body": {"conclusion": "밤에 정신이 맑으면 잠이 밀리기 쉬워요", "scene": "새벽까지 생각이 이어질 때가 있어요", "try": "잠들기 전 화면을 끄고 방을 어둡게 해 보세요"},
        },
        "pair": {"give": "조용한 집념", "need": "혼자만의 시간과 응원", "react": "혼자 정리하", "calm_do": "먼저 손을 내밀고", "calm_hold": "혼자 삭히기"},
    },
    "spring_dust": {
        "id": "spring_dust", "name": "봄바람 황사형", "short": "황사",
        "subtitle": "시작 버튼은 빠르지만 마무리에 기름칠이 필요",
        "strengths": ["빠른 시작", "새로운 시도"],
        "caution": "흐지부지 마무리",
        "core": ["봄바람처럼 빠르게 시작을 알리는 기운", "시작이 빠른 만큼 새로운 시도가 많아요", "마무리에 기름칠 한 번이 성과를 키워요"],
        "mood": "기운이 빠르게 흩어지며 새로 트는 흐름",
        "icon": "dust",
        "theme": {"grad": ["#b45309", "#4d7c0f"], "accent": "#4d7c0f", "ink": "#ffffff"},
        "life": {
            "work": {"conclusion": "새 일을 시작하는 속도가 빠르기 쉬워요", "scene": "계획을 세우면 벌써 다음 일을 찾아요", "try": "시작한 일 하나를 끝낸 뒤에 다음을 보세요"},
            "money": {"conclusion": "새로운 것에 먼저 쓰기 쉬운 편이에요", "scene": "새 유행이 보이면 바로 사고 싶어져요", "try": "충동 지출은 이틀 뒤에 다시 검토해 보세요"},
            "love": {"conclusion": "처음 만나는 사람에게도 빨리 다가가기 쉬워요", "scene": "약속을 잡는 건 빠른데 잊을 때가 있어요", "try": "중요한 약속은 바로 일정에 적어 두세요"},
            "body": {"conclusion": "환절기 기운에 몸이 따라가기 쉬워요", "scene": "봄바람 불면 이유 없이 나른하고 간지러워요", "try": "마스크와 수분, 가벼운 산책을 챙겨 보세요"},
        },
        "pair": {"give": "빠른 시작 기세", "need": "끝까지 마무리할 손", "react": "일단 시작하", "calm_do": "끝까지 들어 보고", "calm_hold": "새 계획 꺼내기"},
    },
    "dew_sprout": {
        "id": "dew_sprout", "name": "이슬 머금은 새싹형", "short": "새싹",
        "subtitle": "흡수력이 빨라 환경만 맞으면 무섭게 자라는 결",
        "strengths": ["빠른 흡수력", "환경에 맞춰 가는 힘"],
        "caution": "환경에 휘둘림",
        "core": ["이슬을 머금은 새싹처럼 유연하게 자라는 결", "흡수력이 빨라 좋은 환경에서 크게 피어요", "환경을 고르는 눈이 성장의 속도를 정해요"],
        "mood": "기운이 스며들어 촉촉하게 자라는 흐름",
        "icon": "sprout",
        "theme": {"grad": ["#6ee7b7", "#2dd4bf"], "accent": "#0f766e", "ink": "#04332d"},
        "life": {
            "work": {"conclusion": "배우는 속도가 빨라 금세 자리를 잡기 쉬워요", "scene": "좋은 선배 옆에서 실력이 훅 크는 편이에요", "try": "배운 것을 바로 한 번 써 보세요"},
            "money": {"conclusion": "수입이 늘면 차분히 불리기 쉬워요", "scene": "좋은 기회가 보이면 따라가려는 편이에요", "try": "지출은 세 가지로 나눠 적어 보세요"},
            "love": {"conclusion": "주변 분위기에 맞추며 관계를 키우기 쉬워요", "scene": "상대가 기뻐하면 나도 금세 기분이 좋아져요", "try": "싫은 말은 꼭 필요할 때 정중히 해 보세요"},
            "body": {"conclusion": "물과 기운이 잘 맞으면 컨디션이 좋아지기 쉬워요", "scene": "습한 날 붓고 건조한 날 마르는 편이에요", "try": "물을 자주 마시고 균형 잡힌 식사를 해 보세요"},
        },
        "pair": {"give": "빠른 흡수력", "need": "잘 맞는 환경", "react": "상대 눈치를 보", "calm_do": "고마운 마음부터 말하고", "calm_hold": "맞춰 주기만 하기"},
    },
    "greenhouse_breeze": {
        "id": "greenhouse_breeze", "name": "온실 미풍형", "short": "미풍",
        "subtitle": "무난해 보여도 다시 일어나는 힘이 숨어 있는 회복형",
        "strengths": ["회복 탄력", "고른 균형"],
        "caution": "결정 미루기",
        "core": ["온실의 미풍처럼 고르게 흐르는 기운", "다시 일어나는 힘이 숨어 있어 오래 함께 가요", "무난함이 힘이지만 결정은 조금 더 빨리"],
        "mood": "기운이 고르게 머물며 편안하게 이어지는 흐름",
        "icon": "breeze",
        "theme": {"grad": ["#5eead4", "#38bdf8"], "accent": "#0e7490", "ink": "#083344"},
        "life": {
            "work": {"conclusion": "어떤 팀에 가도 잘 맞춰 일하기 쉬워요", "scene": "힘든 날도 하루 쉬면 금세 회복하는 편이에요", "try": "하고 싶은 일을 구체적으로 적어 보세요"},
            "money": {"conclusion": "한쪽으로 크게 쏠리지 않아 안정적이기 쉬워요", "scene": "충동보다 필요에 따라 쓰는 편이에요", "try": "한 달에 한 번 저축 비율을 점검해 보세요"},
            "love": {"conclusion": "상대 입장을 잘 챙겨 관계가 오래 가기 쉬워요", "scene": "불편한 일도 참다가 나중에 말할 때가 있어요", "try": "초반에 작은 요청을 솔직히 해 보세요"},
            "body": {"conclusion": "체력 회복이 빨라 무리해도 금세 돌아오기 쉬워요", "scene": "컨디션 흔들림이 크지 않게 지내는 편이에요", "try": "정해진 시간에 자고 일어나는 리듬을 지켜 보세요"},
        },
        "pair": {"give": "편안한 균형", "need": "등을 밀어 줄 결정", "react": "결정을 미루", "calm_do": "먼저 한 가지를 정하고", "calm_hold": "모든 걸 한 번에 정하기"},
    },
}

ALIAS_ORDER = (
    "tropical_desert", "sauna_squall", "noon_sun", "autumn_cliff", "snowfield_glacier",
    "winter_fog", "dawn_frost", "spring_dust", "dew_sprout", "greenhouse_breeze",
)

# ---- 궁합 카드 4종 문구 -----------------------------------------------------------
PAIR_CARD_TITLES = {
    "attraction": "우리가 끌리는 이유",
    "clash": "자주 부딪히는 순간",
    "makeup": "화해하는 법",
    "years": "올해와 내년의 우리",
}

# 어떤 순간에 부딪히기 쉬운지 — 두 사람의 온도 단계 조합 ("[상황]에서 A는 …"로 이어짐)
PAIR_SITUATION = {
    ("hot", "cold"): "일의 속도를 맞추는 자리",
    ("cold", "hot"): "일의 속도를 맞추는 자리",
    ("hot", "hot"): "먼저 나서는 자리",
    ("cold", "cold"): "마음을 여는 자리",
    ("mid", "mid"): "결정을 함께 미루는 자리",
    ("mid", "hot"): "역할을 나누는 자리",
    ("hot", "mid"): "역할을 나누는 자리",
    ("mid", "cold"): "역할을 나누는 자리",
    ("cold", "mid"): "역할을 나누는 자리",
}

# 연도 방향(둘 다 오름/내림/엇갈림)에 따른 "함께할 것"
PAIR_YEAR_FOCUS = {
    "both_up": "새로운 시작",
    "both_down": "쉬어 가며 정리하기",
    "mixed": "역할을 나눠 서로 받치기",
    "calm": "일상을 차분히 다지기",
}

PAIR_NOTE_2027 = "2027년 기운은 새해 첫 절기인 입춘(2027-02-04)부터 새로 바뀌어요."
PAIR_CAUTION = "궁합 점수나 결혼·이별을 단정하지 않아요. 두 사람의 날씨 결만 나란히 비교했어요."

# ---- 안전 문구 5종 (현대방 하단 "꼭 알아 두세요") ------------------------------------
SAFETY_NOTES = [
    {"id": "privacy", "title": "개인정보 안내",
     "body": "생년월일·태어난 시간·출생지는 계산을 위해서만 쓰이고 저장하지 않아요. 계산 결과는 이 브라우저 화면에만 보여요."},
    {"id": "reference", "title": "참고용 해석",
     "body": "전통 동양 해석을 쉬운 말로 옮긴 참고 자료예요. 미래를 예언하거나 과학적으로 증명된 내용이 아니에요."},
    {"id": "health", "title": "건강 안내",
     "body": "몸 이야기는 진단이나 예측이 아니라 생활 참고예요. 불편한 곳이 있으면 의료 전문가와 상담하세요."},
    {"id": "money_pair", "title": "재물·궁합 안내",
     "body": "돈과 궁합 이야기는 성과를 보장하지 않아요. 두 사람의 관계를 점수로 매기거나 결혼·이별을 단정하지 않아요."},
    {"id": "copyright", "title": "자료·서체 안내",
     "body": "© 사주날씨. 전통 해석 자료와 공개 달력 데이터를 바탕으로 한 계산 참고 자료이며, 본문 서체는 시스템 글꼴과 Pretendard(오픈 라이선스·SIL OFL)를 써요."},
]
SAFETY_PRIVACY_STATIC = "입력한 정보는 계산에만 쓰이고 저장하지 않아요."
SAFETY_PRIVACY_FIREBASE_OFF = "지금은 익명 응답 저장이 꺼져 있어 아무것도 전송하지 않아요."
SAFETY_PRIVACY_FIREBASE_ON = "익명 응답은 여섯 항목만 전송되고, 생년월일시는 보내지 않아요."

# ---- 현대방 금지어(테스트용) -------------------------------------------------------
#  한자·명리 용어·단정 표현이 현대방 문구에 0건이어야 한다.
FORBIDDEN_HANJA_RANGES = ((0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF))
FORBIDDEN_TERMS = (
    "일간", "천간", "지지", "지장간", "십신", "십성", "비견", "겁재", "식신", "상관",
    "정재", "편재", "정관", "편관", "정인", "편인", "인성", "비겁", "식상", "재성", "관성",
    "조후", "억부", "격국", "대운", "세운", "오행", "음양", "용신", "신강", "신약",
    "한난조습", "합충", "육합", "삼합", "삼회", "반합", "원국", "시주", "월지", "일지",
    "사령", "통근", "진태양시", "표준시", "태극",
)
FORBIDDEN_FINAL_WORDS = ("반드시", "무조건", "절대", "지옥", "망한다", "죽는다", "재앙", "불행", "큰일", "100%")
LIFE_CARD_ORDER = ("work", "money", "love", "body")
LIFE_CARD_LABEL = {"work": "일", "money": "돈", "love": "관계", "body": "몸"}
LIFE_CARD_TITLE = {"work": "일은 이렇게", "money": "돈은 이렇게", "love": "관계는 이렇게", "body": "몸은 이렇게"}


def export_table() -> dict:
    """웹 페이지에 그대로 심는 JSON 표(문구 단일 원본)."""
    return {
        "classification_version": CLASSIFICATION_VERSION,
        "temp_edge": TEMP_EDGE,
        "hum_edge": HUM_EDGE,
        "dispute_temp_margin": DISPUTE_TEMP_MARGIN,
        "dispute_hum_margin": DISPUTE_HUM_MARGIN,
        "temp_level_label": TEMP_LEVEL_LABEL,
        "hum_level_label": HUM_LEVEL_LABEL,
        "alias_order": list(ALIAS_ORDER),
        "aliases": ALIASES,
        "pair_card_titles": PAIR_CARD_TITLES,
        "pair_situation": {a + "|" + b: v for (a, b), v in PAIR_SITUATION.items()},
        "pair_year_focus": PAIR_YEAR_FOCUS,
        "pair_note_2027": PAIR_NOTE_2027,
        "pair_caution": PAIR_CAUTION,
        "safety_notes": SAFETY_NOTES,
        "life_card_order": list(LIFE_CARD_ORDER),
        "life_card_label": LIFE_CARD_LABEL,
        "life_card_title": LIFE_CARD_TITLE,
    }
