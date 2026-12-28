import unittest
from unittest.mock import Mock
import studio


class AuditTests(unittest.TestCase):
    def test_pagination(self):
        method = Mock()
        method.return_value.execute.side_effect = [
            {"items": [1], "nextPageToken": "next"}, {"items": [2]}]
        self.assertEqual(list(studio.pages(method, part="id")), [1, 2])
        self.assertEqual(method.call_args.kwargs["pageToken"], "next")

    def test_wrong_channel_rejected(self):
        api = Mock()
        api.channels.return_value.list.return_value.execute.return_value = {
            "items": [{"id": "other"}]}
        with self.assertRaises(SystemExit):
            studio.get_channel(api, True)

    def test_batch_and_deduplicate(self):
        api = Mock()
        method = api.videos.return_value.list
        method.return_value.execute.return_value = {"items": []}
        list(studio.video_details(api, [str(i) for i in range(51)] + ["0"]))
        self.assertEqual(method.call_count, 2)
        self.assertEqual(len(method.call_args_list[0].kwargs["id"].split(",")), 50)

    def test_report(self):
        api = Mock()
        query = api.reports.return_value.query
        query.return_value.execute.return_value = {
            "columnHeaders": [{"name": "views"}], "rows": [[17]]}
        result = studio.report(api, "2026-01-01", "2026-01-02", metrics="views")
        self.assertEqual(result["rows"], [{"views": 17}])
        self.assertEqual(query.call_args.kwargs["ids"], "channel==" + studio.CHANNEL)

    def test_error_no_secret(self):
        api = Mock()
        api.reports.return_value.query.return_value.execute.side_effect = RuntimeError("secret")
        result = studio.report(api, "2026-01-01", "2026-01-02", metrics="views")
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("secret", str(result))


if __name__ == "__main__":
    unittest.main()
