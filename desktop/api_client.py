
import requests
import config


class ApiError(Exception):
    """Lỗi phát sinh khi gọi API."""
    pass


class ApiClient:
    def __init__(self):
        self.token = None
        self.role = None
        self.username = None
        self.user_id = None
        self.ho_ten = None
        self.ma_gv = None
        self.ma_sv = None

    def _headers(self):
        headers = {"Content-Type": "application/json"}

        if self.token:
            headers["Authorization"] = f"Token {self.token}"

        return headers

    def _request(self, method, path, **kwargs):
        url = f"{config.API_BASE_URL.rstrip('/')}/{path.lstrip('/')}"
        timeout = kwargs.pop("timeout", 10)

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self._headers(),
                timeout=timeout,
                **kwargs
            )
        except requests.ConnectionError:
            raise ApiError("Không kết nối được máy chủ API.")
        except requests.Timeout:
            raise ApiError("Máy chủ phản hồi quá lâu.")
        except requests.RequestException as error:
            raise ApiError(f"Lỗi kết nối: {error}")

        if response.status_code == 401:
            self.logout()
            raise ApiError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")

        if response.status_code == 403:
            try:
                body = response.json()
                detail = body.get("detail") if isinstance(body, dict) else None
            except ValueError:
                detail = None
            raise ApiError(detail or "Bạn không có quyền thực hiện chức năng này.")

        if response.status_code >= 400:
            try:
                message = response.json()
                if isinstance(message, dict) and "detail" in message:
                    message = message["detail"]
            except ValueError:
                message = response.text[:300]

            raise ApiError(
                f"Lỗi API {response.status_code}: {message}"
            )

        if not response.content:
            return None

        try:
            return response.json()
        except ValueError:
            raise ApiError("Dữ liệu trả về từ server không hợp lệ.")

    def get(self, path, **params):
        return self._request("GET", path, params=params)

    def get_all(self, path, **params):
        """Lấy toàn bộ bản ghi của API có phân trang DRF."""
        first = self.get(path, **params)
        if isinstance(first, list):
            return first
        if not isinstance(first, dict):
            return []
        results = first.get("results")
        if not isinstance(results, list):
            data = first.get("data")
            return data if isinstance(data, list) else ([first] if first else [])
        records = list(results)
        if not first.get("next"):
            return records
        page = int(params.get("page", 1) or 1) + 1
        while True:
            page_data = self.get(path, **{**params, "page": page})
            if not isinstance(page_data, dict):
                break
            batch = page_data.get("results", [])
            if isinstance(batch, list):
                records.extend(batch)
            if not page_data.get("next") or not batch:
                break
            page += 1
        return records

    def post(self, path, data, **kwargs):
        return self._request("POST", path, json=data, **kwargs)

    def put(self, path, data):
        return self._request("PUT", path, json=data)

    def patch(self, path, data):
        return self._request("PATCH", path, json=data)

    def delete(self, path):
        return self._request("DELETE", path)

    def _get_role(self, data):
        """Lấy vai trò từ dữ liệu đăng nhập."""

        if not isinstance(data, dict):
            return None

        role = data.get("role") or data.get("vai_tro")

        # Kiểm tra thông tin user.
        user = data.get("user")
        if not role and isinstance(user, dict):
            role = user.get("role") or user.get("vai_tro")

        # Kiểm tra profile.
        profile = data.get("profile")
        if not role and isinstance(profile, dict):
            role = profile.get("role") or profile.get("vai_tro")

        # Vai trò có thể được trả về dưới dạng object.
        if isinstance(role, dict):
            role = (
                role.get("name")
                or role.get("code")
                or role.get("ma_vai_tro")
            )

        if not isinstance(role, str):
            return None

        role = role.strip().lower()

        aliases = {
            "admin": "admin",
            "administrator": "admin",
            "quản trị viên": "admin",
            "quan_tri_vien": "admin",

            "giangvien": "giang_vien",
            "giảng viên": "giang_vien",
            "giang_vien": "giang_vien",

            "sinhvien": "sinh_vien",
            "sinh viên": "sinh_vien",
            "sinh_vien": "sinh_vien"
        }

        return aliases.get(role, role)

    def login(self, username, password):
        username = username.strip()

        if not username or not password:
            raise ApiError(
                "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu."
            )

        # Chỉ sử dụng dữ liệu giả khi chủ động bật trong config.
        if config.USE_FAKE_DATA:
            self.token = "fake-token"
            self.username = username
            self.role = "admin"

            return {
                "token": self.token,
                "username": self.username,
                "role": self.role
            }

        # Gọi API đăng nhập.
        data = self.post(
            "/login/",
            {
                "username": username,
                "password": password
            }
        )

        if not isinstance(data, dict):
            raise ApiError("Dữ liệu đăng nhập từ server không hợp lệ.")

        token = data.get("token")

        if not token:
            raise ApiError("Server không trả về token hợp lệ.")

        role = self._get_role(data)

        if not role:
            raise ApiError(
                "Đăng nhập chưa hoàn tất: Server chưa trả về vai trò. "
                "Cần bổ sung role trong API đăng nhập của Backend."
            )

        # Chỉ lưu thông tin sau khi xác thực đầy đủ.
        self.token = token
        self.username = data.get("username") or username
        self.role = role
        self.user_id = data.get("user_id")
        self.ho_ten = data.get("ho_ten")
        self.ma_gv = data.get("ma_gv")
        self.ma_sv = data.get("ma_sv")

        return {
            "token": self.token,
            "user_id": self.user_id,
            "username": self.username,
            "role": self.role,
            "ho_ten": self.ho_ten,
            "ma_gv": self.ma_gv,
            "ma_sv": self.ma_sv,
        }

    def change_password(self, username, old_password, new_password, confirm_password):
        return self.post(
            "/doi-mat-khau/",
            {
                "username": username.strip(),
                "old_password": old_password,
                "new_password": new_password,
                "confirm_password": confirm_password,
            },
        )

    def logout(self):
        old_token = self.token
        self.token = None
        self.role = None
        self.username = None
        self.user_id = None
        self.ho_ten = None
        self.ma_gv = None
        self.ma_sv = None
        if old_token and not config.USE_FAKE_DATA:
            try:
                url = f"{config.API_BASE_URL.rstrip('/')}/logout/"
                requests.post(
                    url,
                    headers={"Authorization": f"Token {old_token}"},
                    timeout=3,
                )
            except requests.RequestException:
                pass

    def send_grade_emails(self, ma_hp, ma_sv_list=None):
        payload = {}
        if ma_sv_list:
            payload["ma_sv_list"] = list(ma_sv_list)
        return self.post(f"/lophocphan/{ma_hp}/gui-email/", payload, timeout=60)

    def check_connection(self):
        result = self.get("/ping/")

        return (
            isinstance(result, dict)
            and result.get("status") == "ok"
        )


api = ApiClient()
