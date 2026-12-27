from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "operation_theatre"

ResourceRegistry.register("operation_theatre", "ot-rooms", views.OTRoomCollectionAPIView)
ResourceRegistry.register("operation_theatre", "surgeries", views.SurgeryCollectionAPIView)
ResourceRegistry.register("operation_theatre", "pre-operative-checklists", views.PreOpChecklistCollectionAPIView)
ResourceRegistry.register("operation_theatre", "post-operative-notes", views.PostOpNoteCollectionAPIView)

urlpatterns = [
    path("ot-rooms/", views.OTRoomCollectionAPIView.as_view(), name="ot-rooms"),
    path("ot-rooms/<int:pk>/", views.OTRoomDetailAPIView.as_view(), name="ot-rooms-detail"),
    path("surgeries/", views.SurgeryCollectionAPIView.as_view(), name="surgeries"),
    path("surgeries/<int:pk>/", views.SurgeryDetailAPIView.as_view(), name="surgeries-detail"),
    path("pre-operative-checklists/", views.PreOpChecklistCollectionAPIView.as_view(), name="pre-operative-checklists"),
    path("pre-operative-checklists/<int:pk>/", views.PreOpChecklistDetailAPIView.as_view(), name="pre-operative-checklists-detail"),
    path("post-operative-notes/", views.PostOpNoteCollectionAPIView.as_view(), name="post-operative-notes"),
    path("post-operative-notes/<int:pk>/", views.PostOpNoteDetailAPIView.as_view(), name="post-operative-notes-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
