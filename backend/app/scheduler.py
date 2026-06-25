import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database import SessionLocal
from app.models import DataFeed, Suggestion, SuggestionStatus
from app.services import DataFeedService, SuggestionService

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def check_due_feeds():
    db = SessionLocal()
    try:
        feeds = db.query(DataFeed).filter(DataFeed.is_active == 1).all()
        if not feeds:
            return

        service = DataFeedService(db)
        now = datetime.utcnow()

        for feed in feeds:
            if feed.last_fetch_at is None:
                due = True
            else:
                elapsed = (now - feed.last_fetch_at).total_seconds()
                due = elapsed >= feed.fetch_interval

            if due:
                logger.info("Fetching feed %d: %s", feed.feed_id, feed.name)
                await service.fetch_feed(feed)
    except Exception:
        logger.exception("Error in data feed scheduler cycle")
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(
        id="data_feed_check",
        func=check_due_feeds,
        trigger=IntervalTrigger(seconds=10),
        replace_existing=True,
    )
    scheduler.add_job(
        id="suggestion_expiry",
        func=expire_pending_suggestions,
        trigger=IntervalTrigger(minutes=5),
        replace_existing=True,
    )
    if not scheduler.running:
        scheduler.start()
        logger.info("Data feed scheduler started")


def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Data feed scheduler shut down")


async def expire_pending_suggestions():
    """US 5.5: Scan for pending suggestions older than 24h and atomically mark them expired.

    Uses a single bulk UPDATE with explicit Python UTC cutoff timestamp to avoid
    database timezone configuration issues.
    """
    db = SessionLocal()
    try:
        service = SuggestionService(db)
        count = service.expire_pending_suggestions()
        if count > 0:
            logger.info("Expired %d pending suggestion(s)", count)
    except Exception:
        logger.exception("Error in suggestion expiry scan")
    finally:
        db.close()
