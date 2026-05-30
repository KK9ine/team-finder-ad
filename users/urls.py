from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("<int:user_id>/", views.user_detail, name="user_detail"),
    path("edit/", views.edit_profile, name="edit_profile"),
    path("change-password/", views.change_password, name="change_password"),
    path("list/", views.users_list, name="users_list"),
    path("skills/autocomplete/", views.skill_autocomplete, name="skill_autocomplete"),
    path("<int:user_id>/skills/add/", views.add_user_skill, name="add_user_skill"),
    path(
        "<int:user_id>/skills/<int:skill_id>/remove/",
        views.remove_user_skill,
        name="remove_user_skill",
    ),
]
