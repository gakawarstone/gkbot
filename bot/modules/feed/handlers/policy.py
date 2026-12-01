from dataclasses import dataclass

from services.gkfeed import FeedItem, FeedItemSummary

from .processors import FeedProcessorRegistry


@dataclass(frozen=True)
class FeedSourcePolicy:
    registry: FeedProcessorRegistry
    rejected_source_ids: frozenset[str] = frozenset()

    def allows(self, item: FeedItem | FeedItemSummary) -> bool:
        candidate = (
            FeedItem(item.id, item.feed_id, item.link, item.title, "")
            if isinstance(item, FeedItemSummary)
            else item
        )
        entry = self.registry.resolve(candidate)
        return entry is None or entry.source_id not in self.rejected_source_ids
