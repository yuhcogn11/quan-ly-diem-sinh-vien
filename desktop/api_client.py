"""Moi man hinh Tkinter goi API qua module nay, khong goi requests truc tiep."""
import requests

import config


class ApiError(Exception):
    pass


class ApiClient:
    def __init__(self):
        self.token = None
        self.role = None

    def _headers(self):
        return {"Authorization": f"Token {self.token}"} if self.token else {}

    def _request(self, method, path, **kwargs):
        url = f"{config.API_BASE_URL}{path}"
        try:
            resp = requests.request(method, url, headers=self._headers(), timeout=10, **kwargs)
        except requests.ConnectionError:
            raise ApiError("Không kết nối được server. Hãy chạy start_server.bat trước.")
        if resp.status_code == 401:
            raise ApiError("Phiên đăng nhập đã hết, hãy đăng nhập lại.")
        if resp.status_code == 403:
            raise ApiError("Bạn không có quyền thực hiện thao tác này.")
        if resp.status_code >= 400:
            raise ApiError(f"Lỗi {resp.status_code}: {resp.text[:200]}")
        return resp.json() if resp.content else None

    def get(self, path, **params):
        return self._request("GET", path, params=params)

    def post(self, path, data):
        return self._request("POST", path, json=data)

    def put(self, path, data):
        return self._request("PUT", path, json=data)

    def delete(self, path):
        return self._request("DELETE", path)

    def login(self, username, password):
        if config.USE_FAKE_DATA:
            self.token, self.role = "fake-token", "admin"
            return self.role
        try:
            data = self.post("/login/", {"username": username, "password": password})
        except ApiError as e:
            if "Lỗi 400" in str(e):
                raise ApiError("Sai tên đăng nhập hoặc mật khẩu.")
            raise
        self.token = data["token"]
        self.role = data.get("role")
        return self.role


api = ApiClient()
