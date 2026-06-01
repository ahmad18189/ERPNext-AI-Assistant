import json
from typing import Any
from urllib.parse import urljoin

import httpx

from app.utils.crypto import decrypt_secret


class ERPNextClientError(Exception):
    def __init__(self, message: str, status_code: int | None = None, detail: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail or message


class ERPNextClient:
    def __init__(self, site_url: str, api_key: str, api_secret: str):
        self.base_url = site_url.rstrip("/")
        self.headers = {
            "Authorization": f"token {api_key}:{api_secret}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    @classmethod
    def from_connection(cls, site_url: str, api_key: str, api_secret_encrypted: str) -> "ERPNextClient":
        secret = decrypt_secret(api_secret_encrypted)
        return cls(site_url, api_key, secret)

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        return urljoin(self.base_url + "/", path.lstrip("/"))

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: dict | list | None = None,
    ) -> Any:
        async with httpx.AsyncClient(timeout=60.0, verify=True) as client:
            try:
                resp = await client.request(
                    method,
                    self._url(path),
                    headers=self.headers,
                    params=params,
                    json=json_body,
                )
            except httpx.ConnectError as e:
                raise ERPNextClientError(
                    "Could not connect to ERPNext site. Check the URL and network.",
                    detail=str(e),
                ) from e
            except httpx.TimeoutException as e:
                raise ERPNextClientError("Connection timed out.", detail=str(e)) from e

            if resp.status_code == 401 or resp.status_code == 403:
                raise ERPNextClientError(
                    "Authentication failed. Verify API Key and API Secret.",
                    status_code=resp.status_code,
                    detail=resp.text[:500],
                )
            if resp.status_code >= 400:
                resp.encoding = "utf-8"
                try:
                    body = resp.json()
                    exc = body.get("exc") or body.get("message") or resp.text
                except Exception:
                    exc = resp.text[:500]
                raise ERPNextClientError(
                    f"ERPNext API error ({resp.status_code})",
                    status_code=resp.status_code,
                    detail=str(exc)[:1000],
                )

            if not resp.content:
                return {}
            resp.encoding = "utf-8"
            data = resp.json()
            if isinstance(data, dict) and "message" in data and len(data) == 1:
                return data["message"]
            if isinstance(data, dict) and "data" in data:
                return data["data"]
            return data

    async def test_connection(self) -> dict:
        user = await self._request("GET", "/api/method/frappe.auth.get_logged_user")
        if isinstance(user, str):
            username = user
        elif isinstance(user, dict):
            username = user.get("message") or user.get("name") or str(user)
        else:
            username = str(user)

        roles: list[str] = []
        try:
            user_doc = await self.get_doc("User", username)
            roles = user_doc.get("roles", []) or []
            if isinstance(roles, list) and roles and isinstance(roles[0], dict):
                roles = [r.get("role") for r in roles if r.get("role")]
        except ERPNextClientError:
            pass

        is_admin = "Administrator" in roles or username == "Administrator"

        full_name = None
        email = None
        try:
            user_doc = await self.get_doc("User", username)
            full_name = user_doc.get("full_name")
            email = user_doc.get("email")
        except ERPNextClientError:
            pass

        return {
            "erp_user": username,
            "erp_full_name": full_name,
            "erp_email": email,
            "is_administrator": is_admin,
            "roles": roles,
        }

    async def get_list(
        self,
        doctype: str,
        *,
        fields: list[str] | None = None,
        filters: list | None = None,
        limit: int = 20,
        order_by: str | None = None,
    ) -> list[dict]:
        params: dict[str, Any] = {"limit_page_length": limit}
        if fields:
            params["fields"] = json.dumps(fields)
        if filters:
            params["filters"] = json.dumps(filters)
        if order_by:
            params["order_by"] = order_by
        result = await self._request("GET", f"/api/resource/{doctype}", params=params)
        if isinstance(result, list):
            return result
        return []

    async def get_doc(self, doctype: str, name: str) -> dict:
        result = await self._request("GET", f"/api/resource/{doctype}/{name}")
        if isinstance(result, dict):
            return result
        return {"name": name}

    async def create_doc(self, doctype: str, data: dict) -> dict:
        payload = {"doctype": doctype, **data}
        return await self._request("POST", f"/api/resource/{doctype}", json_body=payload)

    async def update_doc(self, doctype: str, name: str, data: dict) -> dict:
        return await self._request("PUT", f"/api/resource/{doctype}/{name}", json_body=data)

    async def run_method(self, method: str, *, params: dict | None = None, post: bool = False) -> Any:
        path = f"/api/method/{method}"
        if post:
            return await self._request("POST", path, json_body=params or {})
        return await self._request("GET", path, params=params)

    async def get_doctype_meta(self, doctype: str) -> dict:
        try:
            return await self._request("GET", f"/api/v2/doctype/{doctype}/meta")
        except ERPNextClientError:
            doc = await self.get_doc("DocType", doctype)
            return doc

    async def run_report(self, report_name: str, filters: dict | None = None) -> dict:
        params = {
            "report_name": report_name,
            "filters": json.dumps(filters or {}),
            "ignore_prepared_report": "True",
        }
        return await self.run_method("frappe.desk.query_report.run", params=params)
