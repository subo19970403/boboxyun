"""boboxyun 路由。

注意：除登录页外，所有页面都要求已登录（@login_required）。
没有注册接口 —— 单管理员模式，账号只能由 `manage.py createadmin` 创建。
"""
from django.urls import include, path
from django.views.generic import RedirectView

from files import views as file_views

urlpatterns = [
    path("login/", file_views.login_view, name="login"),
    path("logout/", file_views.logout_view, name="logout"),
    path("files/", include("files.urls")),
    path("", RedirectView.as_view(pattern_name="files:list", permanent=False)),
]
