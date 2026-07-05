from datetime import datetime, timedelta, timezone

from jose import jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.models.member import Member


def get_or_create_member(
    db: Session,
    *,
    email: str,
    nickname: str,
    provider: str,
    provider_id: str,
) -> tuple[Member, bool]:
    """
    Google 사용자 정보를 받아 회원을 조회하거나 신규 생성한다.

    Returns:
        (member, is_new): is_new=True 이면 신규 가입, False 이면 기존 회원
    """
    member = db.query(Member).filter(
        Member.provider == provider,
        Member.provider_id == provider_id,
    ).first()

    if member:
        return member, False

    # 이메일이 이미 다른 provider로 가입된 경우 예외 처리
    existing_by_email = db.query(Member).filter(Member.email == email).first()
    if existing_by_email:
        raise ValueError(f"이미 다른 방식으로 가입된 이메일입니다: {email}")

    # 신규 회원 생성
    new_member = Member(
        email=email,
        nickname=nickname,
        provider=provider,
        provider_id=provider_id,
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    return new_member, True


def create_access_token(member: Member) -> str:
    """JWT 액세스 토큰 생성"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(member.id),
        "email": member.email,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
