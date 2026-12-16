from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from . import views

# Danh sach API day du xem trong README (muc "Danh sach API").
# TV1 bo sung dan cac duong dan CRUD, diem, thong ke, gui email.
urlpatterns = [
    path("ping/", views.PingView.as_view()),
    path("login/", obtain_auth_token),
]
