import unittest

import httpx

from app.main import app


class HealthRouteTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_route_returns_ok(self):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    async def test_cors_allows_expo_web_origins(self):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            for origin in (
                "http://localhost:8081",
                "http://127.0.0.1:8081",
            ):
                response = await client.options(
                    "/api/health",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "GET",
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.headers.get("access-control-allow-origin"),
                    origin,
                )


if __name__ == "__main__":
    unittest.main()
