from fastapi import APIRouter

from app.schemas.library import LibraryItem, LibraryResponse, LibraryStatsResponse

router = APIRouter(prefix="/api/library", tags=["Library"])

# 전체 도감 총 개수 (기획 고정값)
_TOTAL_CARDS = 60

# TODO: DB 연동 후 실제 데이터로 교체
# 샘플 수집 카드 (잠금 해제된 카드)
_COLLECTED_CARDS: list[LibraryItem] = [
    LibraryItem(
        id=1,
        category="과제",
        rank="S",
        rank_color="gold",
        stars=5,
        text="노트북이 먹통이라 파일을 못 여는 상황이라…",
    ),
    LibraryItem(
        id=2,
        category="지각",
        rank="A",
        rank_color="purple",
        stars=4,
        text="갑자기 가족 응급상황이 생겨서 바로 가봐야 했어",
    ),
    LibraryItem(
        id=3,
        category="약속",
        rank="B",
        rank_color="cyan",
        stars=3,
        text="몸이 갑자기 안 좋아서 병원 다녀왔어",
    ),
]


# ── GET /api/library ───────────────────────────────────────────────────────────
@router.get(
    "",
    response_model=LibraryResponse,
    summary="도감 목록 조회",
)
def get_library(category: str = "전체"):
    """
    category 쿼리로 필터링. "전체"이면 전부 반환.
    수집되지 않은 나머지 슬롯은 잠긴 카드(locked)로 채워 반환한다.
    TODO: DB 연동 후 실제 유저 수집 데이터로 교체
    """
    if category == "전체":
        collected = _COLLECTED_CARDS
    else:
        collected = [c for c in _COLLECTED_CARDS if c.category == category]

    # 잠긴 슬롯: 전체 60개에서 수집 카드 수만큼 차감
    locked_count = _TOTAL_CARDS - len(_COLLECTED_CARDS)
    locked_cards = [
        LibraryItem(
            id=len(_COLLECTED_CARDS) + i + 1,
            category=None,
            rank="?",
            rank_color="locked",
            stars=0,
            text=None,
        )
        for i in range(locked_count)
    ]

    # 필터가 "전체"일 때만 잠긴 카드 포함, 특정 카테고리 필터 시 수집 카드만 반환
    items = collected + (locked_cards if category == "전체" else [])
    return LibraryResponse(items=items)


# ── GET /api/library/stats ─────────────────────────────────────────────────────
@router.get(
    "/stats",
    response_model=LibraryStatsResponse,
    summary="도감 수집 통계",
)
def get_library_stats():
    """
    TODO: DB 연동 후 실제 유저 수집 수로 교체
    """
    return LibraryStatsResponse(
        collected=len(_COLLECTED_CARDS),
        total=_TOTAL_CARDS,
    )
