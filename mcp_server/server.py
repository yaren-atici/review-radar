import os

import psycopg
from mcp.server.mcpserver import MCPServer

DB_URL = os.environ.get("RADAR_DB_URL", "postgresql://radar_reader:reader@localhost:5432/radar")

mcp = MCPServer("review-radar")


def query(sql, params=()):
    with psycopg.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [c.name for c in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


@mcp.tool()
def issue_summary(days: int = 7) -> list[dict]:
    """Number of reviews per category in the last N days, with average rating and how many were negative or urgent."""
    return query(
        """
        select category, count(*) as reviews, round(avg(rating), 2)::float as avg_rating,
               sum(case when sentiment = 'negative' then 1 else 0 end) as negative,
               sum(case when urgent then 1 else 0 end) as urgent
        from reviews
        where received_at > now() - make_interval(days => %s)
        group by category
        order by reviews desc
        """,
        (days,),
    )


@mcp.tool()
def urgent_reviews(limit: int = 10) -> list[dict]:
    """Latest urgent reviews with the reason and the drafted reply, newest first."""
    return query(
        """
        select r.review_id, r.product_id, r.rating, r.summary, r.urgent_reason, r.reply_draft,
               a.handled, r.received_at::text as received_at
        from reviews r join alerts a on a.review_id = r.review_id
        order by a.created_at desc
        limit %s
        """,
        (min(limit, 50),),
    )


@mcp.tool()
def reviews_in_category(category: str, limit: int = 10) -> list[dict]:
    """Recent reviews in one category, for example size_fit or tarnish_color."""
    return query(
        """
        select review_id, product_id, rating, sentiment, summary
        from reviews where category = %s
        order by received_at desc limit %s
        """,
        (category, min(limit, 50)),
    )


@mcp.tool()
def worst_products(min_reviews: int = 2, limit: int = 5) -> list[dict]:
    """Products with the most negative reviews, to see which items cause problems."""
    return query(
        """
        select product_id, count(*) as reviews,
               sum(case when sentiment = 'negative' then 1 else 0 end) as negative,
               mode() within group (order by category) as main_issue
        from reviews
        group by product_id
        having count(*) >= %s
        order by negative desc, reviews desc
        limit %s
        """,
        (min_reviews, min(limit, 20)),
    )


@mcp.tool()
def search_reviews(text: str, limit: int = 10) -> list[dict]:
    """Find reviews that mention a word, for example 'clasp' or 'gift'."""
    return query(
        """
        select review_id, product_id, rating, category, summary
        from reviews where body ilike %s or title ilike %s
        order by received_at desc limit %s
        """,
        (f"%{text}%", f"%{text}%", min(limit, 50)),
    )


if __name__ == "__main__":
    mcp.run()
