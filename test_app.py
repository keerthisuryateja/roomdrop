import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import app


class Transfer(unittest.TestCase):
    def test_room(self):
        with tempfile.TemporaryDirectory() as folder:
            app.config["STORE"] = Path(folder)
            c = app.test_client()
            room = c.post("/api/rooms").json
            url = "/api/rooms/" + room["code"]
            self.assertEqual(c.post(url).status_code, 403)
            result = c.post(url, headers={"X-Owner": room["owner"]},
                            data={"file": (io.BytesIO(b"hello"), "../../demo.txt")})
            self.assertEqual(result.status_code, 201)
            self.assertEqual(c.get(url).json["files"][0]["name"], "demo.txt")
            path = url + "/" + result.json["id"]
            with c.get(path) as reply:
                self.assertEqual(reply.data, b"hello")
            with patch("app.time.time", return_value=9999999999):
                self.assertEqual(c.get(path).status_code, 404)
                self.assertEqual(app.test_cli_runner().invoke(args=["cleanup"]).exit_code, 0)
                self.assertFalse((Path(folder) / result.json["id"]).exists())
