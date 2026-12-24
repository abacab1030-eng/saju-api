# 사주 계산 엔진 v0.3 계산 API — Python 표준 라이브러리만 사용(추가 pip 설치 없음)
# 실행: docker build -t saju-api-v03 . && docker run --rm -p 8080:8080 saju-api-v03
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    SAJU_HOST=0.0.0.0

WORKDIR /app

# 계산에 필요한 두 폴더만 복사한다(.dockerignore가 나머지 문서·테스트·웹 제외)
COPY api/ ./api/
COPY saju_engine/ ./saju_engine/

# 비루트 사용자로 실행
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin saju
USER saju

EXPOSE 8080
# PORT 환경변수는 api/server.py가 읽는다(기본 8080, 호스팅이 주는 값 반영 · 0.0.0.0 바인딩)
CMD ["python3", "-S", "api/server.py"]
