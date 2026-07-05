from datetime import date
from fastapi import APIRouter, HTTPException, status

from app.schemas.excuse import (
    DailyResponse,
    ExcuseCard,
    PreviewResponse,
    SummonRequest,
    SummonResponse,
)

router = APIRouter(prefix="/api/excuses", tags=["Excuses"])

# rank → (stars, grade label, color) 매핑
_RANK_META = {
    "S": (5, "S · LEGENDARY", "gold"),
    "A": (4, "A · EPIC",      "purple"),
    "B": (3, "B · RARE",      "cyan"),
    "C": (2, "C · COMMON",    "lime"),
    "F": (1, "F · FAIL",      "red"),
}

def _rank_from_params(tone: int, risk: int) -> str:
    """tone + risk 합산으로 임시 등급 산출. AI 연동 후 교체 예정."""
    score = tone + risk
    if score >= 17:
        return "S"
    elif score >= 14:
        return "A"
    elif score >= 10:
        return "B"
    elif score >= 6:
        return "C"
    else:
        return "F"


# ── POST /api/excuses/summon ───────────────────────────────────────────────────
@router.post(
    "/summon",
    response_model=SummonResponse,
    summary="변명 카드 3장 소환",
)
def summon_excuses(body: SummonRequest):
    """
    AI 파트 연동 전 플레이스홀더 응답을 반환한다.
    AI 파트 담당자는 이 함수 내부의 _generate_cards() 호출 부분을 실제 AI 로직으로 교체하면 된다.
    """
    today = date.today().strftime("%Y%m%d")
    quest_prefix = body.quest_id[:2].upper()

    # TODO: AI 파트 - body를 OpenAI API로 전달해 실제 카드 생성으로 교체
    cards = _generate_placeholder_cards(
        quest_prefix=quest_prefix,
        today=today,
        tone=body.tone,
        risk=body.risk,
        situation=body.situation,
    )
    return SummonResponse(cards=cards)


def _generate_placeholder_cards(
    quest_prefix: str, today: str, tone: int, risk: int, situation: str
) -> list[ExcuseCard]:
    """AI 연동 전 임시 카드 생성 함수."""
    base_rank = _rank_from_params(tone, risk)
    rank_order = ["F", "C", "B", "A", "S"]
    base_idx = rank_order.index(base_rank)

    results = []
    for i, offset in enumerate([0, -1, -2]):
        idx = max(0, base_idx + offset)
        rank = rank_order[idx]
        stars, _, _ = _RANK_META[rank]
        results.append(
            ExcuseCard(
                id=f"{quest_prefix}-{today}-{i + 1:02d}",
                rank=rank,
                stars=stars,
                text=f"[AI 생성 예정] 상황: {situation} (tone={tone}, risk={risk})",
                reaction="[AI 생성 예정] 상대방 예상 반응",
                tip="[AI 생성 예정] 사용 팁",
            )
        )
    return results


# ── GET /api/excuses/preview ───────────────────────────────────────────────────
@router.get(
    "/preview",
    response_model=PreviewResponse,
    summary="스킬 프리뷰 - tone/risk 기반 등급 미리보기",
)
def preview_excuse(tone: int, risk: int):
    """
    tone, risk 쿼리 파라미터로 등급과 대표 문장을 반환한다.
    TODO: AI 파트 - text 필드를 실제 AI 생성 문장으로 교체
    """
    if not (1 <= tone <= 10) or not (1 <= risk <= 10):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="tone과 risk는 1~10 사이 값이어야 합니다.",
        )

    rank = _rank_from_params(tone, risk)
    _, grade_label, color = _RANK_META[rank]

    # TODO: AI 파트 - 아래 text를 AI 생성 문장으로 교체
    placeholder_texts = {
        "S": "방금 동네에 정전 나서 엘리베이터에 갇혔어 소방대 오는 중",
        "A": "갑자기 가족 응급상황이 생겨서 바로 가봐야 할 것 같아",
        "B": "몸이 갑자기 안 좋아서 병원 가는 길이야",
        "C": "버스가 갑자기 운행 중단됐어 다음 차 기다리는 중",
        "F": "늦잠 잤어 미안",
    }

    return PreviewResponse(
        text=placeholder_texts[rank],
        grade=grade_label,
        grade_color=color,
    )


# ── GET /api/excuses/daily ─────────────────────────────────────────────────────
@router.get(
    "/daily",
    response_model=DailyResponse,
    summary="오늘의 핑계 문장",
)
def daily_excuse():
    """
    오늘 날짜 기반으로 고정된 핑계 문장을 반환한다.
    TODO: AI 파트 - 날짜별 AI 생성 문장으로 교체
    """
    today = date.today()

    # TODO: AI 파트 - 아래 목록을 AI 생성 문장 또는 DB 저장 방식으로 교체
    daily_texts = [
        "지금 일어났는데 이미 늦었다…",
        "오늘따라 지하철이 왜 이렇게 막히지",
        "갑자기 고양이가 아파서 동물병원 가는 길",
        "집 열쇠를 두고 나와서 다시 돌아갔어",
        "와이파이가 끊겨서 연락을 못 봤어",
        "갑자기 비가 너무 많이 와서 움직일 수가 없어",
        "배달 음식이 너무 늦게 와서 기다리는 중",
    ]
    text = daily_texts[today.day % len(daily_texts)]

    return DailyResponse(
        text=text,
        date=today.strftime("%m/%d"),
    )
