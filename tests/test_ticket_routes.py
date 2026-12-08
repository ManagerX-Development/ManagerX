import unittest

from src.api.dashboard.ticket_routes import _owned_banner_path


class TicketRouteTests(unittest.TestCase):
    def test_banner_url_must_belong_to_the_requested_guild(self):
        banner_url = (
            "/uploads/tickets/"
            "ticket-banner-10-0123456789abcdef0123456789abcdef.png"
        )

        self.assertIsNotNone(_owned_banner_path(10, banner_url))
        self.assertIsNone(_owned_banner_path(11, banner_url))
        self.assertIsNone(
            _owned_banner_path(10, "/uploads/tickets/../../private.png")
        )


if __name__ == "__main__":
    unittest.main()
