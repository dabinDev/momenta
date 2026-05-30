import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.tasks import router
from app.core.dependency import AuthControl


class PublicWorkbenchRouteTests(unittest.TestCase):
    def test_create_workbench_route_does_not_require_auth_dependency(self):
        target_route = next(
            route
            for route in router.routes
            if getattr(route, "path", "") == "/create-workbench"
            and "GET" in getattr(route, "methods", set())
        )

        dependency_calls = [dependency.call for dependency in target_route.dependant.dependencies]
        self.assertNotIn(AuthControl.is_authed, dependency_calls)

    def test_wechat_login_route_is_registered_under_v1_router(self):
        from app.api.v1 import v1_router

        target_route = next(
            route
            for route in v1_router.routes
            if getattr(route, "path", "") == "/wechat/auth/login"
            and "POST" in getattr(route, "methods", set())
        )
        self.assertEqual(target_route.path, "/wechat/auth/login")


if __name__ == "__main__":
    unittest.main()
