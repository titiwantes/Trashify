from tests.helpers import TrashifyTestCase


class ListingTest(TrashifyTestCase):
    def test_list_without_trash(self):
        self.assertIn("Trash is empty", self.run_cli("--list").stdout)
