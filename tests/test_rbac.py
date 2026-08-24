import tempfile
import unittest
from pathlib import Path

from app.services.rbac_service import RBACService


class RBACServiceTests(unittest.TestCase):
    def test_seeded_users_and_permissions(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "rbac.db"
            with RBACService(db_path=db_path) as service:
                self.assertTrue(service.authenticate_user("admin", "admin123"))
                self.assertTrue(service.can_access("admin", "admin"))
                self.assertFalse(service.can_access("employee", "admin"))

                token = service.issue_session("admin")
                session = service.validate_session(token)

                self.assertIsNotNone(session)
                self.assertEqual(session["username"], "admin")
                self.assertEqual(session["role"], "admin")


if __name__ == "__main__":
    unittest.main()
