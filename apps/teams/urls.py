from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("", views.MyScheduleView.as_view(), name="my_schedule"),
    path("my-tags/", views.MyPartsView.as_view(), name="my_tags"),
    path("blackouts/new/", views.BlackoutCreateView.as_view(), name="blackout_create"),
    path(
        "blackouts/<int:pk>/remove/",
        views.BlackoutDeleteView.as_view(),
        name="blackout_delete",
    ),
    path(
        "assignments/<uuid:public_id>/reply/",
        views.ReplyView.as_view(),
        name="reply",
    ),
    path(
        "services/<uuid:public_id>/assign/",
        views.AssignView.as_view(),
        name="assign",
    ),
    path(
        "services/<uuid:public_id>/assignments/<uuid:assignment_id>/remove/",
        views.RemoveAssignmentView.as_view(),
        name="assignment_remove",
    ),
    path(
        "assignments/<uuid:public_id>/swap/",
        views.SwapRequestView.as_view(),
        name="swap_request",
    ),
    path(
        "swaps/<uuid:public_id>/<slug:action>/",
        views.SwapActionView.as_view(),
        name="swap_action",
    ),
    path("roster/", views.RosterView.as_view(), name="roster"),
    path("roster/<int:pk>/", views.PersonPartsView.as_view(), name="person_tags"),
]
