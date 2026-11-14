from src.seo.site_traffic.repositories.base import TrafficDailyRepository


class SiteTrafficPagesDailyRepository(TrafficDailyRepository):
    REPORT = "pages"


site_traffic_pages_dailies = SiteTrafficPagesDailyRepository()
