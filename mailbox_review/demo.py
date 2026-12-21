from .providers import Message, Scan

def demo_scan():
    return Scan([
        Message("news@newsletter.example", "December newsletter", "2026-12-15", "<news.newsletter.example>", True, True, ""),
        Message("news@newsletter.example", "November newsletter", "2026-11-15", "<news.newsletter.example>", True, True, ""),
        Message("hello@shop.example", "Welcome to Example Shop", "2026-10-01", "", False, False, ""),
        Message("security@bank.example", "Security verification", "2026-12-12", "<notices.bank.example>", True, True, ""),
        Message("accounts@service.example", "Verify your email address", "2026-11-23", "", False, False, ""),
        Message("offers@retailer.example", "Winter offers", "2026-12-04", "<offers.retailer.example>", True, False, ""),
    ], [], "Demonstration: six fictional messages.", False)
