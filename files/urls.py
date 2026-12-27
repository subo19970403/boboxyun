from django.urls import path

from . import views

app_name = "files"

urlpatterns = [
    path("", views.list_files, name="list"),
    path("upload/", views.upload_file, name="upload"),
    path("download/", views.download_file, name="download"),
    path("delete/", views.delete_entry, name="delete"),
    path("mkdir/", views.make_directory, name="mkdir"),
]
