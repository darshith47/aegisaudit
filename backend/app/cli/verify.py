import argparse
import hashlib
import hmac
import sys
from typing import Optional, Sequence, Tuple

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.finding import Finding


def verify_finding_evidence(finding_id: int, db: Session) -> Tuple[int, str]:
    """Verify SHA-256 integrity of a finding's stored evidence raw_output."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding or not finding.evidence:
        return 1, f"NOT_FOUND {finding_id}"

    expected = finding.evidence.sha256_hash
    actual = hashlib.sha256(finding.evidence.raw_output.encode("utf-8")).hexdigest()

    if hmac.compare_digest(expected, actual):
        return 0, f"OK {finding_id} {actual}"

    return 2, f"MISMATCH {finding_id} expected={expected} actual={actual}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.verify",
        description="Verify SHA-256 evidence integrity for a stored finding.",
    )
    parser.add_argument("finding_id", type=int, help="Numeric Finding ID to verify")
    args = parser.parse_args(argv)

    db = SessionLocal()
    try:
        code, message = verify_finding_evidence(args.finding_id, db)
    finally:
        db.close()

    print(message)
    return code


if __name__ == "__main__":
    sys.exit(main())
