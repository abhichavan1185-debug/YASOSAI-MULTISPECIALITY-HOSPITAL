from django.urls import path

from . import workflow_views

urlpatterns = [
    path("bed-board/", workflow_views.BedBoardAPIView.as_view(), name="bed-board"),
    path("admissions/<int:pk>/transfer/", workflow_views.AdmissionTransferAPIView.as_view(), name="admission-transfer"),
    path("admissions/<int:pk>/assign-bed/", workflow_views.AdmissionAssignBedAPIView.as_view(), name="admission-assign-bed"),
]
