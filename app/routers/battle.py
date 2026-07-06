"""
배틀 라우터 - 변명 디펜스 게임

AI API 엔드포인트(POST /api/battle/start, POST /api/battle/{battle_id}/turn)를
내부적으로 호출하고 프론트에 맞는 응답 형식으로 변환한다.
"""

import httpx
from fastapi import APIRouter, HTTPException, status

from app.config import settings
from app.schemas.battle import (
    BattleStartRequest,
    BattleStartResponse,
    BattleTurnRequest,
    BattleTurnResponse,
    DefenseType,
)
from app.services import battle_service

router = APIRouter(prefix="/api/battle", tags=["Battle"])

# TODO: AI 서버 주소를 환경변수로 분리
AI_BASE_URL = settings.ai_base_url


# ── POST /api/battle/start ─────────────────────────────────────────────────────
@router.post(
    "/start",
    response_model=BattleStartResponse,
    summary="배틀 시작 - 변명 디펜스 게임 초기화",
)
async def start_battle(body: BattleStartRequest):
    """
    1. AI 서버의 POST /api/battle/start 호출
    2. 배틀 세션 생성 (인메모리)
    3. 프론트 명세에 맞는 응답 반환
    """
    # AI 서버 호출
    ai_response = await _call_ai_battle_start(body.quest_id, body.excuse_text)

    battle_id: str = ai_response.get("battle_id")
    suspicion: int = ai_response.get("suspicion", 60)
    enemy_line: str = ai_response.get("enemy_line", "")

    # 로컬 세션 등록 (battle_id는 AI 서버에서 발급된 값 그대로 사용)
    session = battle_service.create_session(body.quest_id, body.excuse_text)
    # AI가 발급한 battle_id로 덮어쓰기
    battle_service._sessions.pop(session.battle_id)
    session.battle_id = battle_id
    session.suspicion = suspicion
    battle_service._sessions[battle_id] = session

    return BattleStartResponse(
        battle_id=battle_id,
        suspicion=suspicion,
        enemy_line=enemy_line,
    )


# ── POST /api/battle/{battle_id}/turn ──────────────────────────────────────────
@router.post(
    "/{battle_id}/turn",
    response_model=BattleTurnResponse,
    summary="턴 제출 (최대 3턴)",
)
async def submit_turn(battle_id: str, body: BattleTurnRequest):
    """
    1. 세션 유효성 확인
    2. AI 서버의 POST /api/battle/{battle_id}/turn 호출
    3. 턴 상태 갱신 후 응답 반환
    """
    session = battle_service.get_session(battle_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="존재하지 않거나 만료된 배틀 세션입니다.",
        )
    if session.is_finished:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="이미 종료된 배틀입니다.",
        )

    # AI 서버 호출
    ai_response = await _call_ai_battle_turn(battle_id, body.user_input)

    suspicion: int       = ai_response.get("suspicion", session.suspicion)
    enemy_reaction: str  = ai_response.get("enemy_reaction", "")
    enemy_line           = ai_response.get("enemy_line")
    is_final: bool       = ai_response.get("is_final", False)
    success              = ai_response.get("success")
    raw_defense          = ai_response.get("defense_type")

    # 세션 상태 갱신
    session.turn += 1
    session.suspicion = suspicion

    defense_type: DefenseType | None = None
    if raw_defense and isinstance(raw_defense, dict):
        defense_type = DefenseType(
            defense_type=raw_defense.get("defense_type", ""),
            reason=raw_defense.get("reason", ""),
        )

    if is_final:
        battle_service.finish_session(battle_id)

    return BattleTurnResponse(
        suspicion=suspicion,
        enemy_reaction=enemy_reaction,
        enemy_line=enemy_line if not is_final else None,
        is_final=is_final,
        success=success,
        defense_type=defense_type,
    )


# ── AI 서버 호출 헬퍼 ──────────────────────────────────────────────────────────
async def _call_ai_battle_start(quest_id: str, excuse_text: str) -> dict:
    """AI 서버 POST /api/battle/start 호출"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            res = await client.post(
                f"{AI_BASE_URL}/api/battle/start",
                json={"quest_id": quest_id, "excuse_text": excuse_text},
            )
            res.raise_for_status()
            return res.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI 서버 오류 (start): {e.response.text}",
            )
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI 서버에 연결할 수 없습니다.",
            )


async def _call_ai_battle_turn(battle_id: str, user_input: str) -> dict:
    """AI 서버 POST /api/battle/{battle_id}/turn 호출"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            res = await client.post(
                f"{AI_BASE_URL}/api/battle/{battle_id}/turn",
                json={"user_input": user_input},
            )
            res.raise_for_status()
            return res.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI 서버 오류 (turn): {e.response.text}",
            )
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI 서버에 연결할 수 없습니다.",
            )
